# STORE 区域内写宽具体化与 RAM 写

## 方案审查

**有条件同意。** S2 的验收应比较同一输入在逐路径执行与合并执行中的异常、实际提交的写和寄存器后态。RAM 与 MMIO 成功可以共享一片带守卫的叶，但各自的效果必须保留。SB 只是区域内汇合的参照。根据 `split_misaligned`，SB 的 `(n, bytes)` 恒为 `(1, 1)`。冻结配置下 SD、SW、SH 的 `bytes` 可分别取 `{1,2,4,8}`、`{1,2,4}`、`{1,2}`，`n = width / bytes` 也随之变化。子访问宽度还用于物理检查、MMIO 范围判断以及 CLINT 的寄存器分派。SB 的 CLINT 写必返回访问异常，4 B 和 8 B 则有成功写 CLINT 的输入。可见宽度是 RAM 写原语操作数的关键差异，整条指令还存在这些可观察的后果。 [子访问拆分和循环](../../../../../sail-riscv/model/sys/vmem_utils.sail#L82) · [物理检查和 MMIO 分派](../../../../../sail-riscv/model/sys/mem.sail#L275) · [CLINT 写](../../../../../sail-riscv/model/sys/platform.sail#L142)

| 指令与叶 | 异常号和 `mtval` | RAM 写 | CLINT 寄存器后态 |
| --- | --- | --- | --- |
| SD L17／L06 | 均为 7，载荷均取原虚址 `v765` | 均为 0 | 物理检查拒绝与 CLINT 未映射分支均保持原值。L06 的 CLINT 写记录来源于共用的区域前缀，样本确认值无变化 |
| SW L19／L02 | 均为 7，载荷均取原虚址 `v765` | 均为 0 | 两种拒绝均保持原值。L02 样本确认值无变化 |
| SH L18／L07 | 均为 7，载荷均取原虚址 `v755` | 均为 0 | 两种拒绝均保持原值。L07 样本确认值无变化 |
| SD L13／L01 | 均成功，无异常 `mtval` | L13 为 0，L01 为 1 次 × 8 B | L13 样本的 `mip` 变化，L01 无变化 |
| SW L23／L22 | 均成功，无异常 `mtval` | L23 为 0，L22 为 1 次 × 4 B | L23 样本的 `mtime` 变化，L22 无变化 |

三组失败叶中的 `mtval` 比较依据同一故障地址表达式。具体数值随各叶的输入变化。Sail 中物理检查直接返回异常，CLINT 未映射分支在返回异常前没有 CLINT 寄存器赋值。历史样本仅覆盖每组中的 MMIO 叶。SB 的 L12 样本提交 1 次 × 1 B RAM 写，L03 的同一条缓存写记录受守卫抑制。成功叶可以合并的条件是 RAM 写事件、MMIO 寄存器写和异常值仍按输入正确选择。 [逐叶清单](result-store-leaf-inventory.md) · [已复核样本事实](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/sample-facts.json)

## 冻结输入诊断

使用已准备好的私有分支 `perf/store-merge-write-20261128`，基点为 `e80727c4`。诊断提交 `5d0a15aa` 记录 `StateEffect` 的来源、操作数重放、远程臂标记、写宽与地址形态，以及局部拆分的互补守卫。它保留原有拒绝条件。用 `cargo build --release --offline --bin isarch --features smt-thread-interrupt -j 16` 编译，`cargo fmt --check` 和 `git diff --check` 通过。现成工作树的分支和基点均已匹配简报，因此沿用该工作树。 [诊断构建](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis-build-final.log)

诊断使用与两小时运行字节一致的 `rv64d.ir` 和 `scenario.toml`。scheduler 任务为 `STORE_MERGE_WRITE_DIAG_20261128`，在本机 `public-Super-Server` 使用 `-T 64`，程序与逐路径限时 900 秒，外限 990 秒。沿用冻结运行的 Z3、诊断参数和 64 MiB 栈限。节点当时有在途批次，等其释放节点所有权后提交独立批次。 [命令和环境](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/command.json) · [任务参数](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/batch.json) · [进程记录](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/process.json)

**直接拒绝点是 `Memory::speculative_ram_write` 的 `bytes == 0` 分支。** SW 和 SD 的首个正宽候选已在本地区域内通过 RAM 写检查，第二次拆分选出的零位候选被具体化成空位向量。随后 `LocalFrame::write_ram` 返回 `StateEffect`。下表中的编号沿用两小时逐叶清单，行号来自本次诊断。 [零字节检查](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/memory.rs#L356) · [拒绝返回](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/executor/frame.rs#L637)

| task | 两小时清单编号 | 本次结果 | 日志 |
| --- | --- | --- | --- |
| 274 SW | Q07／Q08 | 在 `sail_mem_write@44` 以数据位长符号 `41069` 拆分。第一次选 32 位，4 B 通过。第二次选 0 位，具体化成 0 B。两次均登记 `RetryOperand`，分支查询处于延后状态。 | [32 位](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92760) · [4 B 放行](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92764) · [0 位](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92767) |
| 274 SW | Q09／Q10 | 约 683.84 秒，0 B 在本地重放臂触发 `StateEffect`。内层 `checked_mem_write@13` 尝试 37964 在该指令失败，外层 `@6` 尝试 37961 记录同一失败并部分提交。 | [零字节检查](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92771) · [内外层归因](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92785) |
| 273 SD | Q12／Q15 | 同一指令先选 64 位并放行 8 B，随后选 0 位。Q12 对应第一次局部拆分，第二次对应逐叶清单中的 Q15。两个守卫拆分的分支查询均处于延后状态。 | [64 位](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94772) · [8 B 放行](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94776) · [0 位](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94954) |
| 273 SD | Q13／Q14 | 约 841.45 秒，0 B 同样在本地重放臂触发 `StateEffect`。内层 `@13` 尝试 38057 失败，外层 `@6` 尝试 38054 部分提交。 | [零字节检查](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94957) · [内外层归因](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94971) |
| 276 SB | 对照 | `sail_mem_write@44` 的同一原语把数据位长具体化为 8 位，1 B 通过，无需局部拆分。根尝试 35768 在 14.60 秒内成功汇合。 | [请求操作数](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L83888) · [1 B 放行](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L83889) · [根结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L85041) |

三个 task 到达写原语时地址均为符号值，RAM 版本均存在，远程臂标记均为假。显式的请求宽度在 SB 中也仍用符号值表示。`write_mem#` 的实现将地址和写入数据传给 `write_ram`，实际写宽从数据位长计算。正宽臂在无不透明区时通过。同窗另见 SB 在 `vmem_write_addr@135` 的独立准入拒绝，来自调用效应检查。 [写原语](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/primop/memory.rs#L44) · [数据字节数](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/memory.rs#L1294) · [SB 独立拒绝](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L85063)

Sail 中 `bytes > 0`，该子访问切片从 `8 * offset * bytes` 到 `8 * (offset + 1) * bytes - 1`，所以有效位长是 `8 * bytes`。通用变长位向量具体化允许从 `0..=cap` 中选值，局部拆分又允许尚待验证的守卫进入执行。实测中的零位守卫因此先到了写准入检查。这里对零宽不可达的判断来自 Sail 切片与宽度契约，本轮未单独对冻结 SMT 前缀求证该守卫。仍需确认零值进入结构有限域的具体位置，才能判断应在哪一层去除它。 [Sail 宽度契约](../../../../../sail-riscv/model/sys/vmem_utils.sail#L79) · [数据切片](../../../../../sail-riscv/model/sys/vmem_utils.sail#L262) · [通用具体化边界](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/primop/sym_bits.rs#L7) · [分支可行性](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/executor/region_merge.rs#L319)

## 停止点与修法选项

实测将修复点移到了候选位长的可达性或约束传递。顺序内存回调对 0 字节写入会触发 panic，因此放宽写准入无法修复该路径。按简报的变更方案停止条件，本轮保留独立诊断提交，没有选定新方案。 [顺序内存零宽约束](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/memory/sequential.rs#L255)

1. 在具体化边界保留数据位长与切片端点的关系，用结构证明或精确有限域判定缩小候选。只有已证明不可能的位长可从候选集合去除。通用切片仍需正确处理合法的空位向量。
2. 在零位候选进入 RAM 写前单独判定该臂。先走现有结构判定，仍不确定时复用统一的求解入口。判死的臂可回收，仍可达的零宽写沿用现有拒绝。这个方案处理范围更窄，代价是可能在延后查询区域引入一次提前检查。

取得 SB、SW、SD 全部证据后，经 scheduler 提前取消。监督器在 870.32 秒确认退出，调度结果为 `cancelled`、退出码 143，已核对 isarch 进程退出。按简报停在第二步，功能红测、功能回归、1800 秒基线／候选对照和新样本复核均未启动。 [scheduler 退出证据](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/scheduler/results.jsonl)

## 修法 2 的实现与测量

功能提交为 `b92d363b`，父提交为 `c21020be`。私有分支顶端保留重放后的诊断提交 `7ee2f031`。回归和同窗的候选二进制直接从功能提交构建，STORE 两组都使用同一个 Z3 安装及 `smt-thread-interrupt` 构建。初次恢复时已核对 scheduler 队列与运行目录，1800 秒任务此前尚未派发。编译配额不足时，清理本轮基线工作树的可重建调试产物后重试。 [候选构建](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/feature-build.log) · [基线构建](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/baseline-c210-build.log)

遵循 Astra 评审第 1.1 节，普通指令拒绝和操作数重试拒绝在转换成前缀切点前共用一个窄接口。它要求当前指令仍在独立候选片段入口，活动 owner 与完整守卫同属于该片段保存点，失败指令至多新增纯定义。先用结构证据，其后调用统一候选检查。证实不可达后，只清除当前指令保存点及该继续片段。较早的安全义务有可达反例或无法确认时，保留原拒绝交给既有流程，以防祖先随后无继续片段时回滚掉旧义务。无法确认片段归属、无 SMT、强制或限额出口维持既有处置。 [Astra 评审](../../../../path_merge_calibration_20261128/plan-review-astra.md#11-的反例与可实现的边界) · [入口校验](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/smt/transaction.rs) · [拒绝处理](../../../../../.worktree/isla-store-merge-write-20261128/isla-lib/src/executor/region_merge/prefix_commit.rs)

| 回归 | 结果 |
| --- | --- |
| TDD | 旧版将零位不可达夹具保留为 3 叶，目标为 1 叶。收窄版 3 个测试通过，覆盖可达正宽、上界含零而完整前提排除零、真实可达零宽、较早可达的延后断言反例，以及已经写 RAM 的兄弟片段。逐输入核对返回结果和实际写宽。 [红测](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/scoped-red.log) · [绿测](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/scoped-green.log) |
| 格式与 Rust | `cargo fmt --check` 和 `git diff --check` 通过。isla-lib 1478 通过、0 失败、27 忽略，精确过滤既有失败 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。isla 套件退出 0，其主库 306 项通过。为编码回环测试在两份专用工作树链接冻结的 `rv64d.ir`。 [isla-lib](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/isla-lib.log) · [isla 套件](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/isla.log) |
| Sail I1–I8 | B64／B129 各跑 off、recursive、flat。两组均为 44 项通过、4 项 I8 形状失败。I8 在两种位宽的两种合并模式中均为预期 2 叶、实际 4 叶。48 份路径 JSON 在按路径重排后逐字段一致。 [基线](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/sail-A.log) · [候选](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/sail-B.log) · [路径比较](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/sail-comparison.json) |
| MRET | `make -o build-isarch solve-MRET -j 8 THREADS=8` 使用已构建的候选二进制。退出 0，生成 2 条用例，错误和未完成路径均为 0。 [MRET 结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/regression/mret/rv64_zMRET.json) |

首次实际运行两组于 04:10:03 同窗启动。约 1523 秒时，scheduler 写入状态文件遇到磁盘配额错误并退出。候选收到 SIGTERM 后开始发布部分缓存，写二进制条目时也触发配额错误。两版均无可读缓存清单。中途日志保留了三次回收和 SD、SW、SH 的区域汇合证据。复跑继续使用同一对冻结二进制，临时目录指向 `/data1/baiyifan/tmp-codex`，已清理本任务的可重建编译产物。 [中断证据](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800/scheduler-retry.log) · [中断窗口统计](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800/summary.json)

### STORE 1800 秒同窗

基线与候选在 `public-Super-Server` 随同一个 scheduler 预约启动，各用 `-T 64`。包装器的启动记录相差 0.212 毫秒。逐路径和程序限时均为 1800 秒，外限 1890 秒。首个调度器因磁盘配额在排队阶段退出，经核对两版均尚未启动。清理本轮的可重建调试产物后重新派发。 [A 命令](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/command.json) · [B 命令](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/command.json) · [预约与退出](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/scheduler-retry/results.jsonl)

| 指标 | A 基线 | B 候选 |
| --- | ---: | ---: |
| 整场墙钟秒 | 1805.062 | 1805.204 |
| 成功根 | 84 | 86 |
| 未完成路径 | 7 | 3 |
| 原生 Z3 检查次数 | 223 | 187 |
| 原生 Z3 检查累计秒 | 7704.073 | 5562.554 |
| 拒绝前片段检查次数 | 0 | 3 |
| 不可达片段回收次数 | 0 | 3 |
| 拒绝前片段检查累计秒 | 0.000 | 60.222 |
| 其中原生检查次数 | 0 | 6 |
| 其中原生检查累计秒 | 0.000 | 8.866 |
| 分叉总数 | 21 | 14 |
| 推演拒绝总数 | 25 | 26 |
| 发布叶数 | 16 | 12 |

原生秒数按日志中已完成的 `CheckSat` 与 `CheckSatAssuming` 累加。片段检查时间还含结构判定与安全义务确认。成功根按 `merge_root_end.outcome=success` 计。 [A 日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/raw.log) · [B 日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/raw.log) · [结构化汇总](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/summary.json)

| 原六个拒绝键 | A 基线 | B 候选 |
| --- | ---: | ---: |
| `vmem_write_addr@106 → vmem_write_addr@135`（`StateEffect`） | 4 | 4 |
| `sail_mem_write@44 → sail_mem_write@44`（`RetryOperand`） | 6 | 12 |
| `clint_store@454 → clint_store@454`（`RetryOperand`） | 5 | 3 |
| `checked_mem_write@6 → sail_mem_write@44`（`StateEffect`） | 3 | 0 |
| `checked_mem_write@13 → sail_mem_write@44`（`StateEffect`） | 3 | 0 |
| `vmem_write_addr@218 → vmem_write_addr@135`（`StateEffect`） | 3 | 4 |

A 另记录 `translateAddrWithPBMT@13 → translateAddrWithPBMT@13` 的 `ProgramStopped` 1 次。B 另记录 `vmem_write_addr@291 → vmem_write_addr@135` 的 `StateEffect` 3 次。

| 分叉函数与源码位置 | A 基线 | B 候选 |
| --- | ---: | ---: |
| `checked_mem_write` · `sys/mem.sail 287:4 - 287:11` | 3 | 0 |
| `checked_mem_write` · `sys/mem.sail 289:6 - 294:7` | 3 | 0 |
| `sail_mem_write` · `/home/baiyifan/.opam/default/bin/../share/sail/lib/concurrency_interface/read_write_v1.sail 241:20 - 241:68` | 5 | 0 |
| `vmem_write_addr` · `sys/vmem_utils.sail 234:2 - 277:18` | 0 | 3 |
| `vmem_write_addr` · `sys/vmem_utils.sail 239:6 - 239:15` | 4 | 4 |
| `vmem_write_addr` · `sys/vmem_utils.sail 264:14 - 264:20` | 3 | 4 |
| `width_enc_forwards` · `1524:0 - 0:0` | 1 | 1 |
| `width_enc_forwards` · `1533:0 - 0:0` | 1 | 1 |
| `width_enc_forwards` · `1542:0 - 0:0` | 1 | 1 |

| task 的 `checked_mem_write@6` 结果 | A 基线 | B 候选 |
| --- | --- | --- |
| 273 SD | `partial_commit_prefix` · 11.33 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/raw.log#L94090) | `success` · 55.10 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/raw.log#L91470) |
| 274 SW | `partial_commit_prefix` · 11.19 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/raw.log#L91769) | `success` · 56.25 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/raw.log#L92049) |
| 275 SH | `partial_commit_prefix` · 11.48 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/raw.log#L94068) | `success` · 51.97 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/raw.log#L93690) |
| 276 SB | `success` · 14.35 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/raw.log#L85297) | `success` · 13.58 秒 · [日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/raw.log#L90240) |

| task | A 基线叶数 | B 候选叶数 |
| --- | ---: | ---: |
| 273 SD | 5 | 3 |
| 274 SW | 5 | 3 |
| 275 SH | 3 | 3 |
| 276 SB | 3 | 3 |

两组发布缓存的路径段和共享段均解码至文件末尾。逐叶的异常号和 `mtval` 取自访存异常载荷。每个写事件列出地址和宽度，有守卫的事件仅在守卫为真时提交。CLINT 列给出符号前后态不同的寄存器，样本列另给已导出输入的实际值变化。样本列中的三项数字依次是接纳、一致与不一致的路径数。

**A** 导出 13/16 份代表样本，13 份经 `--check-samples` 接纳且一致。 [缓存清单](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/cache/STORE/manifest.json) · [逐叶提取](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/cache-leaves.json)

| 叶／task | 返回 | 异常号 | `mtval` | RAM 写事件 | CLINT 符号后态可能变化 | 样本 |
| --- | --- | --- | --- | --- | --- | --- |
| L01／273 SD | `Retire_Success` | — | — | `v48244` ×1／8 B | 无 | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L01/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L01/check.json) |
| L05／273 SD | `Memory_Exception` | 7 | `v765` | 0 | mtime、mtimecmp、mip | 7／`0x0000000000000080`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L05/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L05/check.json) |
| L06／273 SD | `Memory_Exception` | 6/7/15 | `v765` | 0 | 无 | 15／`0xdd00027fff4443fd`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L06/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L06/check.json) |
| L09／273 SD | `Retire_Success` | — | — | 0 | mtime、mtimecmp、mip | `Retire_Success`，CLINT mip，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L09/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L09/check.json) |
| L11／273 SD | `Memory_Exception` | 7 | `v765` | 0 | 无 | 导出到限，无完整样本，退出码 137，310.1 秒 · [读回结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L11/exit.json) |
| L02／274 SW | `Memory_Exception` | 7 | `v765` | 0 | mtime、mtimecmp、mip | 7／`0x00000000380004a8`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L02/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L02/check.json) |
| L04／274 SW | `Memory_Exception` | 6/7/15 | `v765` | 0 | 无 | 15／`0x6802107f8fed1e1f`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L04/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L04/check.json) |
| L13／274 SW | `Memory_Exception` | 7 | `v765` | 0 | 无 | 导出到限，无完整样本，退出码 137，310.1 秒 · [读回结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L13/exit.json) |
| L15／274 SW | `Retire_Success` | — | — | `v48246` ×1／4 B | 无 | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L15/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L15/check.json) |
| L16／274 SW | `Retire_Success` | — | — | 0 | mtime、mtimecmp、mip | `Retire_Success`，CLINT mtime，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L16/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L16/check.json) |
| L10／275 SH | `Retire_Success` | — | — | `v48236` ×1／2 B | 无 | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L10/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L10/check.json) |
| L12／275 SH | `Memory_Exception` | 7 | `v755` | 0 | 无 | 导出到限，无完整样本，退出码 137，310.2 秒 · [读回结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L12/exit.json) |
| L14／275 SH | `Memory_Exception` | 6/7/15 | `v755` | 0 | 无 | 7／`0x0000000000000231`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L14/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L14/check.json) |
| L03／276 SB | `Memory_Exception` | 7 | `v468` | `v41052` ×1／1 B（守卫） | mtimecmp、mip | 7／`0x01ffaa901bffffff`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L03/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L03/check.json) |
| L07／276 SB | `Memory_Exception` | 7/15 | `v468` | 0 | 无 | 15／`0x8f070060003ff010`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L07/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L07/check.json) |
| L08／276 SB | `Retire_Success` | — | — | `v41052` ×1／1 B（守卫） | mtimecmp、mip | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-readback/L08/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/leaf-check/L08/check.json) |

**B** 导出 11/12 份代表样本，11 份经 `--check-samples` 接纳且一致。 [缓存清单](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/cache/STORE/manifest.json) · [逐叶提取](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/cache-leaves.json)

| 叶／task | 返回 | 异常号 | `mtval` | RAM 写事件 | CLINT 符号后态可能变化 | 样本 |
| --- | --- | --- | --- | --- | --- | --- |
| L03／273 SD | `Memory_Exception` | 6/7/15 | `v765` | 0 | 无 | 15／`0xdd00027fff4443fd`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L03/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L03/check.json) |
| L04／273 SD | `Retire_Success` | — | — | `v48240` ×1／8 B（守卫），`v48240` ×1／4 B（守卫），`v48240` ×1／2 B（守卫），`v48240` ×1／1 B（守卫） | mtime、mtimecmp、mip | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L04/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L04/check.json) |
| L09／273 SD | `Memory_Exception` | 7 | `v765` | `v48240` ×1／8 B（守卫），`v48240` ×1／4 B（守卫），`v48240` ×1／2 B（守卫），`v48240` ×1／1 B（守卫） | mtime、mtimecmp、mip | 7／`0x0120007fc0003008`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L09/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L09/check.json) |
| L02／274 SW | `Memory_Exception` | 6/7/15 | `v765` | 0 | 无 | 15／`0x6802107f8fed1e1f`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L02/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L02/check.json) |
| L08／274 SW | `Retire_Success` | — | — | `v48240` ×1／4 B（守卫），`v48240` ×1／8 B（守卫），`v48240` ×1／2 B（守卫），`v48240` ×1／1 B（守卫） | mtime、mtimecmp、mip | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L08/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L08/check.json) |
| L12／274 SW | `Memory_Exception` | 7 | `v765` | `v48240` ×1／4 B（守卫），`v48240` ×1／8 B（守卫），`v48240` ×1／2 B（守卫），`v48240` ×1／1 B（守卫） | mtime、mtimecmp、mip | 导出到限，无完整样本，退出码 137，310.1 秒 · [读回结果](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L12/exit.json) |
| L07／275 SH | `Retire_Success` | — | — | `v48230` ×1／2 B（守卫），`v48230` ×1／8 B（守卫），`v48230` ×1／4 B（守卫），`v48230` ×1／1 B（守卫） | mtime、mtimecmp、mip | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L07/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L07/check.json) |
| L10／275 SH | `Memory_Exception` | 7 | `v755` | `v48230` ×1／2 B（守卫），`v48230` ×1／8 B（守卫），`v48230` ×1／4 B（守卫），`v48230` ×1／1 B（守卫） | mtime、mtimecmp、mip | 7／`0x0101114080000bc8`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L10/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L10/check.json) |
| L11／275 SH | `Memory_Exception` | 6/7/15 | `v755` | 0 | 无 | 7／`0x0000000000000231`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L11/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L11/check.json) |
| L01／276 SB | `Memory_Exception` | 7 | `v468` | `v41052` ×1／1 B（守卫） | mtimecmp、mip | 7／`0x01ffaa901bffffff`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L01/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L01/check.json) |
| L05／276 SB | `Memory_Exception` | 7/15 | `v468` | 0 | 无 | 15／`0x8f070060003ff010`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L05/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L05/check.json) |
| L06／276 SB | `Retire_Success` | — | — | `v41052` ×1／1 B（守卫） | mtimecmp、mip | `Retire_Success`，CLINT 无，一致 · [样本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-readback/L06/sample.jsonl) · [复核](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/leaf-check/L06/check.json) |

### 逐叶样本复核

第一次样本预约在创建运行目录时触发磁盘配额，样本进程尚未启动。为减少磁盘占用，无损归档本任务两份旧二进制，待本机节点释放后重新预约。逐叶复制原缓存条目和父段链，只重编号引用。每次最多并行两个 `-T 64` 进程，单叶缓存置于 `/data1/baiyifan/tmp-codex`，该叶的导出与复核结束后释放。选取每叶首个完整样本，导出限时 300 秒，`--check-samples` 限时 180 秒，均使用该版冻结二进制。 [首次提交](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/samples-scheduler.log) · [任务和环境](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/samples-task.json) · [逐叶执行脚本](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/check-inventory.py)

| 样本指标 | A 基线 | B 候选 |
| --- | ---: | ---: |
| 发布叶 | 16 | 12 |
| 有读回退出记录 | 16 | 12 |
| 完整样本 | 13 | 11 |
| 有复核判定 | 13 | 11 |
| 复核接纳 | 13 | 11 |
| 复核接纳且一致 | 13 | 11 |
| 有不一致的样本 | 0 | 0 |
| 无完整样本 | 3 | 1 |
| 已导出但无复核判定 | 0 | 0 |

scheduler 确认样本批次退出，耗时 3017.2 秒，退出码 0。两组缓存均为 1800 秒到限时的部分发布，样本复核覆盖表中记录的具体输入。 [scheduler 退出](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/samples-scheduler-retry/results.jsonl) [逐组退出](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/samples-exit.json) · [A 样本日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/A/samples.log) · [B 样本日志](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/method-2/store-1800-final/B/samples.log)

候选回收 3 个不可达继续片段。SD、SW、SH 在目标写入区域均完成汇合，两个指向 RAM 写的拒绝键各由 3 次降至 0 次。整场未完成路径由 7 降至 3，原生 Z3 累计秒下降 27.8%。总推演拒绝由 25 增至 26，其中 `sail_mem_write@44` 的 `RetryOperand` 由 6 增至 12。

### Claude 复核：`sail_mem_write@44` 的 `RetryOperand` “6→12”（2026-11-28）

按 `merge_value_reject` 逐事件去重计数（`store-1800-final/{A,B}/raw.log`），`sail_mem_write`（来源 `checked_mem_write@13`）的 `RetryOperand` 为 A 3 次、B 3 次，`clint_store@38` 各 3 次；全部是 `local_arm_rejected`，即区域内局部重试臂的正常具体化步骤（符号写宽拆成 8／4／2／1 字节带守卫写），所在根在 B 中均汇合成功。上表“原六个拒绝键”的 6→12 来自快照累计口径，不代表拒绝增多。
