# 延后模式下的循环回边判定

**推荐收窄改法 B。对能证明由具体计数退出的继续侧，保留完整守卫并延后查询。其余未判死的循环继续侧沿用 B 的即时可行性检查。** 冻结的 STORE、LOAD 都用具体下标遍历 64 个 PMP 表项。此规则预计把已定位的 `pmpCheck@80` 新增原生查询由 24、30 次分别降到 **0、0**。H5 的退出标志与下标由同一符号条件更新，无法取得这项证明，仍由 B 排除第 4 次候选回边。无需限制迭代次数，也无需新增开关。[既有修复及同窗结果][fix]

**有限域可作为第二步，优先级较低。** 历史探针已经在 H5 第 4 次候选继续侧得到空域。可以在同一守卫下只求一个相关标量的域。但 LOAD 的 66.36 秒慢入口本身就只求一个标量，减少目标数不能限制单次扫描成本。建议先单独验证第一步的查询数、成功根和终态，再决定是否叠加有限域。[H5 诊断][diag] · [LOAD 锚点测量][anchor]

调查基点为任务工作树的 `20b62254`，包含 A（`4e6a457e`）、B（`4f3a473d`）和 C（`20b62254`）。以下查询数均区分既有测量与设计预期。

## 两个循环实际执行什么

| 位置 | 控制流与数据 | 终止依据 |
| --- | --- | --- |
| `pmpCheck` | Sail 在零表项时直接返回。否则 `foreach i from 0 to sys_pmp_count - 1`，仅 `PMP_NoMatch` 继续，部分匹配和完整匹配均返回。两组短测 TOML 把顶层 `sys_pmp_count` 设为具体值 64。冻结 IR 的初值 16 会被 `initialize_letbinding` 的配置值覆盖，`sys_pmp_usable_count=32` 不参与循环头比较。[Sail][pmp] · [短测配置][config] · [初始化][init] | 从 0 开始，最迟在下标 64 退出。地址、权限和匹配结果可为符号值，均无法改变这条递推。 |
| H5 的 `prop` | `low=00/10/01或11` 分别对应 `n=1/2/4`。每轮写一次，保存 `off=i`，若 `off==n-1` 就设 `finished=true`，另一侧设 `i=off+1`。IR 在 `@140` 选择更新，在 `@154` 测试 `finished`，假侧经 `@155→22` 后跳。[Sail][h5] · [编译 IR][hir] | 每个具体输入最多写 4 次，只有 3 次可达后跳。延后执行可以反复展开不可达的继续侧。3 位输出计数 `count` 虽一直具体，满 8 即回绕，也不控制退出。 |

在冻结 PMP IR 中，`@43` 初始化 `zz419=i`，`@45` 测试 `i > zz412`，真侧去 `@120`。慢点 `@80` 测试“匹配结果是否异于 NoMatch”。真侧去 `@83`，假侧依次经 `81→82→117→118→119→45`。`@118` 是 `i = @iadd(i, zz417)`，`zz412=63`、`zz417=1`。对冻结指令的跳转和落空边做双向可达检查，含 `@80` 的强连通分量有 41 条指令。分别移除 `@118` 或 `@45` 都会切断 `@80` 的全部重访。分量中只有 `@118` 写 `i`，没有指令写界或步长。[循环头][pirhead] · [匹配分支和加一][pirmatch]

H5 第一次写后，`i` 为带守卫的具体值 0/1。后续合并将其表示为位向量符号。记第 j 轮比较为 `Pⱼ=(iⱼ₋₁==n-1)`，则 `iⱼ=ite(Pⱼ,iⱼ₋₁,iⱼ₋₁+1)`、`Fⱼ=ite(Pⱼ,true,Fⱼ₋₁)`。取继续侧须满足历轮守卫和 `¬Fⱼ`。旧诊断的 8 组、64 个快照重放记录一致：第 1 次可达输入为 {1,2,3}，第 2、3 次为 {1,3}，第 4 至 8 次均不可满足。未启用 B 的长跑在 120 秒内仍记录了 495–497 次候选后跳。真实拆分写由 `misaligned_order(n)` 给出 `first/last/step`，同样由 `offset==last` 控制更新和退出，具体轮数应按该函数自己的输入判断。[逐输入重放][replays] · [历史计数][diag] · [真实拆分写][vmem]

## 现有检查为何会命中 PMP

`run_loop_inner` 遇到具体布尔值时直接选择后继。因此 PMP 的 `@45` 可自行退出。遇到符号条件时，分别对条件及其否定调用 `feasible_when_deferred`。判定层先尝试结构判假和 `finite_domain_bool` 判假，延后且仍未判死时才用 B 的回调决定是否立即检查。`None` 允许带守卫继续执行，不能据此记录已证明可满足。[执行分支][run] · [判定层][dedup] · [结果映射][feasible]

`loop_reentry_sides` 从当前分支的两个后继出发分类。`back_edge_predecessors` 在区域内反向搜索所有能到达 **该分支 PC** 的点，因此 `@81` 命中，即使从它出发要先经另一个具体循环头才可能重返 `@80`。`try_region` 可把同层同出口的重访保存为 `pending_branch`。`execute_loop_region` 用工作栈展开实际存活的臂，满足条件时折叠已到达的退出前沿。该函数也用反向集合安排臂的先后次序。这个集合只证明图上有路，调换处理顺序也无法判死 H5 继续侧。[回边识别][sides] · [反向搜索][fold] · [挂起条件][suspend] · [循环执行器][loop]

## 路线一：以具体递减量证明可延后

**静态条件每个函数、分支、方向计算一次，运行时只读三个槽。** 首版只识别冻结 IR 中通用的有符号 64 位升序单位步长形式，允许循环体内的提前返回。按以下条件核发证明，其他形状保留已有 B 行为。

1. 在完整指令控制流图上，确认同一调用内有唯一循环头 H，H 的测试是 `i > U`，真侧离开当前循环。继续侧重访该分支必经唯一更新 L 和 H，顺序为先 L 后 H。每个能返回 H 的迭代恰好执行一次 L。可保守要求删去 L 的回跳后，循环分量内无环，并拒绝多入口、旁路和其他回跳。证明范围包含所有可能返回的边，异常退出可作为终点。
2. L 形如 `i = @iadd(i,s)`。三个槽都是彼此独立、已初始化、地址未逃逸的局部整数。循环内只准 L 写 `i`，`U,s` 循环不变。检查重声明、隐式写、间接写和调用可见的别名。要求候选继续侧至下次 H 的计数更新可直接执行，不能在该段引入另一轮的计数值。冻结 PMP 的这段只有直线指令和跳转。
3. 在实际候选分支帧中读出三个 `Val::I64`，验证 `i≤U`、`s=1` 和 `U<i64::MAX`。共享缓存只放槽位、极性和静态证明。每帧重新读值，带守卫的值、符号值及形状不符的帧均交回原判定。执行器的 `@iadd` 使用 `wrapping_add`，必须排除最后一次加一溢出。[已有全图和地址逃逸分析][cfg] · [比较及加法语义][integer]

**证明。** 对已经进入循环体的一轮，在数学整数中取自然数 `R=U-i+1`。每走一次继续侧并回到 H，`i` 都具体增加 1，`R` 都减少 1。最后一次更新为可表示的 `U+1`，H 计算出具体真值并退出。因此从当前帧至多再执行 `R` 次 L，提前返回只会减少次数。证明仅涉及该调用的这条回边。其他被调用函数、其他环和真正无限的 Sail 程序有各自的终止行为。对于任意 Sail 输入，识别失败只影响查询策略。举例来说，具体的零步长、界随下标一起增加、绕过 L 的 `continue`，以及在最大整数上加一，都可能使“下标具体”或“本轮循环头可判定”成立而仍无限重访。

**与可行性的关系。** 即使某个前缀使 NoMatch 不可达，计数证明也只授权延后。执行器仍保留该侧完整守卫、先前的断言义务和正常出口认证。保留一个潜在可行臂不会删除真路径，也不会凭空认证 SAT。未获证明的继续侧依旧走 B 的查询、未知及错误处理。只有获得不可满足证明时才以不可达为由剪枝。原有禁止原生分支检查的模式继续遵守其查询策略。[臂守卫][arm] · [义务与出口认证][exit]

**改动面和成本。** 在 `ir/regions.rs` 的 `FunctionRegions::analysis/region` 旁，复用 `full_cfg`、`instruction_operands`、`address_taken` 和每分支缓存，登记各方向的识别结果。沿用 `executor/region_merge.rs::loop_reentry_sides` 与 `run_loop_inner` 的惰性回调，对命中的候选做上述常数次槽读取，无须为每轮重建反向图。`loop_fold.rs::back_edge_predecessors` 仍可供折叠排序，`execute_loop_region` 无需承担证明或查询。已有 `bounded_loops` 只准入有环区域，`RegionCfg::always_terminates` 不能自行证明这种计数环。[函数分析][cfg] · [循环准入][admit] · [已有调用点][sides]

对已观测的 PMP 继续侧，预期额外原生回边检查与完整域扫描均为 **0**。H5 的回边仍用 B，既有四个长跑合并格各有 4 次**全场**原生检查。原始同窗日志中，PMP 回边查询的线程累计墙钟为 STORE 988.544 秒、LOAD 1,225.702 秒，单次最大 87.754、94.322 秒。这些数不能直接抵扣进程墙钟，成功根能否从 22、21 恢复到基点的 50、33 仍待同窗验证。主要风险是漏掉回绕、绕行或写入，以及将路径值误存在共享缓存。对巨大的具体上界，此法只保证有限，仍可能执行很多轮。[原始同窗统计][short] · [既有功能矩阵][fix]

## 路线二：在候选守卫内证明相关标量域为空

**先定位能复现的查询。** 在第 4 次 `@154`，`finished` 的符号是 239。以其假侧进入 `@155` 时，更新后的 `i` 是 238，本轮参与比较的旧 `off` 是 176，两者均有 `prefix.bounds=None`、`compute_finite_domain=Known([])`。第 2、3 次继续侧的更新后 `i` 分别为 `Bounded([2])`、`Bounded([3])`。这些编号只用于复核该次运行。当前提交已含改法 A，`comparison_subjects` 会进入 `Ite`，但在等式/不等式中只选一侧为常量的比较对象。A 的真实 H5 日志只得到符号 50 的符号扩展，未取得候选上界，`finite_domain_bool` 返回 `None`。[第 4 次快照探针][probe] · [A 的观测][alog] · [布尔判定][fbool]

1. **候选选择。** 在同一调用的循环图上，从继续判定沿数据定义及决定赋值的控制条件反向追踪，和循环头“上一轮写入、本轮覆盖前读取”的标量槽取交。在 H5，`@154←finished←@140 的比较←off←入轮 i`，其中 `@23` 保存 `off`，`@147` 写出下一轮的 `i`。第 4 次可取实际比较所用的 `off=v176`，或按跨轮槽取 `i=v238`。新 `i` 与 `finished` 有共同的选择条件，新 `i` 本身未必是 `finished` 定义的子项。仅在当前守卫文本中查找同一符号会漏掉它。静态槽位可缓存，实际帧只选择已绑定的位向量符号，剔除 `count`、存储值和布尔标志，不遍历全部局部量。同一符号去重，取得一个可靠的空域即可停止。[H5 更新及比较][hirupdate] · [指令操作数][operands]
2. **前缀与调用点。** 令 P 为当前执行前缀（含到达本分支的守卫和已生效的定义），g 为所选继续侧的极性。所需的是 `finite_domain(sym | P ∧ g)`。在 B 的即时查询之前，对有事务且有限域索引有效的候选，复用 `with_transaction_condition` 临时安装与真实子臂等价的完整继续守卫，在作用域内调用 `Solver::finite_domain`，退出作用域后才决定是否调用 B。父臂守卫的合成沿用 `branch_arm` 的规则。没有活动事务时沿用原分支入口。首轮调试应与真实子臂已安装守卫的 `@155` 对照，检验投影能否在这个更早的调用点给出同样答案。用父前缀单独求域会混入本轮仍可退出的输入。[守卫作用域][guard] · [真实臂事务][armtx] · [域入口][domain]
3. **判死规则。** 只要 s 是此臂上有定义的标量，P ∧ g 的每个求解模型都须给 s 赋一个域内值。`Known([])` 因此证明该侧不可达。`Bounded` 的契约包含所有可行值，若运算完整完成，空上界同样充分。非空上界不能认证可行性。无结果、重绑、索引缺失和被中断的运算都不给出剪枝证明，遵循原判定或中止处理。不能用第 4 次继续侧的空域去剪同一分支的退出侧。仅用有限域替换 B 会丢失既有“不等式约束符号上界”夹具的收敛保障，所以未证空的未知继续侧保留 B。[域契约及实现][domain] · [既有 B 回归][btest]
4. **缓存与代价。** 调用有缓存的 `finite_domain`，其键是当前 `PrefixIndex` 内的（符号、是否暂存模型、是否延后）。断言、布尔定义、守卫压入/弹出及重绑会清理或失效相关缓存，守卫切换也失效活动投影。可复用同一有效前缀中的域及现有投影缓存，不能仅按 PC、槽名或符号编号跨臂复用空域。H5 相邻轮本来就创建新符号。临时安装守卫也有缓存失效成本，缓存命中率需实测。[域缓存][domain] · [失效规则][cache]
5. **最坏开销与查询数。** 缓存未命中时，`compute_finite_domain` 从一个目标遍历定义依赖，对每个有上界的锚点做候选投影，必要时还进入 `combined_values`。LOAD 历史最慢完整入口对单一符号 98099 用时 66.358 秒，遍历 1,266 个锚点、2,549 个候选，访问定义 1,611,324 次，去重后只有 12,507 个。首锚点已得到最终单值上界，但其余投影仍耗去 61.417 秒。测点在读数据切片，不能据此估算 H5 耗时，却足以说明通用回边可能达到同量级。首个非空上界也不能排除后续交集为空。[扫描实现][scan] · [逐锚点证据][anchor]

若要先试成本更低的域判死，可在同一守卫下复用已缓存的完整域，或只对已有穷尽候选的相关锚点调用 `project_finite_values`。只有投影证明空域才提前结束，其余结果交给 B。这样可以避开全依赖链的逐锚点扫描，但单次投影仍有成本，既有探针也未证明特定单锚点能排除 H5 的第 4 次回边。这只决定是否多做一次优化，不限制路径探索。[投影入口][project]

这一路需要在 `ir/regions.rs::FunctionRegions` 保存候选槽，在 `executor.rs::run_loop_inner` 和 `executor/region_merge.rs::feasible_when_deferred` 传入所选侧及槽的实际符号，在 `smt/dedup.rs::check_sat_with_for_branch_when_deferred` 插入有守卫的域判死步骤。复用 `smt/transaction.rs::with_transaction_condition` 和 `smt/finite_domain.rs::finite_domain`，优先置于仍需 B 的继续侧，避免扩大所有普通前向分支的成本。若第 4 次观察在新位置复现，当次 H5 判死新增原生查询为 **0**，此前未证空的回边仍可能查询。单独添加域判死不能消除既有 PMP 的 B 查询，NoMatch 完全可能可行。与路线一叠加时，PMP 先由具体计数证明分流，额外域扫描和原生回边查询均为 **0**。

## 实施时的验收依据

- 先给具体计数、符号提前返回的通用 IR 夹具写回归，验证递归和平铺都到达相同出口、保留两种匹配结果，并断言该继续侧 `loop_reentry=0`。用零步长、最后一步溢出、改写界、跳过更新及带守卫的下标做静态拒识测试，无需运行无限循环。
- 保留 B 的不等式上界回归。H5 核对四格长跑均交付 1 条、四个输入的写地址、数据、宽度和次数与 off 等价，第 4 次仅剪继续侧。若试路线二，分别记录每侧的目标、守卫、域、缓存命中、锚点数和墙钟，并覆盖兄弟臂、回滚和重绑，确保旧空域不能泄漏。
- 实现后从上层运行 `make -C isla test-path-merge`，再复用冻结 IR、配置和 300 秒同窗，分别核对 PMP 回边查询数、成功根、未完成路径及已发布终态。LOAD 基点此前未发布完整终态统计，比较时单列缺项。这里的 0 次查询是设计预期，本次调查只读取源码、冻结 IR、日志和历史重放数据，未执行候选实现或新性能测试。

[fix]: result-h5-e5-fix.md
[diag]: result-h5-e5-diagnose.md
[anchor]: result-anchor-scan-measure.md
[pmp]: ../../sail-riscv/model/pmp/pmp_control.sail#L99
[config]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/store/B/scenario.toml#L51
[init]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/init.rs#L66
[h5]: ../../.worktree/isla-h5-e5-fix-20261128/test/path-merge/scenarios/H5-split-store-loop.sail#L24
[hir]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-final/H5-split-store-loop/model.ir#L107
[hirupdate]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-final/H5-split-store-loop/model.ir#L244
[pirhead]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/store/B/rv64d.ir#L29215
[pirmatch]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/store/B/rv64d.ir#L29258
[vmem]: ../../sail-riscv/model/sys/vmem_utils.sail#L226
[replays]: ../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-replays.csv
[run]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor.rs#L2748
[dedup]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/dedup.rs#L48
[feasible]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L305
[sides]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L586
[fold]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge/loop_fold.rs#L4
[suspend]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L779
[loop]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L1979
[cfg]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/ir/regions.rs#L590
[admit]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/ir/regions.rs#L732
[integer]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/primop.rs#L583
[arm]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_engine.rs#L26
[exit]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L989
[short]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/comparison.json
[probe]: ../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/H5-split-store-loop/B64-long/recursive.stderr
[alog]: ../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/a-probe.log
[fbool]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/finite_domain.rs#L483
[operands]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/ir/regions.rs#L507
[guard]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/transaction.rs#L380
[armtx]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/region_merge.rs#L2250
[domain]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/finite_domain.rs#L603
[cache]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/finite_domain/prefix_index.rs#L480
[scan]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/finite_domain.rs#L624
[btest]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/executor/tests/region_loop_merge_tests.rs#L30
[project]: ../../.worktree/isla-h5-e5-fix-20261128/isla-lib/src/smt/finite_domain.rs#L876
