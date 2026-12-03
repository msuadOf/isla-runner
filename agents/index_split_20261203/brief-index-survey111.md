# 只读摸底：“按入口取值拆片、让下标变具体”能推广到哪里（index-survey111，sol high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-index-survey111-20261203`，分支 `check/index-survey111-20261203`，基于 isarch `ec03586d`。**本任务不改 isla 源码**，只写分析脚本和报告；脚本、日志、报告放工作树内的 `codex-out/`、`.tmp/`。

## 背景

isarch 已有一个优化（提交 `228a74b2`，代码在 `isla-lib/src/executor/region_merge/loop_control.rs` 的 `group_entry_iterations`、`iteration_jump`，识别在 `isla-lib/src/ir/regions/loop_control.rs` 和 `loop_control/register_index.rs`）：当循环计数器被用来选寄存器组的槽（`write_register_from_vector` 等），循环入口按计数器的**具体起点**分组（`EntryIterations.indexed = true`），使循环内的寄存器读写都落在具体槽号上，避免每一轮把所有槽包成 `ite(i==k, …)` 选择链。这个优化目前只对向量寄存器写回生效。用户已决定向量相关 clause 全部跳过，所以要看它能不能推广到**标量** clause。

## 要统计的四个推广方向

在 `output/frozen-v3-atomic-20261202/rv64d.ir`（冻结 IR）上做静态统计，必要时结合 Sail 源码 `sail-riscv/model/`：

1. **计数器流进其他下标位置**：循环计数器（或由它算出的值）作为局部 vector／list 的更新下标、位或切片下标（`vector_access`、`vector_update`、`vector_subrange`、`slice` 等）、移位量（`shiftl`、`shiftr` 等）。列出循环所在的函数和 Sail 行号、计数器起点和终点的来源（常量、参数、寄存器字段），以及起点是否可能是符号值。
2. **递归的层数参数**：递归函数里，某个随递归递减或递增的参数被用作切片下标或移位量。重点是 `sys/vmem.sail` 的 `pt_walk` 的 `level`：`vpn[(level + 1) * vpn_i_size - 1 .. level * vpn_i_size]`、`ppn_size_bits * level`。也查其他递归函数。
3. **下标为 `base + i*step`**：base、step 取值域小。
4. **非循环的重复符号下标写**：同一个符号下标在同一函数里被写两次以上（例如对 `X(rd)`、CSR 数组 `pmpcfg_n[idx]`、`pmpaddr_n[idx]` 的多次写）。

每个命中位置都要标出：属于哪些 clause（用 isarch 的指令列表或调用图反查，**排除向量 clause**），以及是否落在当前仍超时的 13 项标量／压缩访存上。这 13 项见 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-vmem-pmp108-20261203/codex-out/result-vmem-pmp108.md`；screen7 的全量分类在 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203/codex-out/screen7/timeouts-by-function.tsv`，非向量的到限项都算。

## 一处需要实测的事

方向 2 的关键是：在前态全符号的配置下（冻结 `load.toml`），运行到 `pt_walk` 时，`level` 起点和 `vpn_i` 的切片下标是具体值还是符号值？现有的控制量拆片可能已经把它拆成具体值了。用 1–2 分钟的短探针（例如在 `pt_walk` 入口打印 `level` 是否为 Symbolic，可以用现有的调试探针或 trace 选项，不要改源码；如果确实需要加日志，就只在本工作树临时改、不提交，报告中说明）在 LOAD 和一个仍超时的压缩访存（如 C_LH）上各看一次。作业走共享 daemon（home `scheduler/runtime/shared-20261203`），条目 id 以 `idx111-` 开头，提交前用 `scheduler/native/commands.py` 的 `validate` 校验清单，`nodes` 写 `["public-4090server", "public-Super-Server"]`，探针 `-T 32`，32 GiB。

## 交付

报告写到 `codex-out/result-index-survey111.md`，先写结论：
- 一张表：方向 × 命中位置数 × 涉及的非向量 clause 数 × 其中落在当前超时项上的数量；
- 每个方向给 1–2 个最有代表性的 Sail 位置（文件:行）和简短说明：现在是怎么处理的（下标是具体还是符号、有没有已被现有机制处理）；
- `pt_walk` 的 `level` 实测结论；
- 你判断最值得先做的方向和理由（只给判断，不实现）。

总时长上限 2 小时；单步 30 分钟没有进展就停下汇报。不改 isla 源码（临时探针除外，不提交）、不合并、不改 STATUS.md、不 push。
