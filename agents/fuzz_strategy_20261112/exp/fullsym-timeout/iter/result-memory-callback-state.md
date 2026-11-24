# 有状态内存读回调的合并准入

**已复现并修复合并后的读值错误。** 普通分叉时，先读一次的分支在公共指令读到 `1`，另一分支读到 `0`。旧版开启合并时，两种输入都可读到 `0`。修复后，递归和平铺组织者均在执行臂内读取前拒绝推演，两种输入仍分别得到 `1` 和 `0`。4090 上的 LOAD 在 600 秒内两组各完成 33 个最外层根，其中各有 2 个地址翻译根。本轮完成根数持平。 [简报](brief-memory-callback-state.md) · [能力审查](result-review-capability.md)

## 实现

- 复用 `Memory::is_pure_reader`。两种串行组织者和远程 B 臂共用 `preflight`，在多元读原语执行前检查回调。未承诺纯读的回调会触发 `SpeculativeRejectReason::ImpureMemoryRead`，归入 `StateIncompatible`。保留设备区域原有的限制，部分提交沿用已有的普通状态效应前缀策略。 [共用准入][preflight] · [远程臂][remote] · [拒绝原因][reason]
- 选择提前拒绝，因为 `Clone` 只能复制回调，当前接口缺少在符号守卫下合并两份内部状态的契约。RAM 版本描述数组内容。普通分叉沿用既有的回调状态复制。该修复直接作用于现有合并入口，无新增开关。 [内存契约][memory]
- 夹具只添加一段 `Symbolic` 区域，并把现有 `CountingReader` 装为 client。每次读取递增本路径的计数器。红测在固定分支条件后查询读取结果，旧版在输入 `true` 时无法证明只能返回 `1`。绿测逐输入证明返回值唯一，并核对两个组织者各出现一次新拒绝、均没有合并记录。另以带远程标记的臂调用同一准入入口，核对拒绝发生在首个臂内读取的 PC 3。原有纯读约束夹具补上既有纯读声明，继续核对按守卫提交及检查点恢复。 [回归夹具][fixture] · [红测][red] · [绿测][green]

## 验证

基线为 Isla `d861e248f5ffd20179312319afe3b20efb02476d`，候选为该版本加隔离工作树的未提交改动。Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）、Sail 0.20.1（`446fb477`）。 [工作树][src]

| 验收 | 结果 |
| --- | --- |
| 红测，release `cargo test -p isla-lib --lib stateful_memory_callback_preserves_read_count_after_diamond` | 退出 101。普通分叉通过，同一夹具的合并结果在输入 `true` 时违反返回值断言。 [日志][red] |
| 绿测，同一命令 | 1 项通过，退出 0。 [日志][green] |
| Rust release 整库 | `isla` 301 项通过，退出 0。`isla-lib` 1,384 项通过，24 项按既有标记忽略。唯一失败是简报列明的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，退出 101。 [入口库][rust-isla] · [核心库][rust-lib] |
| Sail B64 I1–I5，常规 off／recursive／flat | 15 项通过。I1–I5 的完成路径数依次为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2。 [日志][sail] |
| `make -o build-isarch solve-MRET` 功能烟测 | T32、逐路径 30 秒、外限 45 秒，退出 0，生成 2 条用例。 [日志][mret] |
| `cargo fmt --all -- --check`、`git diff --check` | 通过。 |

两库以 `cargo test --offline --locked --release --no-fail-fast -p <crate> --lib` 重验。核心库使用 `-j 12` 与 16 个测试线程，入口库使用 `-j 8` 与 12 个测试线程。首次整库运行时七项译码夹具因工作树缺少 `rv64d.ir` 失败，补上同一份冻结 IR 的本地链接后全部通过。旧约束读夹具的诊断断言同步采用 `ImpureMemoryRead`，其前缀执行次数、回调执行次数、事务深度和事件断言均通过。 [首轮日志][rust] · [约束读夹具][admission]

## LOAD 600 秒

用现有 scheduler 队列，基线先提交，候选随后提交。两项仅允许 `public-4090server`，分别预约 48 核，isarch 都用 `-T 32`。程序限时 600 秒，scheduler 外限 630 秒，逐路径限时 3600 秒，使用 B-retry 配置和 bincode 缓存格式。IR 沿用 Sail-RISC-V `2edce019` 的 RV64D、VLEN128／ELEN64，来源记录 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。两项共用同一份实参、IR 和配置。 [原始 IR 来源](result-load-pfpg-600.md#设置和取证) · [本轮实参][argv] · [配置][config]

以 600 秒内写出的 `merge_root_end` 统计完成根，另看成功汇合、翻译根和访存根。 [基线队列项][base-batch] · [候选队列项][candidate-batch]

| 600 秒窗口 | 基线 | 候选 |
| --- | ---: | ---: |
| 最外层根启动／完成／在途 | 38／33／5 | 38／33／5 |
| `translateAddrWithPBMT@13` 完成／启动 | 2／7 | 2／7 |
| `vmem_read_addr@149` 启动 | 0 | 0 |
| 合并尝试／成功（末次快照，含嵌套） | 53,535／53,530 | 53,535／53,529 |
| `ImpureMemoryRead` 拒绝 | — | 0 |
| 进程峰值 RSS（GiB） | 8.268 | 8.265 |
| 包装器墙钟（秒）／scheduler 退出码 | 601.021／124 | 601.172／124 |

两组完成的翻译根均为 task 276 和 279。根内耗时分别从 577.19、571.64 秒变为 579.35、587.91 秒。task 279 在候选的最后一个采样窗口完成。这组单次配对验证了简报要求的完成根数，两组均未发布完整 DAG。基线复用缺省值验收的 release 程序，其生产改动随后进入 `d861e248`。候选使用本工作树的 release 构建。共享队列在两场间调度了另一项任务，两场在 4090 上先后运行。 [基线摘要][base-summary] · [候选摘要][candidate-summary] · [基线构建来源](result-defaults-on-1124.md#代码和测试) · [候选构建][build]

两组均由包装器在 600 秒后发送 SIGTERM，isarch 返回 `-15`。scheduler 确认退出，两个进程组均已清空，scope 已释放，OOM 为 0。代码留在 `fix/memory-callback-state-20261124` 工作树，未提交。队列引用的输入已保留。 [基线退出][base-exit] · [候选退出][candidate-exit] · [进程核对][base-audit] · [进程核对][candidate-audit]

[src]: ../../../../../.worktree/isla-memcb-20261124/
[preflight]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/executor/region_merge.rs#L424
[remote]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/executor/region_merge/parallel_arms.rs#L12
[reason]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/executor/speculation.rs#L72
[memory]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/memory.rs#L191
[fixture]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/executor/tests/region_merge_tests.rs#L4242
[red]: ../../../../../.worktree/isla-memcb-20261124/artifacts/tdd-red.log
[green]: ../../../../../.worktree/isla-memcb-20261124/artifacts/tdd-green.log
[rust]: ../../../../../.worktree/isla-memcb-20261124/artifacts/rust-release.log
[sail]: ../../../../../.worktree/isla-memcb-20261124/artifacts/sail.log
[mret]: ../../../../../.worktree/isla-memcb-20261124/output/log/MRET.log
[argv]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/inputs/argv.json
[config]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/inputs/scenario-B-retry.toml
[base-batch]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/baseline/batch.json
[candidate-batch]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/candidate/batch.json
[rust-isla]: ../../../../../.worktree/isla-memcb-20261124/artifacts/rust-isla-with-ir.log
[rust-lib]: ../../../../../.worktree/isla-memcb-20261124/artifacts/rust-isla-lib-final.log
[admission]: ../../../../../.worktree/isla-memcb-20261124/isla-lib/src/executor/tests/region_admission_tests.rs#L147
[base-summary]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/baseline/log-summary.json
[base-exit]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/baseline/scheduler-result.json
[candidate-summary]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/candidate/log-summary.json
[candidate-exit]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/candidate/scheduler-result.json
[base-audit]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/baseline/exit-audit.json
[candidate-audit]: ../../../../../.worktree/isla-memcb-20261124/artifacts/load-4090/candidate/exit-audit.json
[build]: ../../../../../.worktree/isla-memcb-20261124/artifacts/build-release.log
