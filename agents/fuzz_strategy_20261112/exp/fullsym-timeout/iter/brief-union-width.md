# 简报：不同位宽的位向量/union 负载也能合并（全函数值合并阶段 3 的第一块）

## 用户原则
所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并；改动面大没问题，目标是通用化的符号求解引擎。

## 问题（均有证据）
- `merge-principle-audit.md` 第 6 节 Top 2；`total-merge-design.md` §2（Bits/MixedBits/union）与 §8 阶段 3。
- 无 SMT 长跑（旧头）里最多的值错误：2,432 次位宽差异：`clint_load@38`（同一 `Ok` 的负载 BV64 对 BV32）、`checked_mem_read@13`、`mmio_read@2`（union 负载位宽不同）；`union_payload` 在 LOAD 里 188 次（含嵌套 1,770）。
- 场景：`isla/test/path-merge/scenarios/A9-distinct-width.sail`、`A17-union-width.sail`（期望 1 组，当前 XFAIL，2/2/2）；`E4-vpn-index.sail`（2 条，端点来自同一符号选择、枚举入口没有端点安全界，见 `result.md`"具体消费者的指令内候选汇合"一节）；`D4/D9` 已达 1 条。
- 现状：`isla-lib/src/primop_util.rs` 的 `build_ite_with_inner`/`merge_val_inner_mode` 先比较位宽，位宽不同直接拒绝；`Val::Guarded`（`merge_concrete_values`，`executor/concrete_values.rs`）已能保存两个不同具体 I64/字符串，并在消费者处按候选重试（刚合入的指令内候选汇合：`perf/consumer-no-split-20261119` 的 `45bd4732`，同指令内汇合）。

## 目标
让位宽不同的位向量值（`Val::Bits`/符号 BV，含 union 负载、struct 字段、vector 元素中的位向量）在汇合点合并为一个**带守卫的备选值**：保存（守卫, 值）的列表，每个备选保留自己的原生宽度；只在某个操作确实需要固定 sort/具体宽度时按守卫拆分（复用上述指令内候选汇合，拆分后在指令结束处重新汇合，结果同宽就合回）。`length`/`Kind`（读 union 标签）等只需要标签或长度的操作，应直接对备选集合求值（长度按守卫选择 ITE 整数，标签不需要负载），不拆分。验收：A9、A17 的期望 1 条通过；`clint_load` 一类"Ok(BV32)/Ok(BV64)/Err"调用者只检查 Ok 时不重复执行后续计算；已有场景 A–E、S1–S6 不得退化；PMP=2 judge 与既有签收一致。

## 技术路径（先读代码，再定细节；有分歧写进报告）
1. 读：`primop_util.rs`（`merge_val*`、`build_ite_with_inner`、`resolve_value`/`concrete_kind` 相关）、`ir.rs` 的 `Val`/`UVal`、`executor/concrete_values.rs`（`Val::Guarded` 的创建、规范化、消费者拆分、序列化/缓存读者）、`executor/symbolic_length.rs`、`primop.rs` 中 `length`/`slice`/`zero_extend`/`append` 等位向量原语、`executor.rs` 的 `Kind`/`Unwrap`、`path_cache/{value,path,trace,validate}.rs` 与 `src/isarch/path_cache.rs`、`samples*.rs`（带守卫值的导出与重放：先让下游读者认识新值形状，再放开写者；缓存读者先于写者合入，格式显式换版并兼容旧缓存，沿用已有程序守卫坐标）。
2. 设计：优先**复用** `Val::Guarded` 作为统一的"带守卫备选"节点，使其内部值可以是不同宽度的位向量；规范化（相同值共享、守卫合并、嵌套展平）；`length`/`==`/`slice`/`append`/`zero_extend` 等原语对备选集合按守卫求值时，结果同类型则 ITE 合并（如各分支 zero_extend 到 64 位后宽度统一，守卫 ITE 为一个 BV64）。不得在无条件下对不同宽度做隐式补零或截断。
3. 严格不变量：每个输入恰落入一个守卫；活动 Poison 保留；失败（断言/模型异常/越界）的备选作为独立错误叶保留；SMT 与无 SMT 共用同一逻辑；回滚、保存点、读事件按组投影（commit `24ab6001` 的修复）保持正确；不特判 RISC-V/函数名/PC/类型名；不加探索限额；不使用环境变量；`merge_concrete_values` 现缺省开，沿用它作为开关（或在其下增加更细的显式 TOML/CLI 字段，写明理由）。
4. 测试（TDD，先红后绿）：Rust 层新增测试文件（不要堆进已有大文件）：Ok(BV32)/Ok(BV64)/Err 只读标签 1 个继续帧；length 按守卫选择；zero_extend 后同宽合回；append/slice 对不同宽度备选；Poison 与错误叶保留；缓存/样本往返（JSON 与 bincode）；递归与平铺一致。Sail 层：A9、A17、E4（若能解决）转 ready，新增必要的 F 组最简场景（带宽度的 union 负载与调用者只检查标签、检查长度、拼接）并写进 `isla/test/path-merge/README.md` 索引，期望按"能合并就合并"写。
5. Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设；先记基线失败清单，只报新增失败）。区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、场景全量（`--bitvector both`）通过。
6. 语义签收：PMP=2 judge（逐路径 450 秒以上，T32，本机）。观察数据（不作合入依据）：本机 T32 原 IR 全符号 LOAD 120 秒、5 分钟：`union_payload`、`incompatible_state`、`smt_error` 拒绝计数、区域根成功、`translateAddr@13` 结束数、RSS。
7. 若某一步改动面太大，可分阶段提交（先读者，后写者），每提交保持测试全绿；写清各阶段状态。

## 规矩
工作树 `.worktree/isla-union-width-20261119`，分支 `perf/union-width-20261119`，基于 isla 当前 `isarch` 头；中文；遵循 `isla/CLAUDE.md`；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑，不要碰其进程与文件）；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写入 result.md 新章节并给链接，列出需要用户拍板的取舍。
