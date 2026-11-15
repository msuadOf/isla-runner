# 普通非对齐访问：实施与验收结果

**已完成。DRAM 普通非对齐访问成功，设备区报 5/7，PBMT=NC 报 4/6、IO 报 5/7；30/30 份新样本的完整 judge 通过，区域策略单测通过。** 页表遍历和 TLB 命中都已验证。仅提交到任务分支，没有合并或推送；SC、LR/AMO 和原子分支未混入。

**尚未验证全符号长探索、硬件差分测试、跨页及 PMP 多错误优先级。** 全符号配置的 `list-instructions` 在旧 IR 和首版新 IR 上都因 `No SMT model found` 退出；这是另一个尚未修复的入口问题，本轮不把它写成启动 PASS。最终 IR 没有重复该启动检查。

## 交付版本

- 工作树：`.worktree/misalign-20261115`，父仓库起点 `30f1c50e`。
- 三个仓库的任务分支均为 `feat/misalign-20261115`。
- Sail-RISC-V：`12ce9bba` → **`1c44b505`**。
- Isla：`56bae3f2` → **`83b66fd8`**；生产 Rust 源码没有变化，只增加回归夹具、example 登记并修正文档注释。
- 实际 IR：`.worktree/misalign-20261115/output/misalign/ir-r6/generated/rv64d.ir`。
- IR SHA-256：`86e1bddc9b4be526c32591623a8bb1a5b4ad4095cf95cb97ffc29e262483f33b`，只作来源记录。
- [严格生成记录](misalign-evidence/generation.json)记录参数、耗时和源码差异；164 份 Sail／project 文件与最终源码提交逐文件一致。
- [工具版本](misalign-evidence/tool-versions.json)：Sail 0.20.1／`446fb477`，Rust 1.93.1；执行库使用 Isla `1205968e` 的既有 release rlib（`56bae3f2` 只改配置），运行时 Z3 `d6c9b4fbb`。没有重编译生产 isarch。

## 改了什么

1. `sail-riscv/model/sys/mem.sail` 增加原始普通非对齐访问的区域策略检查。按当前部分的起始地址取区域，不强行要求原始访问全落在同一区域。
2. `vmem.sail` 从页表叶和 TLB 传回 PBMT；Bare 为 PBMT=00。使用固定字段宽度的具名结构，保留原 `translateAddr` 接口供取指、原子和 CBO 调用。
3. `vmem_utils.sail` 在拆分前先翻译并检查原始普通访问，随后复用该翻译；后续部分保留整条访问的非对齐标志，并使用各自页面的 PBMT。先保留权限错误，再选择 NC／IO 的非对齐异常。
4. LR 的提前对齐检查、AMO 路径、SC reservation／权限逻辑和非对齐缺口均未修订。它们仍属于原子议题。
5. `riscv64_xiangshan_fullsym.toml` 的 TOML 内容逐项相同：非对齐仍开启，设备段仍为 `access_fault`。只修正了旧 IR 限制的注释。

## 验收

验收配置是[独立定向夹具](misalign-evidence/config.toml)，关闭 PMP 以单独检查 PMA／PBMT；它不替换全符号主配置。指令使用真实编码，寄存器和页表为可复现前态。样本生成与 judge 全部由 Rust isarch 的 `solve_state_main` 完成，Python 只提交命令和核对输出。

| 场景 | LOAD | STORE | 验证范围 |
| --- | --- | --- | --- |
| Bare DRAM，非对齐 | 成功，3/3 judge | 成功，3/3 judge | 2／4／8 字节 |
| Bare 设备区，非对齐 | cause 5，3/3 | cause 7，3/3 | 2／4／8 字节；未先访问设备数据 |
| Sv39 PBMT=NC，页表遍历 | cause 4，3/3 | cause 6，3/3 | 2／4／8 字节，物理地址在 DRAM |
| Sv39 PBMT=IO，页表遍历 | cause 5，3/3 | cause 7，3/3 | 2／4／8 字节，物理地址在 DRAM |
| 预置 TLB，PBMT=NC／IO | 4／5，各1/1 | 6／7，各1/1 | 8 字节；确认没有页表读取 |
| Sv39 PBMT=00 成功对照 | 1/1 | 1/1 | 8 字节 |
| Sail 区域策略单测 | PASS | 同一单测含读写 | NoFault／AccessFault／AlignmentFault 与 PBMT 覆盖 |

每个样本恰好生成一个终态、被一条路径接纳、前后态一致，且 `guard_unique`／`post_unique` 均为 true；没有把 Sail 内部异常算成访存异常。详细命令、耗时、预期结果、页表字节和报告见[验证数据](misalign-evidence/verification.json)。原始样本及日志在 `.worktree/misalign-20261115/output/misalign/tests-final/`，TLB 修订夹具在 `tests-tlb-r2/`；远端 STORE 输出已取回。

严格 IR 使用 `-D SYMBOLIC --strict-var --strict-bitvector --strict-exponentials --require-version 0.20.1 --all-modules`，最终生成退出 0、67.835 秒。复用了既有 Sail 约束查询缓存，仍重新生成整个 IR。修改文件不命中现有 workaround 区域，因此没有更改其坐标或哈希。`cargo fmt` 与两子模块 `git diff --check` 通过；只审查本次增量，没有全库回归。

回归夹具位于 `isla/test/isarch/misaligned_access/`，已登记 `cargo build -p isla --release --example misaligned-access`。本轮为复用已有构建，实际使用 `rustc --edition 2021 -C panic=abort` 链接上述 release rlib；没有声称执行过这条 cargo 构建命令。

## 失败与修订记录

- [旧模型对照](misalign-evidence/baseline.json)：设备区和 PBMT=NC 的非对齐 LD 都正常退休。旧 IR 来源为 `bc5aa9a2`，其 `model/sys/` 与任务基线 `12ce9bba` 相同。
- 初期严格检查暴露类型标注和测试常量类型问题，均在生成最终 IR 前修正；失败不计 PASS。
- 冷缓存的 `ir-r3` 在 1216 秒时主动取消，没有产出 IR；后续改用查询缓存，临时输出放数据盘。没有把取消算成成功或性能数据。
- `ir-r4` 虽严格生成成功，但嵌套元组导致运行时找不到结构转换函数。已改为具名结构，并以 `ir-r6` 完成全部验收；首版 IR 的失败记录保留。
- 初次预置 TLB 夹具把整个复合 TLB 放进标量前态展示接口，导出失败。修订为初始化执行寄存器后，四份 TLB 样本全部通过；没有为此修改生产 Rust 或模型。
- 全符号配置启动失败日志为 `output/misalign/fullsym-startup.log` 和 `fullsym-startup-old.log`（均相对任务工作树）。未把该既有问题混入本次非对齐修复。

## 未验证与边界

未做跨页／跨 PMA 边界的动态回归、拆分逆序、PMP 与 PBMT 同时失败的优先级、Sv32／Sv48／Sv57、向量及浮点访存、完整全符号探索、路径缓存迁移或硬件差分。公共访存助手也被向量元素使用，本轮只签收表中的标量范围。

PBMT 传播本轮只用于普通非对齐策略；不因此声明已完成 PBMT 的原子、向量或完整内存属性建模。SC 非对齐仍是已知缺口，交给原子分支。

[最终 scheduler 状态](misalign-evidence/scheduler-final.json)：本轮 42 个请求均已结束或已确认取消，无本轮任务遗留；共享 daemon 与他人任务保持。主工作区既有 staged／unstaged／untracked 内容保留。
