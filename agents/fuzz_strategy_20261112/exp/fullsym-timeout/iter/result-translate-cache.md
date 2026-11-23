# 事务断言翻译缓存

## 结论

候选 1 已在 `.worktree/isla-translate-cache-20261122` 实现：同一 `Solver` 的未改写事务断言前缀首次查询时翻译，后续查询克隆已持有的 Z3 AST，只翻译新增断言。默认统计关闭时不遍历节点、不新增环境变量，也不改变查询、模型、trace 或事务事件。

本次不实现候选 3。候选 1 是否足以消除真实 LOAD 的主要翻译／化简成本，须由同口径短探针决定；在该数据出来前不宣称整体加速。

## 设计与源码核对

`transaction_assertions` 是 `check_sat_with_strategy`、`check_sat`、`check_sat_deadline` 等真实查询入口调用的公共收集点。改动前，每次调用都遍历全部 `transaction_events`，对每个缓冲的 `Def::Assert` 调用一次 `translate_exp`；因此同一事件前缀会每次查询重译一次。`check_sat` 在已有有效 Sat 模型时可提前返回，此时不会进入该收集点；其他实际查询各进入一次。

该入口原本**不调用** `Ast::simplify`：它只翻译并作为 assumptions 传给 Z3。`Ast::simplify` 出现在目标查询翻译和发布断言的 `z3_assert` 等其他路径，所以本候选只直接减少 `translate_exp`；剖析中的 simplify 热点仍需用探针复核归因。

翻译结果依赖当前 `Solver` 的 Z3 Context 与符号绑定。缓存因此存放在 `Solver` 内部，持有 `Ast` 引用，不跨 Solver 或 Context。缓存条目记录对应事件下标，允许事件尾部追加后复用已有前缀。以下操作会清空缓存：

- 事务回滚或最外层提交；
- `guard_transaction_events` 改写缓冲断言；
- 常量或函数声明改绑；
- Solver 释放。

普通新增声明不会倒向改变较早表达式的已冻结绑定，故不使已有前缀失效；同一 `Sym` 的改绑则明确失效。缓存 AST 的生命周期由 `Ast::clone`/Drop 的 Z3 引用计数管理。

## 可观测性与 TDD

既有 `probe_round_cost` 开关开启时，逐轮成本 JSON 新增：

- `transaction_translate`：本轮实际翻译的缓冲断言数（`units`）、节点总数（`nodes`）和 8 档 `node_histogram`；
- `transaction_cache_hit`：本轮复用的缓冲断言数及同口径节点分布。

节点档位为 1、2–4、5–16、17–64、65–256、257–1024、1025–4096、4097+。关闭既有开关时不会计算节点数。

TDD 首轮失败已记录：事务内两次查询得到 `(实际翻译, 复用) = (2, 0)`，而回归要求 `(1, 1)`。缓存实现后，该回归通过；另有 guard 改写、回滚、声明改绑三类失效边界测试。

另有逐轮成本 JSON 回归，固定 `transaction_translate`／`transaction_cache_hit` 的 `nodes` 与 8 档 `node_histogram` 输出，防止诊断字段和实际计数脱节。

## 实现范围

- `isla-lib/src/smt/transaction.rs`：缓存、失效和回归。
- `isla-lib/src/smt.rs`：缓存归属及声明改绑失效。
- `isla-lib/src/executor/stats/region_cost.rs`：复用既有逐轮成本开关输出只读计数。

未修改 `executor/region_merge.rs`、`region_engine.rs`；未加入区域深度或缓冲大小上限；未执行 git 写操作。

## 验证与探针

- `cargo fmt`：通过。
- `cargo test -p isla-lib transaction -- --test-threads=1`：42 通过。
- `cargo test -p isla-lib merge_diagnostics -- --test-threads=1`：8 通过。
- `cargo test -p isla-lib smt -- --test-threads=1`：194 通过、2 忽略、1 失败。失败项为既有 `region_util_defer_range_obligation_preserves_error_domain`，其独立子进程在调用 `transaction_assertions` 前即断言失败；本次缓存计数及调用路径均未进入。该失败不能作为缓存回归，也没有被掩盖；本轮未修改其代码。
- `cargo test -p isla-lib region -- --test-threads=1` 已启动并执行至 318 项区域集合；终端输出在完成前被运行环境截断，故不记 PASS，未重复运行。
- `cargo build --release --bin isarch`：通过，`target/release/isarch --version` 可运行。

180 秒真实 LOAD 探针已在 `public-Super-Server` 执行：`-T 64`、程序限时 180 秒、scheduler 外限 240 秒、RSS 上限 64 GiB。scheduler 确认实际执行且退出 0；被程序限时正常停止（wall 182.672 秒、峰值 RSS 17,746,136 KiB）。末次快照为根 success=48、solver_unknown=7、全层 success=42,934、in_flight=141。

本轮 38 个带诊断局部轮次累计 `translate=3.403` 秒、`simplify=4.363` 秒、解释器 `1.893` 秒，但新增的 `transaction_translate` 与 `transaction_cache_hit` 均为 0。也就是说，这些局部轮次没有实际查询任何缓冲事务断言；本候选没有改变该窗口的热点，也不能从这次结果证明性能收益或语义等价。

任务二进制在 `nodes` 输出字段定型前构建，原始 JSON 因而只有 `units` 和节点直方图，没有单独的 `nodes` 键；两项的 `units` 和各直方图桶均为 0，足以支持上述零命中结论。交付源码现已固定输出 `nodes`，并有 JSON 结构回归覆盖；该字段调整不触及缓存或求解语义，故不为零命中样本重跑 180 秒。

简报原定“看不到差别再放宽到 600 秒”，但本次零命中已经足够说明 180 秒窗口不能检验此缓存；按项目的探索实验规则，未证明有效的候选不进入更长窗口。故不运行 600 秒，也不实现候选 3：当前尚无“同一事务内重复合并后 `Exp`”的真实命中证据，直接引入结构化缓存会扩大语义和失效边界。原始日志与结果位于 `.worktree/isla-translate-cache-20261122/artifacts-translate-cache-180s-t64-20261122/`。

## 调用点归因（2026-11-22）

候选 1 保留在分支、不合入。第一次 180 秒 LOAD 的调用数与节点分布确认旧的 `translate_exp`／`Ast::simplify` 热点不属于事务断言、候选认证或范围证明；本轮不据此实现新的缓存。该次的调用点时间有嵌套重叠，不能作为时间占比结论；已修正计时，需用相同配置重跑后才可给出按时间排名。

在既有 `probe_round_cost` 打开时，新增 `translation_sites`。每个标签是静态字符串；`translate` 记录所有递归 `translate_exp` 调用的 Rust `Exp` 树节点数，而只由最外层调用累计时间，避免递归时间重复相加；`simplify` 记录每次 `Ast::simplify` 的 Z3 AST DAG 节点数。探针关闭时不遍历任何节点、不建标签表。标签覆盖分支可行性、候选／出口认证、范围证明、模型查询、`z3_assert`、目标查询、事务断言和其它执行期翻译。

任务 `translate-sites-load-180s-t64-20261122` 在 `public-Super-Server` 运行，`-T 64`、程序限时 180 秒、scheduler 外限 240 秒、RSS 上限 64 GiB。调度器确认实际执行并返回 0；程序正常到限（wall 181.246 秒、峰值 RSS 5,643,380 KiB、根 success=48、solver_unknown=7、全层 success=21,096、in_flight=77）。本次节点统计本身会改变诊断负担，故不与未开启该统计的终态数量或墙钟作性能对比。

下表是首次运行的**调用数和节点定位记录**。当时 `TranslateCall` 的外层计时包含其中嵌套的 `Ast::simplify`，故 `translate + simplify` 双计，表中时间与“99.84%”均不再用作性能证据；实际只有两个标签出现、其余六项为零的事实，以及调用数与节点数不受此问题影响。

| 原时间排序 | 调用点 | translate：原时间／调用／节点 | simplify：原时间／调用／节点 | 原合计（仅历史记录） |
| ---: | --- | --- | --- | ---: |
| 1 | `other` | 7,169.407 ms／1,243,655／7,481,268 | 4,271.991 ms／384,498／7,667,262 | 11,441.398 ms（99.84%） |
| 2 | `branch_feasibility` | 9.745 ms／1,320／1,760 | 8.060 ms／440／21,820 | 17.804 ms（0.16%） |
| 3 | `candidate_exit` | 0／0／0 | 0／0／0 | 0 |
| 4 | `range_proof` | 0／0／0 | 0／0／0 | 0 |
| 5 | `model_query` | 0／0／0 | 0／0／0 | 0 |
| 6 | `z3_assert` | 0／0／0 | 0／0／0 | 0 |
| 7 | `target_query` | 0／0／0 | 0／0／0 | 0 |
| 8 | `transaction_assertion` | 0／0／0 | 0／0／0 | 0 |

`other` 的最大十轮全部或几乎全部来自 `split_misaligned@pc=11`。IR 的 `zsplit_misaligned` 将该点标为 SourceLoc `74:84:5-84:74`；对应 [`sail-riscv/model/sys/vmem_utils.sail`](../../../../../sail-riscv/model/sys/vmem_utils.sail) 的 `split_misaligned` 第 84 行：先判断虚拟地址是否对齐或是否允许非对齐访问，再决定是否拆成多个访问。末次 merge 站点也记录该根有 10 次成功、98.94 秒 exclusive wall／76.00 秒 SMT，说明它是本窗口中长期存活的地址翻译根，而不是一次性初始化。

它大在重复次数，不在单个巨树：`other` 的翻译调用中，1 节点为 601,794（48.4%）、2–4 节点为 360,995（29.0%）、5–16 节点为 249,356（20.1%）；仅 31,510（2.5%）达到 17 节点。化简的 319,818／384,498（83.2%）为 5–16 个 Z3 DAG 节点，65 节点及以上只有 26,137（6.8%）。因此不能把本次现象归结为某个特别大的 ITE，也不能从节点数直接推断内存收益。

最小后续候选只写意见、不实施：在同一 `Solver`／同一声明版本内，先测量 `split_misaligned` 路径上顶层纯 `Exp` 的结构相等命中率；只有出现真实重复时，才缓存该顶层翻译后的 AST，并在声明改绑、guard 改写和事务回滚时失效，绝不跨 Z3 Context 复用裸 AST。预期收益的依据仅是 1,243,655 次小翻译与 384,498 次小化简的总量；当前没有“同一 `Exp` 已重复”的证据，不能承诺收益。`ConstBinding` 已经把单个定义值的首次化简缓存到绑定中，因而不应重复实现该层缓存；也不应给所有叶子表达式加通用缓存。

计时已改为互斥：`SimplifyCall` 开始时结算并暂停活动的最外层翻译计时，结束后恢复；所以新版每个调用点的 translate 与 simplify 时间可相加。代码回归覆盖嵌套翻译和化简的节点／调用计数；已执行 `cargo fmt`、`cargo test -p isla-lib transaction -- --test-threads=1`（43 通过）及 release `isarch` 构建。

新版任务 `translate-sites-v2-load-180s-t64-20261122` 已准备好相同的 `-T 64`、180 秒程序限时、240 秒外限和 64 GiB RSS 限额，但尚未提交：`public-Super-Server` 正在运行他人的 `full2h-LOAD-t64-20261122` 与 `full2h-STORE-t64-20261122`（两者均为 T64、7,700 秒外限）。简报明确禁止并行抢核，因此本回合不提交该任务。待节点空闲后，必须先运行此新版探针，再用互斥时间生成前 8 表；在此之前，不把初版时间当作答案。

原始探针证据位于 `.worktree/isla-translate-cache-20261122/artifacts-translate-sites-180s-t64-20261122/`；待运行新版证据目录为 `.worktree/isla-translate-cache-20261122/artifacts-translate-sites-v2-180s-t64-20261122/`。

## 调用点归因 v2：提交未执行（历史）与运行结果（2026-11-23）

### 结论

下面的“未执行”结论只适用于 daemon 重启前。v2 探针现已在 `public-Super-Server` 正常运行至 180 秒程序限时；互斥口径的排名第一为 `other`，累计 13,028.942 ms，占全部调用点时间的 99.8445%。

`other` 是未被七个具名入口包围的默认归类，不是可直接缓存的单一调用点。其中 `split_misaligned@pc=11` 贡献 12,332.375 ms，占 `other` 的 94.6537%。本探针没有记录顶层 `Exp` 的结构相等命中，故不能确认可去重，也不承诺性能收益。

### 提交未执行的历史状态

原因是共享 daemon 已异常退出。`ready.json` 记录的 PID `3210471` 不存在；`progress.json` 最后更新于 2026-11-22 20:46:48；controller 的最后异常是 `sqlite3.OperationalError: database is locked`。提交后，任务不在 `queue-status.json` 中，且目录尚未生成 `B-retry/`。本轮不重启 daemon，不在 scheduler 外自行启动命令，也不把旧版有嵌套双计的时间当作 v2 结果。

### 已提交的运行定义

- 队列项 `translate-sites-v2-load-180s-t64-20261122` 已由 `python3 scheduler/scripts/append_queue.py --batch` 追加。
- 任务固定 `public-Super-Server`，`-T 64`，程序限时 180 秒，scheduler 外限 240 秒，RSS 限额 64 GiB；任务可执行文件入口为绝对路径 `/usr/bin/env`。
- 二进制和脚本位于 `.worktree/isla-translate-cache-20261122/artifacts-translate-sites-v2-180s-t64-20261122/`，源码基线为 `isarch@fbc2250a`。

该状态已被以下实际运行结果取代；初版的嵌套双计时间仍只保留为历史定位记录。

### 现行运行结果

队列项 `translate-sites-v2-load-180s-t64-20261122` 在 `public-Super-Server` 实际执行并正常收尾：scheduler `return_code=0`，执行墙钟 181.939 秒；程序在 180 秒限时停止，探针脚本记录墙钟 181.358 秒、峰值 RSS 5,676,504 KiB。末次快照为根 success=48、root `solver_unknown`=7、全层 success=21,096，未完成完整 DAG。诊断统计会改变运行负担，故不把这次墙钟或终态数与未开启统计的运行作性能对比。

下表把 38 个逐轮 `translation_sites` 记录求和。`SimplifyCall` 会暂停最外层翻译计时，故 `translate + simplify` 在同一标签内互斥，可相加；百分比以八个静态标签合计 13,049.228 ms 为分母。六个零项并列第三，表中按标签固定顺序列出。

| 排名 | 调用点 | translate | simplify | 互斥合计 | 占比 | 调用数（translate／simplify） |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `other` | 7,541.428 ms | 5,487.514 ms | 13,028.942 ms | 99.8445% | 1,243,655／384,498 |
| 2 | `branch_feasibility` | 9.203 ms | 11.082 ms | 20.286 ms | 0.1555% | 1,320／440 |
| 3= | `candidate_exit` | 0 | 0 | 0 | 0 | 0／0 |
| 3= | `range_proof` | 0 | 0 | 0 | 0 | 0／0 |
| 3= | `model_query` | 0 | 0 | 0 | 0 | 0／0 |
| 3= | `z3_assert` | 0 | 0 | 0 | 0 | 0／0 |
| 3= | `target_query` | 0 | 0 | 0 | 0 | 0／0 |
| 3= | `transaction_assertion` | 0 | 0 | 0 | 0 | 0／0 |

`other` 的时间按完成轮次的根归属为：`split_misaligned@pc=11` 12,332.375 ms、`translateAddrWithPBMT@pc=13` 498.542 ms、`translationMode@pc=2` 198.025 ms。首项仍是 `vmem_utils.sail:84` 的地址对齐／允许非对齐访问分流，且以大量小表达式调用为主；这只说明后续应测量同一 Solver／声明版本内顶层纯 `Exp` 的结构相等率。没有该命中率前，不新增通用缓存，也不宣称 `other` 可以去重或会加速。
