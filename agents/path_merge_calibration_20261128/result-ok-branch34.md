# 整组出口交付后的分支见证

**正式验收中，冻结双字 LOAD 和 SD 都没有产出完整 DAG。** 两条都收齐四片、通过出口义务认证，并在第一片得到 `Sat`。原监督器随后连续 1,800 秒未记到进展，两条的交付事件都出现在停止信号之后。修正监督器后，LOAD 在交付前连续完成 8 次错误路径检查，原生耗时合计 644.91 秒，最终受任务总时限停止。双字成功侧在修复后的实际耗时尚未测得。

**出口模型原本已经入池。** 冻结双字 LOAD 的探针确认，同一份模型满足全部 3,974 条前提，能回答返回 `Err` 的一侧，但在 `Ok(data)` 条件上取假。池中四项均不能证明 `Ok`。已有析取试值无法处理其复合条件。私有提交 `30b5a32a` 利用已验真出口片的选择和旧模型中相容的取值为另一侧找见证，同一模型在当前完整前提和分支上验真后才接受。半字对照中的片内原生求解由 293.57 秒降至 2.38 秒。

## 冻结指令正式验收

两项使用 `30b5a32a` 的同一份 release 二进制、冻结 IR/TOML 和 Z3 5.4.0。LOAD 编码 `0x0000b103`，SD 编码 `0x0020b023`。两项均为 `-T 32`、程序限时 7,200 秒、外限 7,260 秒。下表使用从启动子进程算起的墙钟秒数；括号内为程序自身记录的耗时。4090 当时在跑旧版双字诊断，两项由持久队列派往本机。[运行参数](../../output/ok-branch34-20261130/run.py) · [LOAD 任务](../../output/ok-branch34-20261130/final-load/task.json) · [SD 任务](../../output/ok-branch34-20261130/final-sd/task.json)

| 实际阶段 | LOAD | SD |
| --- | ---: | ---: |
| 开始分片 | 8.58 | 7.20 |
| 分别开始 `n=1、2、4、8` | 35.04、40.03、96.86、279.49 | 32.44、37.84、86.98、264.65 |
| 四片到齐 | 1,532.59，`@277` | 1,525.18，`@298` |
| 义务认证开始 → 返回 `Unsat` | 1,712.23 → 2,116.23（407.04 秒，1,449 项） | 1,709.59 → 2,143.02（436.68 秒，1,480 项） |
| 首片开始 → 返回 `Sat` | 2,129.13 → 2,341.30（212.61 秒） | 2,152.52 → 2,256.88（104.72 秒） |
| 监督器发停止信号 | 4,142.27 | 4,058.26 |
| 收尾中出现 `ls_region_delivery` | 4,146.67 | 4,061.29 |
| 进程结束 | 4,158.58，SIGKILL | 4,074.29，SIGKILL |
| 交付后检查、DAG、完整性 | 无后续检查记录，无 DAG 清单，完整性缺测 | 无后续检查记录，无 DAG 清单，完整性缺测 |
| 错误数、未完成路径数 | 均缺少最终汇总 | 均缺少最终汇总 |

每次片内步数或执行位置发生变化，监督器都会更新进度。两次停机前，监督器最后计入的进展都是第一片返回 `Sat`。复核发现它漏计了交付前返回的普通原生查询。LOAD 的尾日志保留了一次耗时 307.46 秒的错误路径检查（`purpose=arm_error`，`sys/vmem_pte.sail:143` 的断言），该次单独查询开始时，出口片早已返回；它在收尾时返回。监督器的 1,800 秒反映的是所选事件的空窗，不能证明这整个区间都在等待同一个调用。[LOAD 原始尾日志](../../output/ok-branch34-20261130/final-load/evidence/tail.txt) · [对应 IR](../../output/exit-feas30-20261130/load-final/rv64d.ir#L55481) · [计入交付前已完成查询的监督器](../../output/ok-branch34-20261130/run-completed-checks.py)

两份输出归档都只含空的 `output/`。因此无法从正式运行进一步区分模型验真和出口发布各自用时，也不能给错误或未完成路径数填零。[LOAD 事件](../../output/ok-branch34-20261130/final-load/evidence/probe.log) · [LOAD 终态](../../output/ok-branch34-20261130/final-load/evidence/run.json) · [LOAD 归档](../../output/ok-branch34-20261130/final-load/evidence/result.tar.gz) · [SD 事件](../../output/ok-branch34-20261130/final-sd/evidence/probe.log) · [SD 终态](../../output/ok-branch34-20261130/final-sd/evidence/run.json) · [SD 归档](../../output/ok-branch34-20261130/final-sd/evidence/result.tar.gz)

### 发布进度补采

同一提交的观测版在事务中记录每 64 条断言的实际发布序号，并记录完整模型验真和整组交付时刻。SD 首片在 2,080.22 秒返回 `Sat`，2,080.36 秒验证模型，随后发布 3,861 条缓冲断言，2,092.82 秒完成事务提交。LOAD 首片在 2,563.28 秒返回 `Sat`，发布 3,901 条缓冲断言，2,577.51 秒完成事务提交。两者在事务提交后仍有交付工作。LOAD 补采在 4,378.28 秒发停止信号，4,381.10 秒在收尾中出现交付，4,394.22 秒终止，未留下 DAG。[LOAD 补采终态](../../output/ok-branch34-20261130/publication-load/evidence/run.json) · [LOAD 补采归档](../../output/ok-branch34-20261130/publication-load/evidence/result.tar.gz)

SD 补采在 3,894.24 秒触发无进展停止，3,897.22 秒在收尾中出现交付，3,910.07 秒终止，归档仍无 DAG 和错误汇总。[SD 补采终态](../../output/ok-branch34-20261130/publication-sd/evidence/run.json) · [SD 补采归档](../../output/ok-branch34-20261130/publication-sd/evidence/result.tar.gz)

另以同一份未经插桩的 release 二进制补跑 LOAD，监督器把交付前每次已返回的原生查询也计作进展；补采沿用 7,200/7,260 秒配置，另受本任务四小时时限约束。[LOAD 发布事件](../../output/ok-branch34-20261130/publication-load/evidence/probe.log) · [SD 发布事件](../../output/ok-branch34-20261130/publication-sd/evidence/probe.log) · [补跑 LOAD](../../output/ok-branch34-20261130/completed-checks-load/evidence/probe.log)

修正监督器的 LOAD 补跑在 1,463.39 秒四片到齐，2,721.50 秒完成义务认证，2,939.49 秒首片 `Sat`。从 2,958.18 秒到 3,612.05 秒，交付前同一处 `sys/vmem_pte.sail:143` 的 8 次错误路径检查依次返回，各自约 3.63、2.38、79.47、65.40、4.26、118.85、222.79、148.12 秒。它们说明这个区间一直有实际工作。为在四小时总时限内收尾，监督器于北京时间 08:34、子进程运行 3,844.24 秒时发出停止信号；3,847.08 秒出现交付，3,860.62 秒结束。该次停止原因为 `task_wall_deadline`，尚未抵达续接检查；归档只有空的输出目录。若继续区分交付前与交付后的耗时，可直接复用此监督器单独给冻结双字完整运行窗口。[实际查询](../../output/ok-branch34-20261130/completed-checks-load/evidence/probe.log) · [终态](../../output/ok-branch34-20261130/completed-checks-load/evidence/run.json) · [归档](../../output/ok-branch34-20261130/completed-checks-load/evidence/result.tar.gz)

## 为什么原模型只能回答一侧

冻结 IR 在 `extensions/I/base_insts.sail:292` 执行 `jump zz4328 is zOk… goto 816`。`Kind` 计算标签不等。记 F 为当前全部前提，G 为投影后的标签匹配成功条件，执行器先查 F ∧ ¬G，再查 F ∧ G。旧冻结运行保留了见证池大小 4 和原生 `unknown` 的耗时 1,785.42 秒。返回发生在无进展监督器发出停止信号后的收尾阶段，旧日志没有 F 和 G 的求值分项。[冻结 IR](../../output/exit-feas30-20261130/load-final/rv64d.ir#L292285) · [标签语义](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/executor.rs#L843) · [分支顺序](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/executor/region_merge.rs#L379) · [旧查询](../../output/exit-feas30-20261130/load-final/evidence/tail.txt) · [旧终态](../../output/exit-feas30-20261130/load-final/evidence/run.json)

**冻结双字 LOAD 的两次求值。** 本机在 2,813.10 秒得到首片 `Sat`，2,813.25 秒验证出口模型，4,520.72 秒完成自然交付。分支谓词是 `Var(871683)` 及其否定，两侧均记录 `projected:true`。F 有 3,974 条已发布断言；F、G、¬G 的去重节点数分别达到旧探针的 100,000 节点计数上限。G 的顶层是二元析取，记录到的首项是二元合取，其内又含三元析取；原池的等式试值无法直接修补这类合取。4,535.45 秒取得第二侧模型分项后按诊断目的停止；收尾查询的 12.68 秒和原运行的 1,785.42 秒都包含停止信号的影响。[双字两侧原始记录](../../output/ok-branch34-20261130/diagnostic-local-load/evidence/probe.log) · [停止原因](../../output/ok-branch34-20261130/diagnostic-local-load/evidence/run.json)

| 同一进程内的模型 | F | ¬G，即标签不同 | G，即匹配 Ok |
| --- | --- | --- | --- |
| 已验真出口模型 `131805455276688`，880 个常量解释 | 真 | 真 | 假 |
| 其余三项，每项 71 个常量解释 | 未定 | 真 | 假 |

半字对照沿用双字的 IR、TOML 和源码位置，仅将 LOAD 编码改成 `0x00009103`；`-T 32`，程序 600 秒、外限 630 秒。两片在 92.22 秒到达，266.83 秒首片 `Sat`，321.03 秒交付。F 有 708 条断言、40,282 个不同的 Z3 AST 节点；G 是含两个合取项的析取，有 31,456 个节点。¬G 多一个否定节点。已验真的出口模型在 F 和 ¬G 上取真，在 G 上取假。池中其余三项在 F 上未定，在 G 上均取假；两侧都已执行标签投影。已有试值能拆顶层析取，单项修补处理位向量字段等式，遇到这些合取项就未命中。[半字诊断](../../output/ok-branch34-20261130/diagnostic-halfword/evidence/probe.log) · [只读探针](../../output/ok-branch34-20261130/observation.patch) · [析取与等式试值](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/witness_shadow.rs#L734)

旧版双字诊断以 `0c221597` 加只读探针运行，该提交的源码树与合入提交 `d1092d0d` 相同。4090 上 2,383.51 秒到齐四片，2,702.33 秒开始出口义务认证，此后连续 1,800 秒无进展。4,502.44 秒发停止信号，4,517.59 秒结束，未到达目标分支。上表来自相同输入和探针的本机补测。交付提交另加了只读观测点，逐批记录实际发布到的断言序号。[4090 终态](../../output/ok-branch34-20261130/diagnostic-load/evidence/run.json) · [补采探针](../../output/ok-branch34-20261130/publication-observation.patch)

## 修复和语义

1. 在最外层循环出口取得并验真片内模型时，同时保存片选择、固定代换和化简后的出口前提。原有 `install_witness` 已把模型加入见证池。求解器恢复另一执行臂时清除这份片信息。[保存出口片](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/loop_exit.rs#L31) · [模型入池](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/witness_shadow.rs#L629) · [臂清理](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/arm_replay.rs#L231)
2. 普通续接分支的旧见证检查未命中时，取出这份片信息一次。在片选择下化简目标，先让现有模型池按露出的字段试值。若仍需要模型，就从解释常量最少的一份旧模型取值，成批代入片守卫与目标；会令目标恒假的一批拆半重试，冲突单项留给求解器。保留的绑定同时化简片前提，独立查询保留这些等式。[普通分支入口](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt.rs#L4323) · [续接查询](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/loop_exit.rs#L123) · [选择相容取值](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/witness_shadow.rs#L29)
3. 试值和片内求解产生的候选都要用同一个模型核验当前全部已发布断言、缓冲断言和原分支条件。只接受整式求值为真的模型。片内无解、求解未定或验真失败时继续原查询；程序停止时传播停止状态。候选对全局 `Unsat` 的判定仍由原查询负责。[完整前提](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/query.rs#L905) · [模型验真](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/witness_shadow.rs#L639)

## 先红后绿及回归

| 验证 | 结果 |
| --- | --- |
| 双向见证 | 最小分支要求选中第一片且字段等于 `0x35`。原实现需要一次原生查询，首版修复后双向均为零。再要求另一字段等于 `0x19`，首版仍需一次，加入相容取值后双向仍为零。两侧结果与独立检查点重放一致。新增冲突断言后原查询返回 `Unsat`。[测试](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/query_tests.rs#L920) · [原实现红测](../../output/ok-branch34-20261130/red-guarded-field/job.log) · [首版红测](../../output/ok-branch34-20261130/red-compatible-inputs/job.log) · [绿测](../../output/ok-branch34-20261130/compatible-green/job.log) |
| 交付后前提变化 | 需要两个字段同时变化时，片内求解后的模型在完整前提上通过。用新增断言选择另一片时，第一片模型被拒绝，原查询找到合法模型。[测试](../../.worktree/isla-ok-branch34-20261130/isla-lib/src/smt/query_tests.rs#L962) |
| 半字 LOAD 实测 | 首版按片查询有 33,138 个节点，原生耗时 293.57 秒，595.67 秒验真、596.47 秒进入解包。相容取值版保留 69 项，节点降至 7,412，原生耗时 2.38 秒，388.03 秒验真、388.73 秒进入解包。两次各用一次片内原生查询，计时受共享机负载影响。[首版](../../output/ok-branch34-20261130/refined-halfword/evidence/probe.log) · [相容取值版](../../output/ok-branch34-20261130/compatible-halfword/evidence/probe.log) |
| 路径合并矩阵 | 从上层运行 `make -C isla test-path-merge`，按新目录发现 111 个场景，分四组。与 `5b72b16a` 同源码树的基线 `8f8ff189` 相比，1,332 格均 PASS，无重试，逐格差异及正反向原生计数变化均为 0。[逐格比对](../../output/ok-branch34-20261130/matrix-final/compare.json) · [重试记录](../../output/ok-branch34-20261130/matrix-final/retried.json) |
| 库与格式 | `cargo test --offline --locked -j12 -p isla-lib -- --test-threads=4 --skip i128_to_i64`，库单测 1,593 通过、27 忽略、3 筛除，集成和文档测试通过。`cargo fmt --all`、`cargo fmt --all --check` 和 `git diff --check isarch..HEAD` 通过。[库测试](../../output/ok-branch34-20261130/library-final/job.log) |

交付分支 `perf/ok-branch34-20261130`，功能提交 `30b5a32a`，父提交 `5b72b16a`。新增回归为 Rust 单测。正式测量使用经过批量代入函数整理、停止处理和臂清理的提交版本。无相容取值的首版长跑已取消，保留其阶段日志，把本机资源给最终版和双字诊断。[受测版本记录](../../output/ok-branch34-20261130/experiments.json) · [持久队列](../../output/ok-branch34-20261130/scheduler-active/queue-status.json)

交付前重新执行 `git rebase isarch`，当时最新头仍为 `5b72b16a`。私有工作树干净，分支相对主线 0 落后、1 领先。所有调度任务均已终结，无待恢复任务。调度器的错误项包含预期红测和被监督器停止的实验；各项验收按上表的日志及输出判定。[队列终态](../../output/ok-branch34-20261130/scheduler-active/ended.json) · [调度汇总](../../output/ok-branch34-20261130/scheduler-active/summary.json)
