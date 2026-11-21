# 简报：可回滚的直接内存写与逐事件守卫（审计 Top 8；场景 C6、C7、C11、H2、C8–C10 观测）

## 问题与依据
- `merge-principle-audit.md` 第 6 节 Top 8，`total-merge-design.md` §4 与阶段 5：两臂只在写请求的字节/地址/次序上不同（C6 同地址写不同字节、C7 不同地址写相同字节、C11 两笔写顺序相反、H2 异长直接写），现在被当作"区域直接内存写"在准入阶段拒绝或各留两条路径（`region_summary.rs::instruction_effect`、`region_merge.rs` 的内存边界，约 330 行附近；`memory.rs`）。场景 `isla/test/path-merge/scenarios/C6-store-same.sail`、`C7-store-address.sail`、`C11-memory-order.sail`、`H2-symbolic-write-size.sail` 当前为 XFAIL（2 条），期望 1 条。
- 其他 XFAIL/TODO：`A12-list`（等长列表首项不同，期望 1）、`A20-init-slot`（单臂初始化寄存器，缺初始化位观测）、`D8-permute-five`（需固定同一棵树的到达排列）、`B11-assert-leaf`（失败断言独立错误终态的观测）。这些在本任务里一并尽量解决：A12 做列表的逐元素/按长度的带守卫表示（沿用 `Val::Guarded`，见 `union-width` 的实现 `ba5c8309`）；A20 在运行器里补"初始化位"观测或用等价的可观测写法；D8、B11 补运行器/场景能力（`isla/test/path-merge/run_scenarios.py`、`isla/src/property/` 导出）。

## 目标
让区域内的直接内存写成为**可回滚、按守卫选择的版本化写**：两臂的写（地址、数据、宽度、次序）带各自臂守卫发布，汇合后每个输入恰好产生原分支的那一笔（或那几笔）写事件，读到的值按守卫选择；设备 I/O、原子、不可撤销外部效应仍在执行前有明确边界（不得盲目合并，保留原拒绝/屏障，并写明）。验收：C6、C7、C11、H2 达到 1 条（逐输入写事件与关闭合并一致：地址、宽度、数据、次序、访问类型）；A12 达到 1 条；A20/D8/B11/C8–C10 观测补齐并给出真实 PASS/XFAIL；已有场景不退化。

## 技术路径（先读代码再定，有分歧写进报告）
1. 读：`executor/region_summary.rs`（`instruction_effect`，直接效应规则约 307 行）、`executor/region_merge.rs`（准入与内存边界约 330 行、`AccessLog`、事件投影）、`smt/logical_arm.rs` 与 `smt/transaction.rs`（按臂事件、`commit_region_groups`）、`memory.rs`、`executor/merge_record.rs`（`GuardedRegisterRead`/条件内存读）、`src/isarch/samples.rs` 与 `executor/samples.rs`（`accesses`/`bind`/`check`）、缓存事件与重放（`executor/path_cache/*`，缓存格式显式换版并兼容旧缓存，读者先于写者）。
2. 设计要点：带 owner 的写后缀；按守卫的写事件；读写重叠时读取按守卫选择最近一次写（符号地址别名需要条件）；两个部分重叠的写；单臂写后读；写事件对缓存/judge/样本的导出与重放（先让下游读者认识新形状，再放开写者）。普通 RAM 与设备分开：设备区域写保持现有屏障。
3. 先红后绿：新增测试文件覆盖 C6/C7/C11/H2 的 Rust 级夹具（递归与平铺一致、逐输入事件序列与关闭合并一致、两个部分重叠的写、单臂写后读、独占失败、设备屏障不被绕过、回滚后无重复事件、缓存/样本往返）。

## 通用规矩
中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback，不变量违反直接 panic；不要过度封装；新代码放合适文件，测试放新增测试文件不要堆进已有大文件；复用已有抽象；`cargo fmt`）；工作树与分支如下，基于 isla 当前 `isarch` 头；git 写操作只在该工作树分支，每个逻辑步骤单独提交；本机运行，不用 scheduler，不用 flock（本机同时有其他任务在各自工作树里，不要碰它们的进程与文件，注意 CPU 竞争对时间指标的影响并注明）；Z3 用官方 5.4（`LD_LIBRARY_PATH`/`LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`；构建后用 `ldd` 核对确实链到 `libz3.so.5.4`，若链到系统 4.13 只对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设）；先在改动前的二进制上记失败基线，只报新增失败；不留后台进程，实验在本回合内等到结束；单步 30 分钟无进展就停下写报告。用户原则：所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并，改动面大没问题；通用实现，不特判 RISC-V/函数名/PC/类型名；不加探索限额；不使用环境变量做配置；SMT 与无 SMT 共用逻辑。语义签收：PMP=2 judge（逐路径 600 秒，T32，本机，沿用最近 result.md 章节的命令与冻结输入），样例 0 接纳 0 次、样例 1 唯一接纳、守卫与后态唯一，与既有签收一致。回归：区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge/run_scenarios.py --bitvector both` 全量。汇报先结论后例子，结果写入 result.md 新章节并给链接，列出需要用户拍板的取舍。

工作树 `.worktree/isla-memory-writes-20261119`，分支 `perf/memory-writes-20261119`。
