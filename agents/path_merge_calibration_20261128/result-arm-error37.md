# 冻结 LOAD 交付前的 PTE 断言失败路径

冻结双字 LOAD 在正常出口交付前共有 **11 条** `check_PTE_permission` 的失败快照，全部来自**后续段的 TLB 命中臂**，检查同一断言 `pte_W ⇒ pte_R` 的假臂，即 `W=1, R=0`。旧补跑记录了前 8 次原生查询，共 **644.91 秒**。同版带探针复跑确认前 **10 条均不可达**，第 11 条在程序到限时返回 `Unknown`。完整公式从 39,303 增至 233,862 个节点。最慢的已完成检查来自 `n=8` 的第 6 段，Z3 资源步数是同片第 2 段的 **42.5 倍**。 [失败快照][probe-log] · [逐条认证][query-log] · [旧补跑][old-log] · [到限记录][run]

建议先按片把失败公式做析取，一次证明同片的一组失败臂不可达。同片全为 `Unsat` 时，11 次可减到 3 次原生调用。正常出口模型可尝试验证失败臂是否可达，前提是该模型满足该叶自己的完整失败快照。 [现有批处理][parallel] · [出口片模型][slice]

## 检查内容与交付顺序

`solve-state` 在载入 IR 后把 Sail 断言降为条件跳转。条件假时执行 `Exit(AssertionFailure)`。冻结 IR 的条件是 `pte_W ⇒ pte_R`。`check_PTE_permission` 有两个调用方。页表遍历在 `pte_is_invalid` 中已排除只写编码，再检查叶权限。TLB 命中时从缓存项取 PTE 低位，直接进入同一权限检查。旧日志只存源位置和计时，两个调用方共用这一个位置。 [断言降级][lowering] · [冻结 IR][ir] · [有效性筛查][pte-invalid] · [页表调用][walk] · [TLB 调用][hit]

执行失败时，`advance_arm` 先用已有守卫反证检查。没发现矛盾时，把失败守卫定义成选择符，冻结逻辑臂看到的断言、定义、活动条件和事件。根事务用自己的成功域完成认证与提交，再把暂存失败叶交给认证器。失败叶用各自的检查点重放。当前配置下，`Unsat` 的叶丢弃，`Sat` 的叶带认证标记交给调度器。Sail 返回的 `Err(Memory_Exception)` 也属于可续接的正常出口。成功续接帧与交付的错误叶共享编号和路径签名的分叉前缀。日志中的 `ls_region_delivery` 位于该过程返回以后。 [冻结入口][capture] · [检查点][snapshot] · [交付顺序][delivery] · [分配任务][publish] · [交付事件][delivery-event]

`deferred_assertions.rs` 里还有一套走到出口才证明的义务。例如，符号解包先假设标签成立，同时保存「义务前缀 ∧ 当前守卫 ∧ ¬安全条件」。该处可把坏条件一并做析取，因为调用方只需要知道是否有任一个反例。旧补跑的 1,449 项义务在 2,721.50 秒已经返回 `Unsat`。这里的 Sail 断言已降为跳转，失败臂先冻结并排除出正常域，根提交后另外认证。 [登记义务][obligation] · [义务查询][obligation-query] · [旧补跑日志][old-log]

失败快照中的调用栈为 `translate → translate_TLB_hit@32 → check_PTE_permission@157`。初始 TLB 为空，未命中后只从 `pt_walk` 的 `Ok` 返回填项。可写位和可读位来自当时已通过有效性检查的 PTE。更新只改 A、D 位。后续段查 TLB 时，缓存选择会经过索引、命中条件和前段回边上的合并值。每个片的首段均没有留下此处的失败快照。因此把当前失败位向量与早先的 PTE 有效性连起来，需要沿缓存选择回到写入点。 [失败快照][probe-log] · [TLB 初始化、读写][tlb] · [缓存填项][miss] · [A/D 位更新][ad-bits]

## 公式构造与已有耗时

设 `Fᵢ = (∧ 第 i 个快照重放得到的断言) ∧ 失败守卫ᵢ`。重放按顺序恢复常量绑定和断言，相邻检查点只共享事件顺序和对象身份都相同的一段。快照投影保留当时事务内的全部 SMT 事件，另外追加活动条件。已经带守卫的早期片和分支断言随前缀重放。每个叶将 `sᵢ ⇒ Fᵢ` 加到原生求解器，并执行 `CheckSatAssuming(sᵢ)`。未选中的选择符可以为假，所以其他叶的公式不会改变这次可满足性的答案。冻结 TOML 有 `arm_error_leaf=true`，使用默认求解策略与串行错误叶认证，求解器默认每 64 叶才换一个。 [事务事件投影][projection] · [恢复检查点][replay] · [查询构造][query] · [配置][config] · [批次与并行缺省值][defaults]

旧补跑在墙钟 2,939.49 秒得到首片 `Sat`，错误路径查询从 2,958.18 秒到 3,612.05 秒连续返回。前两次分别 3.63、2.38 秒，第五次又回到 4.26 秒。第 6–8 次共 489.76 秒（75.9%）。2,732.38 秒记录的 3,974 条前提和至少 100,000 个 Z3 AST 节点属于正常出口片，错误叶的完整公式要按自身快照计数。旧补跑在 3,844.24 秒收到停止信号，3,847.08 秒才出现交付记录。旧日志只能确认这 8 次返回，不能据此确定该批总叶数或逐叶结果。 [旧补跑日志][old-log] · [旧补跑终态][old-run]

### 逐条查询

四片在 2,036.63 秒到齐。1,449 项出口义务在 3,901.14 秒返回 `Unsat`，首片 `n=1` 在 4,040.40 秒返回 `Sat`，4,043.92 秒开始串行认证 11 条失败快照。用探针输出的选择符匹配快照和查询，段号按该片此前走过的回边数加一。`n` 是片内总段数，段号按执行顺序计。旧补跑的 8 个秒数按同站点的原生调用次序列出。 [阶段及逐次结果][query-log] · [回边和快照][probe-log] · [旧补跑][old-log]

完整式节点是本叶的失败守卫与全部前提合取后的去重 Z3 AST 节点，守卫节点是该合取中失败守卫自身的去重节点。Z3 资源步数取本次查询调用前后的 `rlimit count` 差值。耗时取程序原生调用计时，两次在共享机上的数字可有波动。

| 次序 | n / 段号 | 快照选择符 | 前提断言 | 完整式节点 | 守卫节点 | Z3 资源步数（百万） | 复跑秒 / 判定 | 旧补跑秒 |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 / 2 | s102287 | 668 | 39,303 | 194 | 53.50 | 11.64 / Unsat | 3.63 |
| 2 | 4 / 2 | s168566 | 1,016 | 60,427 | 194 | 3.35 | 1.92 / Unsat | 2.38 |
| 3 | 4 / 3 | s228965 | 1,337 | 79,803 | 213 | 179.76 | 31.21 / Unsat | 79.47 |
| 4 | 4 / 4 | s291615 | 1,658 | 100,979 | 232 | 144.84 | 26.06 / Unsat | 65.40 |
| 5 | 8 / 2 | s366535 | 2,004 | 121,100 | 193 | 22.86 | 19.81 / Unsat | 4.26 |
| 6 | 8 / 3 | s433691 | 2,325 | 138,972 | 213 | 94.21 | 19.48 / Unsat | 118.85 |
| 7 | 8 / 4 | s503089 | 2,646 | 158,642 | 232 | 446.44 | 140.61 / Unsat | 222.79 |
| 8 | 8 / 5 | s574708 | 2,967 | 176,537 | 251 | 403.70 | 118.84 / Unsat | 148.12 |
| 9 | 8 / 6 | s648550 | 3,288 | 196,229 | 269 | 970.90 | 208.29 / Unsat | — |
| 10 | 8 / 7 | s724619 | 3,609 | 214,146 | 289 | 676.15 | 139.14 / Unsat | — |
| 11 | 8 / 8 | s826105 | 3,930 | 233,862 | 308 | 51.47 | 17.53 / Unknown | — |

前 8 次在复跑中共耗时 369.57 秒，10 次 `Unsat` 合计 717.00 秒。第 11 条启动后在程序达到 4,800 秒限时时返回 `Unknown`，4,805.60 秒出现交付日志。其后监督器发出收尾信号，子进程最终为 SIGKILL，峰值 RSS 为 14.04 GiB。监督器标记 `diagnostic_goal_observed` 表示见到了交付事件，该事件出现在程序限时之后。第 11 条的可达性仍待证。 [停机前后的原始日志][limit-log] · [进程终态][run]

### 后段为什么更慢

同片每多走一段，表中的失败公式就多 321 条前提。以 `n=8` 为例，第 2 到第 6 段的完整公式从 121,100 增至 196,229 个节点，失败守卫从 193 增至 269 个节点。第 6 段用了约 42.5 倍 Z3 资源步数、45.5 倍布尔传播和 77.7 倍冲突。从 `n=4` 第 4 段换到 `n=8` 第 2 段时，累计前提及原生求解器中的公式继续增大，Z3 资源步数仍从 1.45 亿降到 2,286 万。更长的前段历史增加了必须证明的 TLB 选择关系，求解难度由失败守卫选到哪些历史约束决定。公式大小和同一个求解器已处理的叶数都无法单独解释耗时。 [逐叶规模及 Z3 计数][query-log] · [历史守卫缩写][backedge]

错误公式有大量共享。第 8 条与第 7 条重放共用 454,517 / 577,185 条 SMT 事件。当第 8 条入求解器后，8 个带选择符的公式合计 176,581 个去重节点，只比第 8 条自己的 176,537 多 44 个。Z3 仍需分别处理每次假设下的反证。各条公式构造和探针遍历耗时 0.15–1.12 秒。Z3 原生求解才是旧补跑出现百秒单次耗时的环节。尚未用同一批公式对照「分别新建求解器」的成本。 [重放及查询数据][query-log]

## 修法候选

1. **批量证明失败臂不可达。** 在 `parallel_errors.rs:20` 按原顺序收集一批快照，由 `arm_error_replay.rs:26` 逐个翻译，冻结各自原生 AST。沿用 `query.rs:173` 的选择符，把本批的「至少一个选择符为真」作为这次查询的目标。若析取 `Unsat`，每个 `Fᵢ` 必然 `Unsat`。若析取 `Sat`，只接受同一份求解模型能在完整失败公式上验真的叶，其余叶继续查询。批查未定且程序继续运行时，沿原逐叶认证处理，以保存错误位置、策略和次序。若程序已停止，传播原停止状态。存在式析取只要求其中一个失败快照可满足，各快照前提不可混成一个共同合取。常量重绑定仍按各自快照冻结。整批全死时，合成一个析取可由 11 次降至 1 次。先按 `n=2、4、8` 分组可由 11 次降至 3 次，组内复用的前缀更多，单次查询只处理一片。首次验证应分别计时析取构建、重放和 Z3 原生求解。 [批次入口][parallel] · [重放][replay] · [选择符][query] · [结果交付][publish]
2. **按失败叶自己的片缩小公式，优先反证局部矛盾。** 在 `region_engine.rs:79` 保留失败时的片选择及与该片绑定匹配的代换，在 `query.rs:173` 构造失败公式时沿用 `loop_exit.rs:50` 的代换思路，只使用由失败域蕴含的选择和等式。段数未确定的快照继续用自己的完整公式。可先保留能推出矛盾的前缀子集，子集 `Unsat` 足以判死。子集 `Sat` 须在完整失败公式上验真，未验真就回到完整检查。首个正常出口模型、以及池中其他模型，可当 `Sat` 的试值来源，只有同一模型满足失败快照全部断言及失败守卫时才能接受。正常退出的到达守卫、后续前提和出口片化简结果都不进入失败公式，否则会遮掉较早错误。这一站点可先沿带守卫的 ITE、等式缩写和位切片追到产生 PTE 的分支，在各仍可能选中的值上找到与失败位冲突的事实。正常路径保留原断言，遇到无法证明的初始值或任一未决候选时，沿原入口认证。若局部证明成功可省去该叶的原生查询。仅做片内投影时收益来自裁掉互斥片及无关历史，调用数可能维持不变。 [冻结入口][capture] · [按片代换][slice] · [完整模型核验][model] · [失败公式][query]

## 采集条件

隔离工作树基于 isarch `7c61e1995a475306e86c06df0d7fa990b5abc3fa`。旧补跑用的 `30b5a32a` 对应同一源码树。探针以 `cargo build --release --offline --locked -j12 --bin isarch` 构建，观测差异保存在实验输出。只读观测复用冻结 IR、TOML、官方 Z3 5.4.0、LOAD `0x0000b103`、`-T 32 --path-merging --path-cache-only`。沿用原 TOML 的诊断配置，本次依靠诊断开关输出观测，旧补跑另外使用了 `ISLA_STATS=1`。4090 正执行正式 SD，诊断复用已有调度队列的本机槽位。旧补跑在第 3,612 秒仍有查询、诊断需覆盖自然交付，因此程序限时定 4,800 秒，外限 4,860 秒。监督器记录片内步骤和原生查询回传，连续 1,800 秒无进展停止，看到整组交付也停止。两个修法的墙钟收益尚待实测。首次调度因本机输入未就位在启动前失败，重试为本机工作目录补齐了同一批输入链接。 [任务参数][task] · [监督器][runner] · [临时观测差异][patch] · [队列终态][queue]

交付工作树已通过 `git rebase isarch` 更新至 `a316974b`。本报告的运行、观测二进制和源码行均对应受测版本 `7c61e199`。

[old-log]: ../../output/ok-branch34-20261130/completed-checks-load/evidence/probe.log#L704
[old-run]: ../../output/ok-branch34-20261130/completed-checks-load/evidence/run.json
[ir]: ../../output/ok-branch34-20261130/completed-checks-load/rv64d.ir#L55459
[assertion]: ../../sail-riscv/model/sys/vmem_pte.sail#L123
[pte-invalid]: ../../sail-riscv/model/sys/vmem_pte.sail#L81
[walk]: ../../sail-riscv/model/sys/vmem.sail#L116
[hit]: ../../sail-riscv/model/sys/vmem.sail#L246
[lowering]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/ir.rs#L1708
[capture]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_engine.rs#L73
[snapshot]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/transaction.rs#L913
[delivery]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_merge/delivery.rs#L27
[publish]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_merge.rs#L1448
[delivery-event]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_merge.rs#L3061
[parallel]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_merge/parallel_errors.rs#L11
[query]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/query.rs#L173
[replay]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/arm_error_replay.rs#L26
[obligation]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/deferred_assertions.rs#L401
[obligation-query]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/deferred_assertions.rs#L560
[slice]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/loop_exit.rs#L50
[model]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/witness_shadow.rs#L639
[defaults]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/config/path_merge.rs#L280
[config]: ../../output/ok-branch34-20261130/completed-checks-load/scenario.toml#L288
[task]: ../../output/arm-error37-20261201/load-retry/task.json
[runner]: ../../output/arm-error37-20261201/run-probe.py
[patch]: ../../output/arm-error37-20261201/observation.patch
[probe-log]: ../../output/arm-error37-20261201/load-retry/evidence/probe.log
[tlb]: ../../sail-riscv/model/sys/vmem_tlb.sail#L73
[miss]: ../../sail-riscv/model/sys/vmem.sail#L294
[ad-bits]: ../../sail-riscv/model/sys/vmem_pte.sail#L241
[projection]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/smt/transaction.rs#L690
[query-log]: ../../output/arm-error37-20261201/load-retry/evidence/probe.log#L1142
[backedge]: ../../.worktree/isla-arm-error37-7c61e199/isla-lib/src/executor/region_merge/loop_control.rs#L508
[limit-log]: ../../output/arm-error37-20261201/load-retry/evidence/probe.log#L1184
[run]: ../../output/arm-error37-20261201/load-retry/evidence/run.json
[queue]: ../../output/formal-2h35-20261201/scheduler/results.jsonl
