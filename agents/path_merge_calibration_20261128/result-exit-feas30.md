# 按循环片检查整组出口可行性

**按片检查与原整组查询等价。冻结 LOAD 已在两小时内交付整组出口，SD 的两小时交付仍缺结论。** LOAD 只查 `n=1`，145.21 秒得到可满足模型，启动后 3990.33 秒（66 分 30 秒）观察到交付。SD 补跑在 2368.22 秒收齐四片，随后调度取消。两条指令均未取得完整 DAG。 [LOAD 事件](../../output/exit-feas30-20261130/load-final/evidence/probe.log) · [SD 补跑事件](../../output/exit-feas30-20261130/sd-wall/evidence/probe.log)

## 冻结验收

| 测量项 | LOAD（本机） | SD（本机最终补跑） |
| --- | --- | --- |
| 四片正常到达整组出口，从启动计 | 2043.63 秒，`vmem_read_addr@277` | 2368.22 秒，`vmem_write_addr@298` |
| 出口义务认证 | 1449 条，504.21 秒，`Unsat` | 未记录认证起止 |
| 逐片查询 | `n=1`，3974 条原前提，化简后 ≥100000 个节点；准备 0.44 秒，含准备共 145.21 秒，`Sat`。其余三片无需查询 | 未记录逐片查询，规模与耗时缺测 |
| `ls_region_delivery` | 3990.33 秒 | 未观察到 |
| 从交付到程序结束 | 1816.33 秒，含停止收尾 | 无交付计时起点 |
| DAG / 错误 / 未完成路径 | 无清单 / 缺汇总 / 缺汇总 | 无清单 / 缺汇总 / 缺汇总 |

节点数达到诊断遍历上限，只能报告下界。LOAD 首片返回 `Sat` 到交付还有 1114.46 秒，区间包含完整模型验真及区域交付，日志未进一步细分。上次 LOAD 的整组原生查询在 1804.12 秒中断，本轮拿到了通过完整前提核验的模型。两轮的版本和共享节点负载均可能影响耗时。 [LOAD 事件](../../output/exit-feas30-20261130/load-final/evidence/probe.log) · [上次对照](result-exit-fix23.md)

LOAD 在 5792.39 秒时连续 1800 秒没有新的阶段进展，包装器发出 SIGTERM。收尾宽限用尽后以 SIGKILL 停止，终态记录为 5806.66 秒、退出码 −9。尾部日志记录了 `extensions/I/base_insts.sail:292` 的分支可行性检查耗时 1785.42 秒，原生结果为 `unknown`。归档只有空的输出目录，DAG 完整性、最终错误数与未完成路径数均缺测。冻结 IR 的该行判断访存结果是否为 `Ok(data)`。 [LOAD 终态](../../output/exit-feas30-20261130/load-final/evidence/run.json) · [末次分支查询](../../output/exit-feas30-20261130/load-final/evidence/tail.txt) · [输出归档](../../output/exit-feas30-20261130/load-final/evidence/result.tar.gz)

SD 首轮在 4090 执行。`n=8` 于 422.95 秒开始，包装器在 2227.19 秒发出停止信号，isarch 在 2233.57 秒结束。该包装器漏计片内实际步数，触发了 1800 秒无进展条件。此次尚未到达整组出口，DAG 清单为 `partial`，错误 0、未完成路径 1，SMT 超时 0。后续本机补跑将片内步数和执行位置的变化计为进展。首次本机补跑由调度取消（576.15 秒，SIGTERM）。再次投递时工作目录缺少脚本链接，修正后在独立目录启动。 [4090 事件](../../output/exit-feas30-20261130/sd-final/evidence/probe.log) · [4090 终态](../../output/exit-feas30-20261130/sd-final/evidence/run.json) · [4090 清单与摘要归档](../../output/exit-feas30-20261130/sd-final/evidence/result.tar.gz) · [补跑调度记录](../../output/exit-feas30-20261130/delivery-scheduler/queue-status.json) · [修正后的运行参数](../../output/exit-feas30-20261130/sd-wall/evidence/run.json)

最终的本机 SD 补跑用同一冻结二进制，记录了片内实际执行进展和四片到达。随后调度器记录所有节点不可用并取消任务，监督进程在 2442.43 秒结束，返回 143。结束时尚无义务认证、逐片查询或交付事件，也没有可供续跑的快照。余下总预算比本轮仅走到整组出口所用的 39 分 28 秒还短，因此保留这次实测。要判定 SD 两小时交付，可在独立、能跨会话保持运行的调度窗口中复用同一任务和冻结输入。 [片内进展与到达](../../output/exit-feas30-20261130/sd-wall/evidence/probe.log) · [调度事件](../../output/exit-feas30-20261130/scheduler-918/infrastructure-events.jsonl) · [取消记录](../../output/exit-feas30-20261130/scheduler-918/queue-status.json) · [监督进程终态](../../output/exit-feas30-20261130/sd-wall/output/process/LOOP_EXIT_SD_WALL-1577741.json) · [补跑命令](../../output/exit-feas30-20261130/sd-wall/task.json)

## 等价性与实现

令 `F` 为原候选出口查询的全部前提。已发布断言包括已推入原生求解器的活动守卫。其余前提由 `transaction_assertions` 收集，包括臂入口假设、事务缓冲内的全部断言和惰性作用域的活动守卫。正常出口标记通过 `assert_region_exit` 定义并断言，随事务守卫一起进入 `F`。出口义务在先前的独立查询中认证，认证用的反例析取不加入可行性公式。 [原查询](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/query.rs#L905) · [事务前提](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/transaction.rs#L1097) · [出口标记](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/deferred_assertions.rs#L495)

冻结配置在同一个 64 位段数上分别取 `n=1、2、4、8`。这四个选择互斥，覆盖入口已认证的有限值域。执行器逐次划出当前值并继续处理余集，建立臂时把父守卫与本臂守卫相与。死亡臂向父事务提交该守卫的否定，存活臂的断言以守卫蕴含的形式留下。共同出口收齐正常到达帧后、合并帧前，按拆片序号收集它们。设第 `i` 片的选择为 `Cᵢ`，该片所有到达帧守卫的析取为 `Rᵢ`。每个到达帧属于唯一一片，故这些 `Rᵢ` 的并集覆盖整组正常到达；有可行正常出口当且仅当某个 `F ∧ Cᵢ ∧ Rᵢ` 可满足。 [有限域与排序](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/executor/region_merge/loop_control.rs#L93) · [臂守卫](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/executor/region_engine.rs#L27) · [死亡臂约束](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/transaction.rs#L986)

- `executor/region_merge/loop_control.rs:257、435、483` 沿用已有有限候选、选择映射和活动片记录。入口冻结选择的原生绑定；选定候选时保存其原序号。在共同出口，同一序号的守卫取析取。
- `executor/region_merge.rs:1961、2972` 在汇合前收集正常到达，在认证后按有到达记录的不同序号计数。至少两片才进入逐片检查，单片沿原入口。切点、错误快照和事务提交继续沿用既有流程。
- `smt/loop_exit.rs:24` 按入口候选顺序尝试有到达记录的片。在该片选择下把段数等式、选边映射和其余互斥选择代入，再化简完整公式。段宽沿用片内恢复时得到的具体值。独立查询保留原片选择，复用现有求解入口；第一个可满足的片即可结束，全体无解才返回整组无解。
- `smt/witness_shadow.rs:598` 用同一求解模型在原整组前提与本片到达守卫上求值，结果为真才交付该模型。全式验真失败触发不变量错误；程序停止按原停止语义处理。 [片记录](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/executor/region_merge/loop_control.rs#L483) · [查询](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/loop_exit.rs#L24) · [验真](../../.worktree/isla-exit-feas30-20261130/isla-lib/src/smt/witness_shadow.rs#L598)

## 版本和证据

指定起点为 `89b0135e`。冻结实测使用基于 `07910acd` 的 `c1700d69`，包含按拆片原序号归并守卫及其单测。私有分支 `perf/exit-feas30-20261130` 先变基至 `465e5a93`（功能提交 `57473482`），经 `918de317`（功能提交 `82efa83f`）后，已变基至 `3c8a80b2`。交付提交为 `0c221597 perf(smt): 按循环片的正常到达守卫检查整组出口可行性`。本次按简报保留独立工作树；主线更新期间长跑沿用已冻结的二进制，交付版本的回归另行验证。

原入口的行为红测预期按顺序查两片，实测只查一次。修订后的单测分别验证求解结果与原查询一致、模型满足完整前提；另一个单测把两帧都送到序号 0，检查两条到达守卫均保留，序号 1 在接到自己的到达帧后才进入检查。 [行为红测](../../output/exit-feas30-20261130/red-behavior.log) · [求解绿测](../../output/exit-feas30-20261130/green-final.log) · [同片多帧绿测](../../output/exit-feas30-20261130/group-test.log)

正式运行使用冻结 IR、TOML、Z3 5.4.0，SD 编码 `0x0020b023`、LOAD 编码 `0x0000b103`。4090 和本机均通过 scheduler 预检，SD 派 4090，LOAD 同时派本机。两项均为 `-T 32`、程序限时 7200 秒、调度外限 7260 秒。早一轮在按片序号归并前启动的二进制已取消，正式验收使用独立的 `sd-final`、`load-final` 任务。 [预检](../../output/exit-feas30-20261130/scheduler/preflight.json) · [验收任务](../../output/exit-feas30-20261130/formal-final-batch.json) · [冻结输入与执行参数](../../output/exit-feas30-20261130/run.py)


## 交付版本回归

| 验收项 | 交付提交 `0c221597` 的结果 |
| --- | --- |
| 从上层运行 `make -C isla test-path-merge` | 父提交 `3c8a80b2` 和候选各跑 111 个场景、1332 格，全部 PASS，均未重试。按场景、位宽、配置、模式比较完整记录，1332 格一致，正反向原生查询计数差异均为 0。新增上游场景 `comparison-guarded-merge` 的 12 格均在其中。[基线](../../output/exit-feas30-20261130/matrix-3c8a-base/results.json) · [候选](../../output/exit-feas30-20261130/matrix-3c8a-candidate/results.json) · [逐格比较](../../output/exit-feas30-20261130/comparison-3c8a.json) |
| `cargo test --offline --locked -j12 -p isla-lib -- --test-threads=4 --skip i128_to_i64` | 库单测 1591 通过、27 忽略、3 筛除。两项新增单测、全部集成和文档测试通过。[库测试日志](../../output/exit-feas30-20261130/lib-3c8a.log) |
| 格式与提交边界 | `cargo fmt --all`、`cargo fmt --all --check` 和 `git diff --check isarch..HEAD` 通过。私有分支相对 `isarch` 为 0 落后、1 领先，工作树干净，本次提交只含 9 个 Rust 文件。 |

基线和候选分别在独立工作树从上层运行回归，各分为四个互不重叠的场景组。比对仅统一诊断中指向相同源码的工作树路径前缀。本次新增的回归是 Rust 单测。上游的结构字段和多局部控制量仍沿用有限候选的原序号。 [调度任务](../../output/exit-feas30-20261130/batch-3c8a.json) · [任务终态](../../output/exit-feas30-20261130/scheduler-3c8a/queue-status.json)

较早的两次变基也做过对照。`57473482` 与 `465e5a93` 的 1308 格一致，`82efa83f` 与 `918de317` 的 1320 格一致。前一版本的库测试在缺省并发下出现既有测试 `region_arm_adaptive_gate_samples_then_claims_only_the_large_site` 计数 2、预期 3，改用 4 个测试线程后通过，后续复验沿用该并发数。 [1308 格比较](../../output/exit-feas30-20261130/delivery-comparison.json) · [1320 格比较](../../output/exit-feas30-20261130/comparison-918.json) · [此前失败](../../output/exit-feas30-20261130/lib-delivery.log) · [此前复验](../../output/exit-feas30-20261130/lib-delivery-retry.log)
