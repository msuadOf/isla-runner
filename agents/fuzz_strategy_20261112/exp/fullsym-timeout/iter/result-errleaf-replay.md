# LOAD 错误叶认证的增量回放（2026-11-23）

**七个原始 LOAD 长根全部成功汇合。** 每根认证 427 叶，提交耗时 94.78–133.19 秒，最后一根在启动后 738.34–738.84 秒结束。上轮同一基线在 1800 秒内完成零个原始长根的提交。2,989 叶均由原生查询返回 UNSAT。按每叶完整恢复需处理 66,302,313 个 SMT 事件，候选实际处理 1,118,429 个，减少 98.31%。按 task 和叶序号对齐两场数据，2,989 叶各自的 SMT 事件总数及相邻公共前缀长度全部吻合。[逐叶结果](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/replay.json) · [两场逐项对照](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/comparison.json) · [长窗逐根时刻](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/roots.md)

全程保留 **11 条已认证终态**，未发布完整 LOAD DAG。峰值 RSS **10.56／64 GiB**。七根结束后的全窗以原生 Z3 查询为主。最后 1650–1770 秒采到的 25 条活跃栈全部落在联合有限域推导，五个后继任务都停在 `within_clint@17`。[最终快照](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/outcome.json) · [后段栈与查询](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/after.json)

## 基线逐叶普查

同版诊断场在七个原始根各自第一次发布时遍历完整错误叶列表。先按时间顺序枚举检查点事件，再比较相邻叶中仍由两个检查点持有的不可变事件对象。第一叶的公共长度计零。全事件和仅 SMT 事件分别计算。一个根此前在较短位置发布的单叶不并入该根。下表给出单叶范围、相邻叶公共 SMT 事件数的中位数，以及完整回放和只回放差异的累计 SMT 事件数。每根每叶的原始四项计数均留在日志中。[逐叶原始计数](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/raw.log) · [按根统计](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/census.json)

| task | 冻结／进入发布 | 每叶全部事件 | 每叶 SMT 事件 | 相邻公共 SMT 中位数 | 完整回放 | 只回放差异 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 274 | 427／427 | 1,581–55,718 | 1,260–37,768 | 22,356 | 9,509,091 | 159,863 |
| 275 | 427／427 | 1,572–55,709 | 1,251–37,759 | 22,347 | 9,505,248 | 159,854 |
| 276 | 427／427 | 1,274–55,411 | 962–37,470 | 22,058 | 9,381,845 | 159,565 |
| 277 | 427／427 | 1,581–55,718 | 1,260–37,768 | 22,356 | 9,509,091 | 159,863 |
| 278 | 427／427 | 1,572–55,709 | 1,251–37,759 | 22,347 | 9,505,248 | 159,854 |
| 279 | 427／427 | 1,274–55,411 | 962–37,470 | 22,058 | 9,381,845 | 159,565 |
| 280 | 427／427 | 1,581–55,718 | 1,262–37,770 | 22,358 | 9,509,945 | 159,865 |

七根共 2,989 叶。按叶累加，旧方法需遍历 96,625,690 个事件，其中 66,302,313 个进入 SMT 解释。相邻叶已共同持有其中 65,183,884 个按顺序一致的 SMT 事件，占 98.31%。每根的相邻公共长度还会多次缩短。仅向前推进、公共长度一缩就从头恢复的方案，模拟每根须从头恢复 14 次。因此保留一个可撤销后缀的认证器，沿原发布顺序处理。单叶和未批量认证的既有路径仍可作为独立对照。[诊断场统计](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/census.json) · [上一轮 1800 秒基线](result-load-1800.md)

## 实现与等价验证

每次批量发布创建一个独占的认证求解器。每叶只回放首个分歧之后的 SMT 事件。比较期间持有两个完整的冻结检查点，只有事件对象及先后顺序均一致才复用。每个旧事件记录进入它时的声明撤销位置、断言条数和枚举编号。遇到分歧便恢复当时的符号绑定，截短旧断言，然后按源码顺序加入这个失败点的后缀。每条断言在遇到它时翻译并化简，因此即使后面的定义重绑同一编号，已经加入的断言含义也已固定。超时或慢查询转储读取当前叶的完整检查点。[回放](../../../../../.worktree/isla-errleaf-replay-20261123/isla-lib/src/smt/arm_error_replay.rs) · [声明撤销](../../../../../.worktree/isla-errleaf-replay-20261123/isla-lib/src/smt/transaction.rs)

每叶仍把全部冻结断言和本叶守卫交给原生选择器查询。批次达到配置上限便释放原生查询求解器。发布端仍按原顺序处理每项返回值，Unknown 进入配置的错误策略。探针按上轮实参使用 `--solver-on-unknown dead`，单测另外验证 panic 策略。[选择器查询](../../../../../.worktree/isla-errleaf-replay-20261123/isla-lib/src/smt/query.rs) · [检查入口](../../../../../.worktree/isla-errleaf-replay-20261123/isla-lib/src/smt/deferred_assertions.rs) · [测试与实际参数](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/candidate/argv.txt)

红测先固定四叶各自的 SAT、SAT、UNSAT、SAT，并逐项与独立恢复旧路径对照。129 个公共 SMT 事件加每叶两个私有事件，旧实现实测创建 4 个认证求解器、回放 524 个 SMT 事件，计数断言失败。候选实测 1 个求解器、137 个事件，原生查询每两叶释放一次。另一夹具覆盖真实逻辑臂快照、同一叶重复查询、退回祖先、常量与函数改绑、枚举、位向量属性和私有守卫，逐项比对旧求解器的断言 AST 和目标。向两种检查路径注入的 Unknown 均原样传出。[红测日志](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/red.log) · [最终错误叶回归](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/regression.log) · [计数夹具](../../../../../.worktree/isla-errleaf-replay-20261123/isla-lib/src/executor/tests/region_merge_tests.rs)

`cargo test --locked -p isla-lib --lib` 的 `arm_error` 筛选通过 9 项，10 个子进程入口由父测试调用。完整 `transaction_tests` 通过 41 项，`path_failure_policy_tests` 通过 2 项。首次单独筛选 `smt_savepoint` 时，12 个旧用例因进程尚未调用 `configure_tastic` 在初始化处失败。随后在完整事务模块和同一串行测试进程中全部通过。`cargo fmt --all -- --check`、`git diff --check` 和无探针日志的 release 构建通过。[单独筛选](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/savepoints.log) · [完整事务模块](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/transactions.log) · [错误策略](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/failure-policy.log) · [release 构建](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/clean-build.log)


## 同版 600 秒对照

基线 600 秒最后快照中，53,528 个区域已结束，七个原始长根正在提交，峰值 RSS 9.26 GiB。候选场同点有 53,529 个区域已结束，32 个成功根中包含一个原始长根，其余六个在途，峰值 RSS 9.53 GiB。候选查完 2,488 叶，全部返回 UNSAT；截止前另有一叶完成回放后仍在查询。两场均未发布完整 DAG。[基线](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/final.json) · [候选](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/candidate/final.json) · [候选逐叶结果](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/candidate/replay.json)

| task／attempt | 第五次 PMP 首折叠（秒） | 进入提交（秒） | 认证叶数 | 实际回放 SMT 数 | 根成功结束（秒） | 提交耗时（秒） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 274／24873 | 67.37–67.87 | 549.83–550.33 | 332／427 | 97,744 | — | — |
| 275／4798 | 47.39–47.89 | 533.90–534.40 | 332／427 | 97,735 | — | — |
| 276／24 | 38.38–38.88 | 480.87–481.37 | 427／427 | 159,565 | 577.82–578.32 | 96.59 |
| 277／12723 | 57.90–58.40 | 546.32–546.82 | 332／427 | 126,372 | — | — |
| 278／5286 | 49.89–50.39 | 538.90–539.41 | 338／427 | 126,554 | — | — |
| 279／29 | 40.88–41.38 | 517.88–518.38 | 400／427 | 157,936 | — | — |
| 280／11969 | 56.40–56.90 | 540.82–541.32 | 327／427 | 76,598 | — | — |

## 长窗七根提交

同一进程的 780 秒检查确认七个原始 attempt 都已报告成功结束，继续观察至 1800 秒上限。表中起止区间从包装器启动 LOAD 算起，以日志字节落入的相邻采样点夹定。提交耗时直接取同一 task 和调用实例的 `commit_end` 减 `commit_start`。[升档记录](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/gate-780.json) · [查询阶段](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/final.json)

| task／attempt | 第五次 PMP 首折叠（秒） | 进入提交（秒） | 认证叶数 | 实际回放 SMT 数 | 根成功结束（秒） | 提交耗时（秒） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 274／11272 | 63.82–64.32 | 604.32–604.82 | 427／427 | 159,863 | 704.45–704.95 | 99.79 |
| 275／4219 | 53.84–54.34 | 605.32–605.82 | 427／427 | 159,854 | 738.34–738.84 | 133.19 |
| 276／25 | 44.33–44.83 | 517.87–518.37 | 427／427 | 159,565 | 626.34–626.85 | 108.82 |
| 277／14511 | 70.33–70.83 | 605.82–606.32 | 427／427 | 159,863 | 709.45–709.95 | 103.51 |
| 278／4408 | 56.34–56.84 | 591.33–591.84 | 427／427 | 159,854 | 691.82–692.32 | 100.37 |
| 279／29 | 48.33–48.83 | 586.33–586.83 | 427／427 | 159,565 | 680.84–681.34 | 94.78 |
| 280／13027 | 64.32–64.82 | 598.34–598.84 | 427／427 | 159,865 | 714.96–715.46 | 116.19 |

七个根提交的实际回放累计 465.30 线程墙钟秒，原生检查累计 240.33 线程墙钟秒，均按根求和。单叶最慢回放 13.90 秒。历史基线在 1800 秒内各根只检查了开头 314–332 叶，未到后面较慢的查询，因此本轮 2,989 次检查的总用时包含基线未覆盖的工作。[回放用时和结果](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/replay.json) · [原生查询用时](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/final.json)

## 汇合之后的进度与热点

七个原始 attempt 各自包含五次 PMP 扫描。汇合之后，七个 task 都在新的 attempt 中出现下一次 PMP 首条折叠。第一条经认证的正常终态出现在 865.85–866.35 秒。后续扫描按同一 task 的新调用实例计数。[后继调用和终态原始行](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/after.json)

| task | 汇合后下一次 PMP 首折叠（秒） | 新 attempt |
| ---: | ---: | ---: |
| 274 | 854.34–854.84 | 56346 |
| 275 | 941.33–941.83 | 61288 |
| 276 | 758.88–759.38 | 53536 |
| 277 | 830.85–831.35 | 55086 |
| 278 | 797.48–797.98 | 53540 |
| 279 | 846.33–846.83 | 55997 |
| 280 | 932.32–932.82 | 61284 |

长窗最后完整快照中，已结束区域 71,987，在途 15。运行时累计提交 16 个任务，完成 11 个，保留 11 条终态。11 条均为已认证的正常终态。全场根尝试成功 40、分开继续 7、拒绝 2。两次拒绝均是后继 task 276、279 的 `set_X@16` 在 `@31` 记录的 `solver_unknown`。[最后快照](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/outcome.json) · [逐根结局](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/final.json)

最后一个原始根结束后，从第 750 秒开始共采 219 条活跃线程栈。136 条落在原生 Z3 可满足性检查，其中 108 条来自普通分支可行性，28 条来自终态认证。另有 58 条有限域推导、8 条其他检查点回放、7 条后继错误叶的增量回放。每个采样时刻每个活跃线程计一条。[分类与调用者](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/after.json) · [内联帧](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/decoded-stacks.jsonl) · [终态认证入口](../../../../../.worktree/isla-errleaf-replay-20261123/src/isarch/exec.rs#L2153)

已在七根结束后返回的原生查询中，`sys/vmem_utils.sail:183` 的错误结果分支累计 2,458.57 秒，`translateDataAddr` 的第 126 行累计 694.18 秒。累计用时跨线程，同一查询可以在第七根结束前开始。没有源位置的检查单独计数。第 183 行的最长一次为 398.90 秒。[查询源位置与用时](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/after.json) · [模型分支](../../../../../sail-riscv/model/sys/vmem_utils.sail#L183)

最后五个任务是 274、275、277、278、280。最后快照里，每个任务的在途尝试都有同一条父链 `vmem_read_addr@149 → checked_mem_read@6 → within_clint@17`。1650–1770 秒的五次采样，每次五个工作线程都在联合有限域推导。1770 秒五栈均展开到 `combined_values`。此次按简报止于定位后继阻塞。[分时段栈与完整父链](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/late-stacks.json) · [最后一次采样](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/stack-1770s.txt)

## 构建、探针与回收

Isla 基于 `isarch` 的 `8893fa6561a13471afb7a149a4f75d31bd18f5ed`，工作树分支为 `perf/errleaf-replay-20261123`。各场使用 `cargo build --release --locked --bin isarch`、同一冻结 RV64 IR、B-retry 配置、LOAD、`-T 64`、二进制路径缓存和原生 Z3 观察库。逐路径限时仍为 3600 秒。scheduler 固定在 `public-Super-Server`，每场 RSS 限额 64 GiB，每 30 秒对活跃线程用 GDB 采栈，再用完整 ELF 的 DWARF 展开内联调用。[基线实参](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/argv.txt) · [候选实参](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/argv.txt) · [资源策略](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/scheduler-resource-policy.json)

诊断场只加冻结和发布计数，候选测量版只加回放计时与逐叶结果。两场候选共用同一次构建。独立工作树保留产品改动和测试，测量用的临时打印已撤下。最初的诊断作业名含连字符，调度器拒绝了 command task 的 clause 名。改为下划线后，同一作业正常启动。两次 600 秒作业的外限均为 660 秒，均完成 19／19 次 GDB 采样，程序及进程组均已回收。[诊断补丁](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/census.patch) · [候选测量补丁](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/candidate-log.patch) · [诊断回收](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/diagnostic/audit.json) · [候选回收](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/candidate/audit.json)

长窗外限 1860 秒。包装器收尾原因 `program_limit`，进程在 1801.92 秒回收。GDB 采样 59／59 次成功，scheduler 记录与子进程、进程组退出均已核对。没有提交或合并。[调度终态](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/scheduler-result.json) · [退出原因](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/exit.json) · [进程核对](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/audit.json)
