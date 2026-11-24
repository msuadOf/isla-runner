# 阶段 1 符号标量具体化

**五个真实 LOAD 读请求均从 65 个候选收窄到 4 个，在 `sail_mem_read@78` 的有限域拒绝和操作数回退均为零。** 从原始前缀独立回放，五次都证明读长只能落在 `{1,2,4,8}`。在线执行继续进入后续区域；1800 秒到限时有 11 条已认证正常终态，五个后继根尚未结束，未发布完整 DAG。按简报未启动 STORE。开关维持默认关闭。 [逐请求证据](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/read-roots.json) · [五次独立证明](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/type-membership-all.json) · [终态和发布检查](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/stage1-metrics.json)

| LOAD 观测窗 | 有限域活跃栈 | 结果 |
| --- | ---: | --- |
| 上轮基线，30–570 秒 | 112/133（84.2%） | 旧读长候选 |
| 本阶段独立 600 秒，30–570 秒 | 76/133（57.1%） | 范围证明调整前版本，有限域拒绝为零 |
| 最终版，30–570 秒 | 81/133（60.9%） | 600 秒累计 126 次载荷拆片，有限域拒绝为零 |
| 最终版，30–1770 秒 | 169/366（46.2%） | 原生可满足性检查 133/366，七个原始长根均已汇合 |
| 最终版，1500–1770 秒 | 42/50（84.0%） | 末次快照中四个后继根在 `pmpRangeMatch@11`，另一个在 `pmpCheck@80` |

最终版运行快照记录 16 个已提交任务，完成 11 个。全窗累计 150 次 `SpeculativeRejectReason::UnionPayload`，两次 `SpeculativeRejectReason::UnknownDeferredMode` 均发生于 `set_X@31`。五个读长请求的记录均为 `input_domain_obligation=true`、`requires_checked_replay=false`，到限仍无这些根的出口认证事件。普通重试对照版有 16 条正常终态，其中五条来自翻译错误侧；终态数不足以判断哪版更快完成整个 DAG。下一步若定位长根，可复用已归档的末窗栈和未结束根，检查后续 PMP 比较与汇合处的有限域重复推导。 [最终版栈分账](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/hotspots.json) · [最终版调度记录](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/scheduler-result.json)

所有 LOAD 使用 scheduler 的 `public-Super-Server`、`-T 64` 和 64 GiB RSS 配额。独立短跑的程序与外限为 600／660 秒，长跑为 1800／1860 秒。采样器负责整程序墙钟预算，isarch 自身沿用对照配置的逐路径 3600 秒。最终版实际运行 1802.07 秒，峰值 RSS 11.14 GiB，59/59 次采样成功；子进程到预算按 SIGTERM 收尾，调度器返回 0，进程和进程组均已退出。 [命令](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/argv.txt) · [终止及资源](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/exit.json) · [进程核对](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/audit.json)

最终源码通过 106 项库定向测试、3 项终止摘要测试、3 项 scheduler 测试、格式检查及 release 构建。开启标量解析器的 MRET 正常产出 2 条用例。 [库](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/certified-library.log) · [终止摘要](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/certified-terminal.log) · [scheduler](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/scheduler-reason-green.log) · [release](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/release-choice-proof.log) · [MRET](../../../../../.worktree/isla-stage1-resolver-20261123/output/log/MRET.log)

基线为 Isla `e7c88a40`，分支为 `perf/stage1-resolver-20261123`。读请求的范围由非空位向量及 u32 位宽决定，合法字节数为 `1..=u32::MAX/8`。基线在三个普通 RAM 请求上留下 36 个不能证明满足此条件的候选。地址的区域边界另由 memory 检查。[上轮运行](result-read-mem-bytes.md)

## 普通重试版本的 LOAD 对照

在开启普通路径核验的 1800 秒实验中，七个原始长根均已汇合，五次 `sail_mem_read@78` 均处理了含 36 个越界值的 65 值上界。五次都记录了 29 个范围内的值，随后以 `SpeculativeRejectReason::RetryOperand` 撤销推演。普通执行多认证了五条翻译错误侧终态，最后共 16 条正常终态、21 个已提交任务。读请求所在的互补分支未全部结束。记录中 `SpeculativeRejectReason::UnknownFiniteDomain` 为零，未发布完整 DAG。[原始任务、累计计数及终态](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-checked/stage1-metrics.json)

这场实验程序预算 1800 秒、外限 1860 秒，采样器实际运行 1801.97 秒，峰值 RSS 11.79 GiB，59/59 个采样点成功。30–570 秒的 133 条活跃栈中，67 条进入有限域（50.4%）。全窗 389 条中有限域占 122 条、原生可满足性检查占 199 条。1500–1770 秒的 65 条中，原生检查占 63 条，有限域占 2 条。程序按采样器预算终止，调度任务返回 0，子进程及其进程组均已回收。[采样](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-checked/hotspots.json) · [调度](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-checked/scheduler-result.json) · [进程核对](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-checked/audit.json)

## 五个真实读请求的越界证明

在 `load1800-witness` 中，`--obligation-dump-dir` 在加入范围假设之前导出了五个 `sail_mem_read@78` 的前缀。用同一官方 Z3 检查“此前所有条件成立，且读长不在 `{1,2,4,8}`”时，五份均得到 UNSAT，耗时 2.64–3.04 秒。这个结果同时排除了原上界中的 36 个越界值和另外 25 个范围内的候选。单值可达性另行检查。以第一个请求为例，4 和 8 字节分别得到 UNSAT，1 和 2 字节各在 30 秒内未判定。直接查询“越过通用字节范围”时，四个请求得到 UNSAT，另一个在 30 秒及 120 秒内未返回判定；该请求的更强集合覆盖查询在 2.73 秒得到 UNSAT。该实验的采样器实际运行 1801.92 秒，59/59 个采样点成功，程序和进程组均已回收。[原始 SMT 查询](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/obligations) · [五次检查](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/type-membership-all.json) · [单值可达性](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/legal-witness-first.json) · [单独检查字节数范围](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/range-replay.json) · [调度](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-witness/scheduler-result.json)

冻结 IR 的 `split_misaligned` 对齐分支直接返回调用方宽度，另一分支用地址末尾零位数计算每次读长。LOAD 执行入口和 `vmem_read_addr` 会约束原始宽度。导出查询的目标正是两种结果的 ITE。实现只沿 SMT 的 ITE 值臂、别名、截取和扩展寻找已声明输入的有限域，测试改用 `{2,16}`。该有限域只用于提出待验证的候选集。区域出口要证明整个原前缀都满足范围和集合约束；若另一个值臂可以产生 32，测试得到 SAT，回滚后仍能取 32。在有效集合缺少证据时沿用普通重试。[冻结 IR](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L58249) · [回归改动前](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/choice-proof-red.log) · [最终 106 项验证](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/certified-library.log)

## 已实现的行为

本节记录阶段 1 的受测版本。2026-11-24 的缺省值候选已将 `symbolic_scalar_resolver` 的缺省值改为开启。 [缺省值变更报告](result-defaults-on-1124.md)

`symbolic_scalar_resolver` 默认关闭。开启后，整数窄化先查定义登记时计算的位宽上界，再查有限候选；位宽、长度、向量下标和读长通过 `resolve_scalar`、`resolve_scalar_choice` 进入同一套推导。能直接表示为 SMT 位向量的移位和索引继续走符号运算。普通断言保留独立的翻译缓存，定义级摘要随定义登记；断言的新后缀按需索引，活动守卫按完整事务栈求交。操作数上界可以跨源位置沿同一符号向内继承，切换到兄弟臂时重新取当前前缀。互补拆分仍由现有重试入口执行。[标量入口](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/smt/finite_domain/scalar.rs) · [重试入口](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/executor/symbolic_length.rs) · [CLI 和 TOML](../../../../../.worktree/isla-stage1-resolver-20261123/specs/isarch-cli.md)

联合枚举按锚点依赖预筛断言。已证真的无关断言可跳过，已证假的断言排除整个前缀，尚未判定的断言保留。跨线程移交时，`RemoteArrival` 携带定义级位宽摘要。接收端用同一 `SymRemap` 改名，只为实际导入的定义恢复摘要。守卫事实从已改名的断言后缀恢复。定向测试在接收端保留一个与发送端原编号相同的自由变量，确认该变量仍可取 `-9`，而已经排除死臂的目标变量不能取 `-9`。[联合枚举](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs) · [跨线程测试](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/smt/finite_domain/tests.rs)

读长需要落在 `1..=u32::MAX/8` 字节。若候选同时含合法和越界值，延后区域只有在能按原前缀登记越界反例时才继续拆分合法值。测试用 0 和 4 字节两个候选，0 字节可达时出口检查返回 `Sat`，区域无法获得安全认证。只有 4 字节可达时，合法臂保留。无 SMT 模式不使用这条证明路径。RAM 的地址范围仍由 memory 检查。[范围义务及测试](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/smt/finite_domain/tests.rs)

## 验证与取舍

| 检查 | 结果与证据 |
| --- | --- |
| 有限域、读长与合并诊断 | `cargo test --offline -p isla-lib --lib -- smt::finite_domain::tests ptwalk_bound_tests every_smt_error every_rejection_reason merge_diagnostics` 加上读事件回归后通过 46 项。夹具由 level 控制 ITE，再乘以 3 生成长度。逐原语对照具体值，还用即时 SMT 核对双臂、撤销及候选可达性。读长专测用 64 位左移生成零及 64 个二次幂；允许的 29 个候选与原上界的差为 36。分别验证受守卫保护和有可达越界值的前缀。 [库测试](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/materialization-tests.log) |
| 终止摘要与消费者 | `cargo test --offline -p isla --lib -- terminal_query_solver_failures_follow_path_policy unknown_taxonomy_counts_each_terminal_reason finalize_cases_终值超时不能进入可重放gen` 通过 3 项。scheduler 的 `test_stop_policy.py` 通过 3 项，其中两种新键在改动前均触发断言失败。 [终止摘要](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/verified-terminal.log) · [scheduler](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/scheduler-reason-green.log) |
| 构建与入口 | `cargo fmt --all --check`、`git diff --check` 和 `cargo build --offline --release --bin isarch` 通过。使用 release 构建并开启该开关，`make -o build-isarch solve-MRET` 通过，产出 2 条用例，线程数 2，程序限时 60 秒、外限 75 秒。LOAD 用同一冻结 RV64 IR、B-retry 配置、`-T 64`、direct 版 Z3 包装及官方 Z3；未知和路径超时策略均为 panic。 [release](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/release-checked.log) · [MRET 输出](../../../../../.worktree/isla-stage1-resolver-20261123/output/log/MRET.log) |

首轮长跑在约 160 秒出现线程栈溢出。退出采样先定位到 `finite_domain::bound` 沿布尔定义递归，改为显式栈后，短路与共享定义缓存的测试通过；同负载的另一个退出栈显示 82 层守卫值复制，外层是反复进入的消费者区域。单独把前缀索引移到堆上仍在 157 秒退出，故已撤回。最终在可选的标量机制开启时，区域臂进入 `run_loop` 前按需扩展本线程栈，复用 `stacker`。两次调整均保留候选、嵌套深度和分支规则。 [第一次退出栈](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load-stack/fault-stack.txt) · [第二次退出栈](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load-stack-v4/fault-stack.txt)

600 秒的一次初测受 GDB 超时后进程暂停影响。后续采样器在超时后恢复本任务的子进程。独立复测程序限时 600 秒、外限 660 秒，执行 601.57 秒，峰值 RSS 8.93 GiB，19/19 次采样成功。有限域家族为 76/133 条活跃栈（57.1%），上轮基线同窗为 112/133（84.2%）。最后的累计快照为 126 次 `SpeculativeRejectReason::UnionPayload`，有限域拒绝计数为 0。[600 秒调度与资源](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load600-final/scheduler-result.json) · [栈分账](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load600-final/hotspots.json) · [计数](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load600-final/stage1-metrics.json)

一次共享队列的预约因 scheduler SQLite 锁错误停在启动阶段，执行器未启动。已对该 job 单独发出取消请求。共享目录仍标记 `RESERVED`、队列仍标记 `running`，没有本机执行器记录；共享控制库保留原状。 [未启动的预约及取消标记](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-v6/reservation.json)复验沿用同一 scheduler 和本机节点，给任务单独的控制数据库，收尾时将控制记录复制到数据盘。程序数据、日志和采样始终写入工作树。调整顺序前的一场长跑在外限 1860 秒时结束，程序实际运行 1787.26 秒。七个原始根全部汇合，保留 11 条已认证正常终态，尚无完整 DAG。末段采样定位到比较操作数的联合枚举。现实现先用完整守卫栈投影目标，保留最近重试臂的比较剪枝；若仍有混合候选且可登记范围义务，就交给出口证明，其他情形继续展开外层比较操作数。 [预约记录](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-v6/reservation.json) · [上次长跑](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-final/stage1-metrics.json) · [逐栈记录](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-final/decoded-stacks.jsonl)

实际读长的下一场复验取得了逐请求记录。文件 22 第 182 行对应 `sail_mem_read@78`，两个请求各报告 65 个候选、36 个越界。第一个完成范围处理的请求为剩余 29 个候选登记了义务，随后程序在 1460.84 秒退出，Z3 输出 `Overflow encountered when expanding vector`。日志没有给出触发该错误的具体位宽。这次结果表明，表示范围检查通过后，直接构造不同位宽的结果仍有风险。最后的实现对这种多值情况返回 `SpeculativeRejectReason::RetryOperand`：推演撤销包括范围假设在内的修改，普通路径可从原前缀用模型分别检查候选与补集。仅余单值时仍可用原前缀的范围反例在出口认证。此策略对需要范围证明的标量消费者统一生效，范围与候选数均沿用原定义。 [真实请求](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-range/stage1-metrics.json) · [原始错误](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-range/raw.log) · [收尾](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-range/exit.json)

随后补齐了随保存点增量维护的实现。普通断言和活动守卫各自保存谓词边界和符号旧值，首次查询只索引新后缀，回滚恢复旧值。提交时给已有断言包上守卫，从改写位置重新索引。符号重绑会使原解释失效，需重建。回归夹具的两个子臂各推入一条断言和一个守卫，原版访问 10 次，新版访问 4 次，撤销后的自由符号仍可取其他值。共享钩子位于 `smt/transaction.rs:257,328,389,425,469,812`。[红测](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/incremental-red.log) · [事务与读写回归](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/witness-scope-tests.log)

事务增量版本的库测试用 `cargo test --offline -p isla-lib --lib -- --test-threads=1 smt::finite_domain::tests ptwalk_bound_tests every_smt_error every_rejection_reason merge_diagnostics symbolic_finite_domain smt::transaction_tests region_finite_domain_read_size`，104 项通过。一次并行混跑中，有 28 项在构造 solver 前因全局 SMT tactic 尚未初始化而失败；串行同组复验全部通过。范围反例回放另外用两个已知可行的前缀验证，包含零字节时得到 SAT，仅允许 4 字节时得到 UNSAT。[并行混跑](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/final-scope-tests.log) · [104 项复验](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/witness-scope-tests.log)

对析取等式产生的多值上界，前缀索引也分别缓存普通断言与各层活动守卫。首次查询的符号按已有守卫推导，新增子臂只扩展末层，回到父臂直接复用该层候选。回滚声明或重绑会撤销对应缓存。测试以两条兄弟臂分别选择 2 和 3，恢复父臂时原版需访问 3 个布尔节点，新版为 0，父臂的候选仍为 `[2,3]`。该缓存版本库定向测试通过 105 项。 [有限集红测](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/guard-set-red.log) · [最终库测试](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/final-library.log) · [最终构建](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/release-guard-set.log)

共享代码涉及 `executor/region_arm.rs:284,295`（摘要及重命名）、`executor/region_merge/parallel_arms.rs:228,572`（包的导出与导入）、`executor/region_engine.rs:62,675`（按需扩栈、拒绝分类）及 `executor/region_merge.rs:731`（拒绝分类）。`config/path_merge.rs`、`config/region_options.rs` 和 `src/isarch/region_options.rs` 接入默认关闭的配置。JSON 输出还涉及 `error.rs`、`executor/speculation.rs`、`executor/stats/`、`smt/query.rs`、`src/isarch/exec.rs` 与对应测试。共享的命名宏取自同基线的改名提交 `c1cf9087`。本阶段按简报保留未提交工作树。

## JSON 原因名

此工作树把序列化、`Display`、拒绝统计及路径终止摘要统一为带类型名的形式。区域拒绝和错误详情各保留自己的类型。例如单条超时可同时产生区域原因 `SpeculativeRejectReason::Z3Timeout` 和详情 `SmtError::Z3Timeout`。未完成路径的 Poison 原因是 `Val::Poison`。同一处变体声明生成枚举和变体名，遍历测试逐项比较序列化结果与类型名前缀加 Debug 变体名。历史缓存按字符串读回。配套 scheduler 的独立工作树同时识别历史 `unknown_extern` 和当前 `SpeculativeRejectReason::UnknownExtern`，两种快照都做了定向测试。[枚举](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/executor/speculation.rs) · [错误详情](../../../../../.worktree/isla-stage1-resolver-20261123/isla-lib/src/error.rs) · [调度消费者](../../../../../.worktree/runner-stage1-resolver-20261123/scheduler/native/worker.py)

| 输出位置 | 当前示例 |
| --- | --- |
| 区域 `reason`、`failure_reasons`、`reason_counts`、终止摘要 `failure-reasons` | `SpeculativeRejectReason::UnknownFiniteDomain` |
| 错误详情 `cause.reason` | `SmtError::FiniteDomain`、`SmtError::Z3Timeout` |
| SMT 查询用途及来源 | 保留 `model_or_general`、`model_or_general_query`、`model_query_deadline`、`mandatory_query`、`boolean_proof`、`branch_feasibility`、`range_proof`、`range_obligation`、`terminal_value`、`model_value`、`path_execution`、`symbolic_value_enumeration`、`monomorphize`、`unclassified` 及原语操作名 |
| 无 SMT 指标、阶段和差异描述 | 保留 `structurally_proved_checks`、`assumed_safe_checks`、`unverified_assertions`、`merge_states`、`local_join_rejected`、`missing_arm`、`init_mismatch`、`unsupported_value` |
| 路径、编码、枚举和见证用途 | 保留 `path-error`、`arm-error-leaf`、`output_budget`、`stop_file`、`path_cap`、`component_domain_exceeds_verification_cap`、`no_model`、`no_valid_witness` 和编码错误说明 |
| 透传详情 | Z3 的 `reason_unknown`（如 `canceled`、`memout`）及 worker 原始错误文本 |

## 实施前盘点

参数序号从 0 起。下表的“唯一值”指 `proven_symbolic_i128`，先取当前重试臂同符号同位置的 OperandBound 或有限域，随后视执行模式查模型。普通有限域推导会读取活动守卫；`refine_guarded_values` 的目标投影看全部守卫，补算比较操作数只看栈顶。

| 原语或入口 | 具体化参数 | 基线取值与守卫 | 上界复用 |
| --- | --- | --- | --- |
| zeros、ones、undefined_bitvector、undefined_vector、vector_init、internal_vector_init | 0，长度 | 唯一值，否则 SymbolicLength 拆分；zeros / ones 还检查非负和表示范围 | 唯一值入口按重试位置复用 |
| zero_extend、sign_extend、replicate_bits、sail_truncate、sail_truncateLSB | 1，目标位宽或重复数 | 唯一值或拆分；extension 的最小值来自源位宽 | extension 可投影上界 |
| slice_internal、get_slice_int、subrange_internal、vector_subrange、vector_update_subrange | slice 的 2、get_slice 的 0、两个端点 1 和 2；更新由底层操作处理 | 允许符号位偏移；相关端点先证明联合边界，再按差加一求宽。端点和差直接调用 finite_domain | 端点范围已证明时可截取上界 |
| vector_access、vector_update、read_register_from_vector、write_register_from_vector | 向量操作的 1、寄存器组的 0 | 先按索引边界区分路径，部分位向量索引可保留符号；需要具体值时枚举 | 共用重试入口，具体向量长度提供范围 |
| pow_int、string_take、string_drop | 1，指数或字符数 | 求唯一值，否则按该参数分叉 | 唯一值和重试共用 |
| shiftr、arith_shiftr、shiftl、shift_bits_right、shift_bits_left、isla_fixed_rounding_incr | 移位量 | 支持符号 BV 移位，定点舍入另尝试唯一值以启用具体计算 | 只有尝试唯一值时查上界 |
| isla_pack_vreg、isla_read_vreg、isla_mask_from_low_bits、isla_vector_access_or_default | pack 的 0/1、read 的 0/1/2、后两项的 0 | expect_concrete_len 或唯一值，缺少具体值时经操作数重试 | 共用重试入口 |
| read_mem、read_mem_ifetch、read_mem_exclusive、platform_read_memt | 普通读的 3、带标签读的 2 | read_mem_byte_count 求唯一值，否则 SymbolicNatural 带闭区间重试；尚有越界候选时延后区域拒绝 | 同位置同符号重试上界 |
| read_mem_address、write_mem_address 及带标签入口 | 地址索引 2 或 1；需要划分区域时先确定访问长度 | 按完整访问区间拆地址；写操作还会从数据位宽推导字节数。普通 write_mem / exclusive / memt 从数据发出写入 | 只有符号字节数走唯一值/枚举 |
| integer_conversion_in_range | 0，可表示性 | i128 窄化先识别符号扩展，再遍历精确域，随后结构范围判定；不能证明时交给范围检查 | 直接查询有限域 |
| primop_util::length_bits | 位向量本身 | Bits 读取静态位宽、Symbolic 读取 SMT sort、MixedBits 累加各段宽度，返回 u32 | 无标量候选 |
| string_of_bits、decimal_string_of_bits、string_of_int、dec_str、hex_str、eq_anything | 字符串输入 0，或相等比较两侧的构造子标签 | 与长度消费者共用 fork_symbolic_value | 在同一推演臂可用 |
| smt/finite_domain | 目标符号 | 断言上界、单锚点投影、联合赋值依次求值，Known 有可达性依据、Bounded 覆盖所有可行值；无结构域返回 Unknown | prefix 缓存按符号、见证状态和延后模式区分，切换守卫清投影 |

## 合并 isarch 后

六个冲突均已解决并暂存。阶段 1 的标量解析器、有限域推导、重试、出口范围证明和默认关闭的开关均已保留。完整 release 验证中，`isla-lib` 仅有一项已知失败，`isla` 全部通过，`isarch` 构建成功。分支 `perf/stage1-resolver-20261123` 仍在合并中，`HEAD` 为 `a47d7a5e`，`MERGE_HEAD` 为 `2ca0bb04`，待用户提交。

| 在阶段 1 工作树执行的命令 | 实测结果 |
| --- | --- |
| `cargo test --locked -j 16 --release -p isla-lib --lib` | 1341 通过，1 失败，24 忽略。[完整日志](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/verified-isla-lib.log) |
| `cargo test --locked -j 16 --release -p isla --lib` | 300 通过，0 失败，0 忽略。[完整日志](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/final-isla.log) |
| `cargo build --locked -j 16 --release --bin isarch` | 成功，已核对 release 可执行文件。[构建日志](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/final-isarch.log) |

三条命令共用父仓的 `.worktree/unknown-taxonomy-artifacts/target-stage1`。唯一失败是 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，仍在执行窄化前的同一条断言上失败。测试要求 `previous_level` 的有限域为 `Known`，此前基线和候选均得到 `Bounded([-1, 0, 1, 2])`，因为另一个输入的约束尚未认证。[合并前的基线和候选结果](result-read-mem-bytes.md#L83)

**冲突取舍。** `isla-lib/src/error.rs`、`isla-lib/src/executor/speculation.rs`、`isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs` 和 `src/isarch/exec.rs` 与 `isarch@2ca0bb04` 逐字节相同。枚举名由 `qualified_reason_enum!` 和 `reason_name()` 统一生成，统计键、诊断和终止摘要沿用完整名称。例如 `error.diagnostic()["reason"]` 给出 `SmtError::FiniteDomain`，显示文本以 `SmtError::FiniteDomain:` 开头。枚举遍历测试和三种历史缓存键原样读回的测试均通过。`SmtErrorKind` 和 `smt_error_variants!` 已移除。非枚举用途标签见上文“JSON 原因名”表。

`symbolic_length.rs` 相对阶段 1 提交仅改动一行，缺失有限域时按 `isarch` 的 Display 记录 `SpeculativeRejectReason::UnknownFiniteDomain`。`specs/isarch-cli.md` 采用 `isarch` 的命名示例，并保留阶段 1 开关和出口证明说明。已运行 `cargo fmt --all`，格式复查及工作区、暂存区的 `git diff --check` 均通过，`git ls-files -u` 为空，六个文件均无冲突标记。

**首轮全测发现并处理的三处问题。**

- 重复读寄存器测试的两组观察值相同，但四个 worker 交付终态的次序不同。测试现按每条路径的可达输入输出对齐终态，再逐项比较完整合并记录、带守卫的事件及返回值。路径内的读取顺序、重复读取和两次导入仍有断言。[首轮断言](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/region_arm_nested_preserves_repeated_register_reads.log)
- 诊断测试原先写死外层汇合产生两条路径。合入的最少组数搜索可以借外层尚未初始化的 I64 槽合成一条，诊断关闭和开启均为一条。测试现在同时覆盖该初态与具体 0 初态，分别精确断言 `(1, 1)` 和 `(2, 2)`。两种初态都验证内层局部拒绝、祖先传播计数、返回值与输入覆盖。[首轮断言及诊断](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/merge_diagnostics_execution_is_observational.log)
- 七项编码回环测试首轮均因工作树根目录缺少 `rv64d.ir` 而失败。已在工作树根目录建立 Git 忽略的相对符号链接，指向阶段 1 使用的冻结 IR，供同一命令复跑。补齐输入后七项全部通过。[首轮日志](../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/merge-isarch-a47d7a5e/isla.log) · [冻结 IR](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir)
