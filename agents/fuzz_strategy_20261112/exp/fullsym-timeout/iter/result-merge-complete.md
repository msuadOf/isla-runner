# Path Merge 实施与复审记录

## 第二次复审修复，私有分支 0fd5e0fc

**第二次复审的两个反例已修复。** 16 个输入在关闭合并、递归、平铺时均各自得到唯一的预期终态，零编码退出回调均为 2 次。I8 的普通 fork 上限设为 100 万后，递归和平铺均与不限额时得到相同的两组输入。三个提交都在 `perf/merge-complete-20261125`，等待合入审查。[复审原例](result-merge-complete-review-2.md) · [本轮证据][fix2-ev]

**零编码公告。** 输入按「进入外臂、first、执行公告、opcode」排列。修改前，`(1,1,1,1)` 在递归和平铺中误报断言失败。现在它正常返回 true，`(1,0,1,1)` 仍然断言失败。带断言的原夹具共 13 个正常输入、1 个失败输入、2 个零编码退出输入。去掉断言后为 14 个正常、2 个退出。回归逐输入把终态守卫与输入求交，同时核对正常返回值和实际退出回调次数。[红测][fix2-red] · [逐输入回归源码][fix2-zero]

`f0fd343e` 修复区域内交回普通执行的侧出口。另测了先完成顶层菱形、随后才执行公告的变体，第一项修改在这个位置仍只有 1 次退出回调。`2f8bed50` 在合并成员之前检查当前指令的后继和调用者返回后的续行。启用零编码退出、且仍能到达指令公告时，保留原成员。两个入口和两种公告后继均已验绿。[顶层变体红测][fix2-outer] · [定向绿测][fix2-target]

**普通限额。** `0fd5e0fc` 对两份原状态和准备发布的合并状态分别检查剩余控制流。对可核验的前向标量计算，按最长路径计算剩余控制流步数和可能的 fork 数，按每个分支点检查已有计数、源码区域和比例策略。三个状态都能证明一直到返回都不会触限时，允许历史不同的成员合并。终态侧出口直接移交已选中的成员，保留该成员的计数和采样历史。

|场景|递归、平铺各自的组数，不限额 → 上限 100 万|上限 0，truncate|
|---|---|---|
|I3|1 → 1，涵盖全部 8 个输入|0 条正常叶，PC 20 截断|
|I7|1 → 1，涵盖两个输入|0 条正常叶，PC 14 截断|
|I8|2 → 2，分组均为 `{00,11}` 和 `{01,10}`|0 条正常叶，PC 17 截断|

对照逐组核对 SMT 守卫，两个限额配置下各组均互斥且覆盖全部输入。修前同一检查在 I8 得到四个单输入组。另一个两次分支的库用例核对了恰好允许两次 fork、每路径和每分支高上限、源码区间两类上限、百分比与延迟、深度、回跳和具体化策略。上限 0 的采样签名和截断位置，以及嵌套分支实际达到上限后的逐输入回调，沿用原回归核验。[修前逐组差异][fix2-limits-red] · [修后各组输入域][fix2-domains]

全库搜索覆盖普通 fork、深度、回跳、PC、证明资源和已删除的区域预算字段。普通 fork 的准入、计数和发布仍走原处理器。PC 限额在指令公告时需要具体 PC。循环仍可保留原始出口到闭合时分组。求解资源和墙钟按实际查询或到时处置。对于跨函数、回跳、隐式操作数重试等尚无剩余用量上界的续行，执行器仍可保留不同历史。这次验证的分组一致性覆盖上表和定向回归，不能外推到任意 IR 上事后观察为未触限的所有路径。[最终源码搜索][fix2-audit]

### 本轮验收

|项目|结果|
|---|---|
|格式和库| `cargo fmt --all -- --check`、`git diff --check 53618b88..HEAD` 通过。`CARGO_PROFILE_RELEASE_DEBUG=0 cargo test --offline --locked --release -p isla-lib --lib -- --skip i128_to_i64 --test-threads=8` 为 1462 通过、25 忽略。补跑三个被过滤项，2 通过，`i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 失败。修前复审二进制同一用例在同一断言失败。全库合计 1464 通过、1 个既有失败、25 忽略。[主库][fix2-lib] · [补跑][fix2-i128] · [修前对照][fix2-i128-red]|
|9 个断言 IR|两类位值及字符串共 9 个变体，逐一运行关闭、递归、平铺。27 组均为 `a=0` 正常返回 true，`a=1` 断言失败，守卫与修前独立复审一致。[27 组守卫][fix2-cli]|
|Sail、I1–I8|B64、B129 三种策略的 474 个启用项通过，D2 的 6 项仍为 TODO。两种位宽的 I1–I8 叶数依次为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2。首轮 I1/B64 的 Sail 编译失败，日志为空，同配置单独复跑三种策略均通过。独立 property 套件两种位宽各 166 通过，原有的 `linearize_slice.unsat`、`source_region_foreach_match.unsat` 各失败一次。[全集首轮][fix2-sail] · [I1 复跑][fix2-i1] · [合计][fix2-checks]|
|MRET|本机 T64，单路径 30 秒、程序外限 45 秒加 10 秒清理。6.86 秒退出 0，Illegal_Instruction 和 Retire_Success 各一条。[原始结果][fix2-mret]|

库回归中，旧的嵌套条件重试夹具硬编码了深度上限 4 时的两次回调。该夹具两个输入均能在限额内完成，取消上限时原本就合为一组。现用普通执行的两个分支作参照，核对带上限和不限额时一组结果的守卫覆盖及返回值等价。单独运行和最终全库均通过。[原断言记录][fix2-depth] · [最终库日志][fix2-lib]

### 同机 STORE、LOAD 的 600 秒对照

公告的后继检查经过读写根共用的状态合并入口，因此重新运行了对照。为单独比较本轮三项提交，旧版使用上次复审冻结的 `53618b88`，新版使用 `0fd5e0fc`。同一 rv64d.ir、同一 clause 的 TOML 逐字节相同，本机 `-T 64`，单路径 3600 秒，整程序 `timeout -k 20s 600s`。每个版本同时跑 STORE 和 LOAD。成功数按实际根结束事件统计。[命令、退出状态和逐根汇总][fix2-window]

|同一窗口指标|STORE 修前 → 修后|LOAD 修前 → 修后|
|---|---|---|
|启动根／成功根|30／29 → 33／30|46／40 → 45／41|
|translateAddrWithPBMT@13 启动／结束|4／4 → 4／4|7／6 → 7／7|
|translateDataAddr@6 启动／结束|3／2 → 4／2|6／3 → 5／3|
|写根或读根启动／成功|1／1 → 2／1|2／0 → 2／0|
|末快照保留终态|0 → 1|0 → 0|
|峰值 RSS，KiB|5,188,900 → 5,309,396|8,784,624 → 8,362,868|
|退出码，监督进程实测秒数|124，603.02 → 124，618.90|124，603.58 → 137，657.41|

四场均无 panic。STORE 新旧两场的 task 276 均完成 `vmem_write_addr@106`，耗时 96.29 → 72.40 秒，@135 准入拒绝均为零。按 task 统计，四场均无第二次进入 `translateAddrWithPBMT@13`。两种 clause 的成功根各多 1 个；共享机负载会影响窗口进度。新版 LOAD 的退出码 137 出现在设有限时强制终止的窗口，记录到监督进程返回时已过 657.41 秒。两个读根均未在窗口内完成，整条指令耗时仍待长窗检验。[STORE 原始日志][fix2-store] · [LOAD 原始日志][fix2-load]

[fix2-ev]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/
[fix2-red]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/red/lib.log
[fix2-zero]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/tests/region_special_policy_tests.rs
[fix2-outer]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/red/outer-announcement.log
[fix2-target]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/targeted2.log
[fix2-limits-red]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/red/limits.log
[fix2-domains]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/limits/domains.json
[fix2-audit]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/limit-audit-final.txt
[fix2-lib]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/final-lib.log
[fix2-i128]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/i128.log
[fix2-i128-red]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/red/i128-baseline.log
[fix2-cli]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/cli/summary.json
[fix2-sail]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/sail/summary.txt
[fix2-i1]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/sail/retry-I1.log
[fix2-checks]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/final-checks.json
[fix2-mret]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/candidate-MRET/raw.log
[fix2-depth]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/lib.log
[fix2-window]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/window-comparison.jsonl
[fix2-store]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/candidate-STORE/raw.log
[fix2-load]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/candidate-LOAD/raw.log

## 此前各版复审记录

**复审结论：暂缓合入。** 最终提交 `53618b88` 通过逐输入回归。600 秒内 STORE 的成功根从 30 降至 27，LOAD 从 31 增至 39。[最终验收](#最终提交-53618b88-的验收) · [复审逐项处置](#独立复审后的修复与验收)

**第一轮收口版本为私有分支 `perf/merge-complete-20261125` 的 `2b4fa7ad`。** STORE 的误拒绝已消除，真正写屏障的夹具保住了外层译址汇合。两小时重入和 LOAD 长根仍未签收。代码已按功能提交；工作树中的 `artifacts/` 是单独保留的复现产物。[当前审查清单](result-merge-complete-list.md)

## 收口验证

|项目|最终结果与证据（artifacts 目录相对于指定工作树）|
|---|---|
|release 库与格式|本机 `CARGO_PROFILE_RELEASE_DEBUG=0 cargo test --release -p isla-lib --lib -- --skip i128_to_i64 --test-threads=8` 为 1443 通过、0 失败、25 忽略、3 被过滤。isla 包 303 通过。临时使用同一 IR 夹具。cargo fmt 和提交区间 diff 检查通过。见 `frozen-lib.log`、`frozen-isla.log`。|
|区域臂、访问迹及写屏障|区域臂用例包含在上述 release 全库。真实屏障夹具分别校验守卫、写地址、值及次数。普通路径要翻译 2 次，本地递归和平铺均为 1 次。回调观察操作数表示、严格模式下重复寄存器写的反例亦通过。见 `green-store-side-exit-admission.log`、`final-ordered-access-cache.log`。|
|Sail、property、MRET|两种位宽、三种模式共 474 项通过，6 项原有 TODO。I7/I8 为 2/1/1 和 4/2/2。独立 property 套件 332 通过，原有 linearize_slice.unsat、source_region_foreach_match.unsat 在两位宽仍失败。MRET 退出 0，产生 Illegal_Instruction 和 Retire_Success 两条路径。见 `final-release-regression/summary.txt`、`closeout-mret/`。|
|退出 101 的复核|首轮间接别名红测因并行修改出现 Rust 重复方法等编译错误，未跑到断言。随后 `red-store-argument-alias-2.log` 确认真实断言失败：允许把通过入参引用间接改写的布尔槽当作不变量。修正为遇间接写撤销证明，release 已绿。集成期间主动保留所有循环原臂的试作也引发已有前沿／历史断言失败，已撤回；深度全截断时的额外 Run::Dead 回调已修复。上述错误与 600 秒监督退出分别记账。|

### 本机 600 秒短测

同一 IR，T64，单路径 `--timeout 3600s`，整场由 `timeout -k 20s 600s` 监督。STORE 三个候选使用和追加前逐字节相同的 TOML。按 JSON 根的 origin、task 和启动／结束统计，不计调用栈中出现的函数名。

|STORE 实际运行|全部成功根|@135 准入拒绝|task 273 翻译启动／结束／额外启动|退出|
|---|---:|---:|---|---:|
|追加前 final-STORE|29|2|1／1／0|124|
|实参特化 store-argument-600|32|0|1／1／0|124|
|含事务化和侧出口 store-localized-600|31|0|1／1／0|124|
|收口 closeout-STORE|27|0|1／0／0|137|

收口 STORE 有一个 `vmem_write_addr@106` 根成功。task 274–276 的翻译各启动、结束一次。到 620.56 秒时进程退出 137，末快照 resident_paths=0，峰值 4,989,764 KiB，日志无 panic。最终 LOAD 有 47 个成功根、1 个部分前缀、末快照 resident_paths=1，602.10 秒退出 124，峰值 10,253,600 KiB。追加前 LOAD 为 46 个成功根、2 个部分前缀、末快照 3。共享节点负载会影响窗口进度；特别是收口 STORE 的成功根和已完成翻译均减少，**整场不退步未签收**。没有从 600 秒观察外推两小时重入或最长查询改善。见 `closeout-roots.jsonl`、`closeout-{LOAD,STORE}/{command.json,exit.json,raw.log}`。

### 私有提交

按时间排序为 `0aab0113` STORE 准入和新鲜符号、`0c76a596` 延后义务归属、`f34a1485` 事务读迹投影、`93742ae3` 循环共享 let、`9f5590e2` 读写偏序及缓存边界、`eb4191da` 波前和正常延续分析、`b7bd4493` 移除预算及闭合前沿规划、`5da027bd` 写屏障和终止的逐臂交付、`2b4fa7ad` 顶层纯续行与 I8。提交基线为 `e900dacf`。

后续优先验证长窗 STORE 的翻译重入与 243:9 查询；LOAD 单独测 finish_arrivals 的有限域重写。四成员循环早折、通用采样／中断、已发布任务重分组及多成员断言的剩余原因和复现见[收口清单](result-merge-complete-list.md)。下方阶段性记录按当时源码保留。

## 第二轮长跑的热点裁决

第二轮复核了两个不同的 STORE 成本。七次 `@106` 和两次 `@218` 的根准入仍在 `@135` 被拒，普通路径随后继续。耗时最大的已返回查询在另一处 `sys/vmem_utils.sail:243:9`，14 次 CheckSatAssuming 的线程累计为 25,195.03 秒，最长 6,925.64 秒。两小时结果来自 `4a98d3ce`；短测候选消除 @135 拒绝，只能作为准入项的验收证据。该站点是否随重入减少而缩短，仍需独立查询数据。[第二轮 STORE](result-long-1125b.md#store)

LOAD 的五个在途长根最后均报在 `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`。6600 秒时四个执行线程正在 Rewrites::narrow 里做原生化简，另一个正在做子图代入。由此将汇合时的有限域重写列为 LOAD 的首要缺口。第二轮已经包含增量重写改动，五个根仍未完成，整场未写出 LOAD 缓存。最后一份阶段快照与采样时刻有距离，现有证据不足以归因于单次 JoinPlan 搜索或最后收尾的具体指令。[第二轮 LOAD](result-long-1125b.md#load)

## 追加前的实施范围

|清单项|工作树状态和证明范围|
|---|---|
|A 预算|移除区域步数、最大嵌套深度、共享片段额度的扣费和准入，旧字段取正值和 -1 均应被拒绝。操作系统内存、路径墙钟、执行器普通 fork 采样／截断及并行调度的参数仍各自生效。CLI 文档已修改。|
|B、C 内层恢复|无显式限额的 Adaptive 父区域可以从完整 Jump 接收内层 off、结构拒绝以及有互补守卫的操作数拆分。查询失败保留原处置；检查中断时读取错误载荷。已恢复 491 行前缀认证、错误缓冲和指令重试测试。逐臂侧出口、真实采样／截断、延后断言的局部认证未完成。|
|D 出口规划、Carbon 1|规划器允许两边均为合成组，按成员数、最早成员去掉无关合并顺序的重复枚举。在严格模式，若同一局部槽的所有输入都是具体构造子，同一标签只有具体字符串载荷，则该标签不同字符串数是组数下界。已有可行方案达到下界即可停止搜索。其余输入仍走实际帧的二叉合并。不能从仅含变量的帧骨架推出普遍可交换性。|
|Carbon 2、3、4、5、7、8、9、10|RPO 同 PC 调度、统一 SideExitSink、正常后支配点、虚拟根和终态重分组、逐臂义务、事件偏序、循环原始到达项重规划及完整运行时证书尚未交付。已实证 I8 的局部最优不能覆盖接续的 Task。闭合的有限前沿仍可改进，理论不可判定性不排除这些改法。|
|Carbon 6，I7|对于到达同一条局部字符串常量覆盖赋值的帧，复用已有的带守卫值表示保存两边旧值，随后的赋值将其覆盖。范围限于该可直接证明的消费方式；不同值的其他严格消费者沿用原规则。|

## 触及外部契约的位置

1. `region_merge_f2_force_and_adaptive_errors` 在 Force 遇到断言失败时要求进程退出 86，并显式断言 collector 不会收到结果。独立运行该断言夹具实际退出 86，`SymbolicAssertion=1`，fork 为 0。改为让错误臂和兄弟臂继续向 collector 交付会改变退出码或回调。此处保持原行为。见 `artifacts/contract-force.log`。
2. 已经发生的 collector 调用不可撤回。`start_single_with_timeout` 在取下一个 Task 之前调用用户提供的回调。若调用者在回调里向文件追加记录，后续合并无法消去外界已经看到的记录。对尚未调用 collector 的任务，可以缓冲、按共同符号前缀重命名私有符号、认证后再分组。该内部方案仍有实现空间。
3. `src/isarch/samples.rs` 根据旧有 `partial_commit_prefix` 决定是否从主迹补录访存守卫。保留原投影和已有配置。无条件打开或删除该选择会改变导出样本。原生 `on_unknown=dead` 也有实际的计数差异。无条件保留两臂的试验要求丢弃为 0，实际为 1。见 `artifacts/red-native_query_failures_keep.log`。

## 第一版候选的证据

以下数字早于二叉规划、构造子载荷下界与 I7 改动。

|验证|结果|
|---|---|
|isla-lib debug，过滤 i128_to_i64|1,417 通过，0 失败，25 忽略，3 被过滤。见 `artifacts/dev-all2.log`。第一轮 release 运行被终止，不计通过。|
|Sail I1–I6，B64，普通／递归／平铺|3/2/2、5/2/2、4/2/2、4/3/3、3/2/2、2/1/1。B129 的部分场景在 30 秒外限内未结束。|
|I7–I9，B64，recursive|本树第一版分别有 2、4、2 条正常叶，I9 另报告未完成路径。对目标叶数的退出码为 2、2、3。`artifacts/I7-before.log` 至 `I9-before.log`。|
|MRET|程序退出 0，得到 2 条。程序单路径 30 秒、外限 45 秒。|
|本机 LOAD，-T 64，600 秒窗口、620 秒硬外限|基线→第一版成功根 47→44；快照保留终态 1→0；UnknownDeferredMode 2→2、RetryOperand 4→2。|
|本机 STORE，同参数|成功根 30→27；快照保留终态 3→0；StateEffect 3→1。两条基线退出 124，两条第一版候选退出 137。共享机负载会影响运行速度；这组数未达到不退步验收。|

## 复审仍开放的有限反例

循环 `append_loop_exit` 只试最后一组，后续 `Separate` 还会拼接早先出口。A/B/A 以及提前选择搭档的反例需要保留原始成员至前沿闭合。内层只读 R1 或 R2，外层另一臂读 R2→R1 时，已线性化的内层记录可能制造顺序冲突。两者均未对外发布。按组交付时还需要区分汇总域可满足与每组输入域可满足。只有给定表示、原始成员完整、守卫可达并互斥、审批与构造一致，二叉搜索穷尽后才有该前沿的最小性保证。


## 最终候选的复验

|项目|命令、实测及证据|
|---|---|
|出口规划与下界|四成员反例已从两组修至一组；左右子树均允许是合成节点。五成员构造子红测有 1,587 次尝试，优化后 4 次。最终独立 release 测量 n=10 有 9 次、70 μs，n=64 有 63 次、457 μs，均为两组；10 项在先前独立运行中也测到 674 μs。这里计数的是 `Planner::fold`。Carbon 的 19 次、1.38 ms 是其原型数据。硬墙钟与远程取消可中止搜索，临时符号只在构造批准方案时发布。见 `artifacts/red-composite.log`、`red-constructor-release.log`、`final-constructor.log`、`green-join-release.log`、`final-release-fixed.log`。|
|库回归|本机 `CARGO_PROFILE_RELEASE_DEBUG=0 cargo test -p isla-lib --release --lib -- --skip i128_to_i64 --test-threads=8`，1,420 通过、0 失败、25 忽略、3 被过滤。第一次复验发现 6 个用例的布尔守卫被当成有限表达式去推导类型、1 个诊断用例重复计数。修正为按分支已知布尔类型登记守卫，双成员反向试合只计同一次诊断，7 项全部验绿。独立运行 `region_arm_` 测试 34 通过、1 忽略。`cargo fmt --all -- --check` 和 `git diff --check` 通过。|
|isla 包|用同一 `rv64d.ir` 临时提供根目录夹具后，`cargo test -p isla --release --lib -- --skip i128_to_i64 --test-threads=8`，303 通过、0 失败。首次测试有 7 项缺 IR，已在复验后移除临时链接。见 `artifacts/final-isla-with-ir.log`。|
|Sail 场景|既有场景与新增 I7 共 79 个场景编号，B64／B129，普通、递归、平铺三种模式。逐输入观测 468 项通过，已有 TODO 场景 D2 的 6 项未运行。首轮新编译时 5 个 B64 场景失败，原配置复跑 15 项全通过。I1–I6 两种位宽均得到前表叶数。I7 两种位宽均为 2/1/1，返回值和寄存器逐输入通过。见 `artifacts/final-scenes-*.log`、`rechecked-scenes.log`、`final-I7.log`。|
|Carbon I8、I9|最终 B64 实跑 I8 普通／递归／平铺均为 4，合并目标 2 尚未达到。I9 普通／递归／平铺有 4/2/2 条正常叶，均以 3 退出；目标 1 条正常叶加 1 条退出叶尚未达成。见 `artifacts/final-I8-*.log`、`final-I9-*.log`。|
|Isla property 与 MRET|运行 `ruby test/run_tests.rb --property-bin-dir target/release`，此前已有记录的 `linearize_slice.unsat`、`source_region_foreach_match.unsat` 在 B64／B129 仍失败。整套不能标通过。MRET 用同一模型、`-T 64`、单路径 30 秒、外限 45 秒，退出 0、产出 2 条。见 `artifacts/final-isla-suite.log`、`final-mret/`。|

### 最终 600 秒窗口

本机 B-retry、同一 rv64d.ir、同一 `-T 64`。命令的 `--timeout 3600s` 是单路径限时；两组采用相同的 `timeout -k 20s 600s` 来截取整个程序的窗口。候选只从基线配置中移除已删除的预算字段。以下“保留终态”是末份内存快照的 `resident_paths`，每列使用同一统计口径。命令、环境、配置、完整日志及退出记录见 `artifacts/{baseline,final}-{LOAD,STORE}/`。

|指标|LOAD 基线→最终|STORE 基线→最终|
|---|---:|---:|
|成功根，根结束日志的 success|47→46|30→29|
|部分前缀提交的根|1→2|0→0|
|拒绝的根|0→0|3→2，均为 StateEffect|
|保留终态|1→3|3→1|
|路径记账 finished 段|281→282|279→277|
|进程退出码|124→124|124→124|
|峰值 RSS，KiB|10,679,124→10,772,100|6,414,512→5,295,828|

LOAD 的 RetryOperand 在最后可用的累计诊断中均为 4，UnknownDeferredMode 的已认证前缀候选事件为 1→2。STORE 的 StateEffect 拒绝根为 3→2。两场最终日志均未出现 Rust panic。两场实测都少 1 个成功根，且 STORE 的保留终态少 2 条。共享机负载会造成波动；本次数据不足以签收“不退步”。两场都是时间窗口采样，未生成完整 DAG。

### 追加前的交付决定

当前工作树保留代码和复现实验，未提交或合入。按“若某点要改契约，停下写进清单”记录 Force 的进程退出和已调用的公共 collector 两个停点。若保持现行契约，可继续覆盖 Adaptive 域以及尚未调用 collector 的任务；若要统一所有模式并改变已发布结果的可观察次数，则需先定义 Force 退出与外部回调的批量提交语义。I8、I9、偏序及循环前沿仍是未完成的内部工作，不能用这两个契约边界证明它们已经最优。

## STORE 热点复核与实参特化候选对照

冻结 IR 的普通 STORE 向 `vmem_write` 传 false，包装函数原样转发给 `vmem_write_addr` 的 `zres`。从 PC 106、218 分别遍历原始函数的控制流，所有其他条件保留两条边，只固定 `zres=false`。两次都可到达 217 个 PC，都不能到达 135；固定为 true 时两次都可达 135，未知时也都保留 135。工作树中的 `artifacts/check-store-ir-cfg.py` 和 `store-cfg-check.jsonl` 可复现。这个结果覆盖两小时日志中五条拒绝的全部入口位置。普通 STORE 仍照常执行后面的实际写操作。

实参裁剪只在 Adaptive 准入发现效应拒绝时运行。它只读当前帧已经具体化的布尔形参，排除在函数中被取地址或在区域内可能被任何指令重赋值的槽。未获得证明的分支保留双向。通用结构缓存继续使用；具体实参不复用未特化的效应拒绝，依赖本次实参的拒绝也不进入通用负缓存。红测用同一函数和同一缓存先后输入 true、符号值、false，再重复两个具体值；基线在第一次 false 时仍拒绝。候选四项相关库测试通过，含重赋值、取地址和负缓存污染的检查。`artifacts/red-store-callsite-admission.log`、`store-argument-green-2.log`。

|实测，整程序 600 秒窗口|追加前 final-STORE|实参特化 store-argument-600|
|---|---:|---:|
|在 @135 以 StateEffect 拒绝的根|2|0|
|task 273 的 translateAddrWithPBMT@13 启动／结束／额外进入|1／1／0|1／1／0|
|task 274、275、276，各自启动／结束／额外进入|各 1／1／0|各 1／1／0|
|成功／拒绝的全部已结束根|29／2|32／0|
|进程退出码，峰值 RSS（KiB）|124，5,295,828|124，5,518,696|

实参特化候选启动了四个 `vmem_write_addr@106` 根，窗口内一个成功，另三个仍在途。两个窗口均无 Rust panic。两小时历史窗口中 task 273 共进四次，在 600 秒内只进一次；新旧短测在这一指标上打平。三次后续翻译时段重叠，累计 5502.37 秒是三个根墙钟之和，尚无整指令节省相应时长的证据。完整命令、冻结二进制、退出状态和按 JSON 根事件统计的结果见工作树 `artifacts/store-argument-600/`；对照脚本为 `artifacts/count-store-roots.py`。

## 独立复审后的修复与验收

本轮以[最终提交 53618b88 的验收](#最终提交-53618b88-的验收)为准。

复审暂缓合入的起点是 `perf/merge-complete-20261125@2b4fa7ad`。下表记录本轮重新取得的对照，各项修复以本节后续的候选提交和实测为准。[独立复审](result-merge-complete-review.md)

|对照|本轮观测|
|---|---|
|悲观断言 CLI|使用复审中的一位输入 IR，对每个终态导出的 SMT 守卫分别加入 `a=0`、`a=1`。普通模式下，前者正常返回 true、后者断言失败。上一轮留存二进制的递归和平铺都只有一个错误终态，两个输入均可达。三次退出码均为零。工作树证据为 `artifacts/review-fix-cli/{repro.ir,verified-before/summary.json}`。|
|STORE 基线|从本轮开始时的 `isarch@0cf0ad42` 归档源码重建，本机 T64，单路径 3600 秒、全程序 600 秒发 TERM，620 秒硬外限。成功根 30，拒绝 3，三次均为 `vmem_write_addr@106` 进入时在 @135 报 StateEffect。四个译址任务各进入并结束一次，其中包括 task 273。退出 137，峰值 RSS 4,565,996 KiB。|
|LOAD 基线|同一基线、同一窗口。成功根 31，拒绝 0，五个译址任务各进入并结束一次。退出 137，峰值 RSS 5,475,540 KiB。两场均未发现 panic。源码、命令、日志和逐根记录在工作树 `artifacts/frozen-head-ab/`。|

本次性能基线已包含入口拆分、向量和有限域重写等较晚的 isarch 提交，而候选按简报保留在 `e900dacf` 派生的私有分支。跨版本比较同时核对函数和 PC，同一版本内按 task 计算首次以外的额外进入。[上一轮窗口逐根对账](result-merge-complete-review.md#store-的-27-个根退出-137-和既有-property-失败)

### 两小时内的阶段结论

**暂缓合入。** 私有分支已提交四项修复。顶层断言和不透明写的三个反例在单项 release 验证中转绿，四个循环出口恢复为两组，结构拒绝在原 PC 重试后从三条叶回到一条。六个无回跳菱形配置回跳上限 1，公共运算次数从 126 降为 6，叶数和逐输入返回值保持一致。提交分别为 `1c8f1d1e`、`e4b65533`、`53d0810d`、`df31ef99`。四成员两组的证明只覆盖本次闭合出口。[定向红绿证据](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-integration/)

中间版本全库跑出 1442 项通过、13 项失败、25 项忽略，另过滤 3 项。其中有正在修的侧出口和限额反例，也有严格写迹启用后需要逐输入核对的旧用例。实际写后还有读的情况暂时按原成员分组。新构建候选的最终全库、Sail、MRET 和 600 秒窗口仍在本轮验收范围内。此处只记录两小时内已跑出的数据。

### 逐输入语义与证明范围

|复审项|复验与边界|
|---|---|
|顶层续行的两种消费者|直接悲观断言和返回调用者再断言，现都将正常输入和错误输入分开。不透明写回调在普通执行器里收到各臂的具体地址，避免了两个本应返回 true 的输入一起返回 false。只有栈底、无环且所有后继的操作数类型和访问顺序通过检查时才提前汇合。经 `91358b15` 的首次寄存器写修正，I1–I8 两位宽 48 项通过，I3 与 I8 分别为 4/1/1、4/2/2。若 ITE 新增一次原生布尔证明查询且 Z3 在这次查询失败，旧程序与候选的查询次数和失败处置仍可能不同。这一开放范围单列。|
|严格模式的写迹|提交 `9f2c9efc` 保存每次写的字段和原值。有其它可观察操作时在原位置记录，允许延后发布时只对寄存器、字段、次数逐项都相同的序列合并值。旧程序给只写 b 的输入补发 a、c，且曾漏掉一次重复写。逐输入回归和缓存往返均通过；单独叠加本提交的 release 库为 1443/0。两臂各自先写 R 再读同一 T，当前仍可能留两组，统一的条件写再读在理论上只需一组，不能据此承诺全局叶数最少。|
|循环四出口|提交 `e4b65533` 为不能证明都兼容的出口保存原始到达和逻辑臂。闭合时得到 {0,3}、{1,2}，任一实际冲突边给出两组下界。原常量前沿、共享历史和 RAM 写迹在 45 个循环相关回归中通过。对不满足早折条件的循环，保存的成员数可随轮数增长。|
|结构不支持|提交 `53d0810d` 在被调函数的具体值消费者遇回边时，使用已求值的完整操作数和父臂守卫，从原 PC 重试。该夹具两种组织方式均由 3 叶降为 1 叶，逐输入等价。|
|硬限制与已发布终态|原生进程中断、Force 退出和已经调用的公开 collector 均保留原契约。当前实际到达项的最少组证明不能推出未来所有可达任务的全局最少叶数。|

### 普通限额、错误与分支移交

- **限额。** `efcc3c8d` 在原 Jump 先执行普通分叉判定，为各臂保存真实计数和方向签名。区域内部为交付生成的分流事件使用独立编号。百万 fork 上限与内层 Off 的夹具仍由三条正常路径合成一组；零额度截断、实际采样、路径计数和百分比混用，均逐输入核过错误位置、守卫和签名。可证明没有后续策略消费的普通标量终态允许保留代表签名，实际采样或截断的成员保持分开。回跳上限触发具体化、缺少完整候选集的具体化重试仍使用原处理器。
- **未判定。** `78edce1d` 修复具体值选择在可达性检查返回 unknown 时的处置。原程序会按配置丢弃或终止当前操作，旧合并却把未判定的一侧当成不可达并继续另一侧。10 项消费者回归通过。有限域边界未经认证时不据此排除输入。
- **错误样本。** `d9f60f47` 在本地及远端冻结错误时，保留此前侧出口的访存守卫，然后按绝对访存序号追加本事务后缀。经 PathData 与 TracePlan 往返，在四组读守卫输入上分别验证先前和后续的读取是否应出现。
- **全部侧出口。** `56c5704b` 将没有剩余正常前沿的根在调度器内消费，把未分配的工作份额交给最后一个实际任务。两次独立写仍执行两次，公共 collector 收到两个终态，工作份额合计 1。原本真实的 Dead、深度截断及远端错误各保留既有处置。

- **不透明读取。** `1e1133c9` 在有不透明读取处理器且后续能到达读指令时，保留各臂的原始操作数和路径私有内存。读由普通任务执行，正常兄弟仍可汇合。八组输入校验地址、结果、读取次数和守卫；检查回调内部状态的旧夹具分别观察到一读和两读。
- **模型中断、零指令和普通根断言。** `4468917b` 在实际触发域交给普通处理器执行一次 reset 或指令公告。零指令夹具得到两组正常输入和一个退出，只有实际公告的非零输入有 Instr 事件。普通根汇合后同一基本块的悲观断言也保留原成员；非恒真的断言不能把另一个本应成功的输入交付为错误。

### 冻结提交 261ee61f 的验收

同一私有分支的完整提交为 `261ee61ff45cecdea2a41447e05f8363d9653b1b`。从 Git 归档重新构建。Cargo 格式检查通过，release 库 1459 通过、0 失败、25 忽略，按约定过滤 3 项。Sail 两位宽三模式 474 项通过，D2 原有 6 项 TODO。I1–I8 两位宽分别为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2。MRET 用 T64、单路径 30 秒，21.01 秒退出 0，产出 Illegal_Instruction 与 Retire_Success。独立 property 两位宽各 166 通过，`linearize_slice.unsat` 和 `source_region_foreach_match.unsat` 各失败一次，与复审确认的历史结果一致。最小悲观断言 CLI 的三种模式现在均为一条成功和一条错误，输入域分别为 0、1。[库与格式](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-integration/) · [Sail](../../../../../.worktree/isla-merge-complete-20261125/artifacts/frozen-head-ab/candidate-sail/summary.txt) · [CLI 逐输入](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-cli/verified-after/summary.json)

|600 秒指标|STORE 基线 → 261ee61f|LOAD 基线 → 261ee61f|
|---|---:|---:|
|启动根|33 → 26|34 → 40|
|成功根|30 → 25|31 → 33|
|译址 @13 首次进入／完成|4/4 → 4/3|5/5 → 7/2|
|同一 task 的额外译址启动|0 → 0|0 → 0|
|窗内写入根 `vmem_write_addr` 的入口／@135 拒绝|3/3 → 0/0|不适用|
|末次快照 resident_paths|0 → 0|0 → 0|
|峰值 RSS（KiB）|4,565,996 → 4,472,332|5,475,540 → 8,012,896|
|退出码|137 → 137|137 → 137|

STORE 实际少五次成功结束，其中 `translateAddrWithPBMT@13` 少一次，`translateDataAddr@6` 少四次。候选的 task 273 进入并完成一次译址。基线四个 @13 成功根各记录 230,725 步和 1 次查询；候选的三个各记录 233,525 步和 326 次查询，与上一轮 closeout 的三个已结束翻译根步数、查询数相同。这两条分支包含不同版本的求解器优化。此窗口尚未运行到写入根，无法用零拒绝证明热点已经实跑。LOAD 总数虽多两次成功结束，译址完成数实际减少，读根也未启动。两个硬外限均与 137 相符，日志无 panic，均未产出完整 DAG。**本次未达到 STORE 成功根不减少的验收目标。** [同机逐根记录与命令](../../../../../.worktree/isla-merge-complete-20261125/artifacts/frozen-head-ab/all-summary.jsonl)

### 最后一次回调复核

`261ee61f` 的初轮全套通过以后，新增反例在同时开启 `partial_commit_prefix` 与 `partial_commit_control` 时观测到两次普通复位被压成一次。侧出口已拒绝交付合并成员，旧的前缀交付仍能接手这个成员。最后一项修改在前缀拒绝原因处排除 `Interrupt`、`ZeroInstruction` 两类。独立红测先复现 2→1，修复后 16 个输入的正常结果与覆盖逐个一致，原回调执行两次；四项定向测试通过。[红测](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-integration/pm-special-partial-control-final-red.log) · [绿测](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-integration/pm-special-partial-control-final-green.log)

### 最终提交 53618b88 的验收

**暂缓合入。** 复审给出的正常输入丢失、写迹增写、侧出口丢守卫或多回调、普通限额绕过及四出口错分组反例均有回归覆盖。STORE 真实写根已通过原先在 @135 拒绝它的准入检查。窗口内仍少三个成功根，全部来自四个已启动的 `translateDataAddr@6` 只有一个完成。LOAD 多八个成功根，两个实际读根仍在执行。整场性能尚未签收。

复审起点为 `2b4fa7ad`，其后 17 个提交均在私有分支 `perf/merge-complete-20261125`。最终代码、格式检查、库测试和三种可执行程序均取自提交 `53618b8888c6dc9896a8d11ccc01e6649a770f49` 的 Git 归档。真实窗口沿用本轮开始时固定的 isarch 基线 `0cf0ad42b25a85f338cc73d123464bf143b33d27`。验收期间 isarch 已前移至 `8a78be14`，表中基线数据均属于 `0cf0ad42`。两小时内先给出了阶段结论，最终提交与验收用时超过两小时，其中包括补查部分前缀模式的回调缺陷和等待磁盘写入。

|正确性验收|最终提交实测|
|---|---|
|格式、release 库|运行 `cargo fmt --all -- --check` 和 `cargo test --offline --locked --release -p isla-lib --lib -- --skip i128_to_i64 --test-threads=8`。1460 通过、0 失败、25 忽略、3 按约定过滤。提交区间 `git diff --check` 通过。[库日志](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/final-lib.log)|
|复审的最小断言 IR|关闭合并、递归、平铺均只在 `a=0` 正常返回 true，只在 `a=1` 给出断言失败。每种模式各有一条正常终态和一条错误终态。[逐输入结果](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/assertion-cli/summary.json)|
|Sail 全场景及 property|B64、B129 各跑三种模式，共 474 项通过，D2 的 6 项仍为 TODO。I1–I8 在两个位宽上的普通／递归／平铺叶数依次为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2。独立 property 两种位宽各 166 通过，各有两个已确认的既有失败 `linearize_slice.unsat`、`source_region_foreach_match.unsat`。[套件汇总](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/candidate-sail/summary.txt)|
|MRET|本机 T64，单路径 30 秒，整程序 45 秒发 TERM。首跑最后记录到寄存器初始化，45.02 秒退出 124。用同一二进制、模型和原命令另目录复跑，24.06 秒退出 0，得到 Illegal_Instruction 和 Retire_Success 各一条。[首次](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/candidate-MRET/exit.json) · [复跑](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/candidate-MRET-retry/raw.log)|

本机 `-T 64`，同一 rv64d.ir，单路径 3600 秒，整程序 600 秒发 TERM，620 秒硬外限。成功数按根结束事件统计。共享机负载会影响窗口进度。

|600 秒指标|STORE 基线 → 最终|LOAD 基线 → 最终|
|---|---:|---:|
|启动根／结束根|33/33 → 31/27|34/31 → 43/39|
|成功根／拒绝根|30/3 → 27/0|31/0 → 39/0|
|译址 `translateAddrWithPBMT@13` 启动／结束|4/4 → 4/4|5/5 → 7/6|
|同一 task 的额外译址启动（合计）|0 → 0|0 → 0|
|写根或读根启动／成功结束|3/0 → 1/0|3/0 → 2/0|
|末次快照 resident_paths|0 → 0|0 → 0|
|峰值 RSS（KiB）|4,565,996 → 4,625,696|5,475,540 → 8,199,916|
|整程序退出码|137 → 124|137 → 124|

- **STORE。** 基线的三个写根均在 @135 以 StateEffect 拒绝。最终提交中 task 276 的 `vmem_write_addr@106` 在 517.43 秒进入执行，550.16 秒结束执行阶段并开始认证延后义务，截窗时未记录根结束。这次有一个真实写根通过准入，观察到零次目标拒绝。最终与基线的 task 273 均只进入译址一次并完成，task 274–276 也各如此。600 秒没有覆盖历史长跑里 4511 秒以后才出现的三次额外进入，也没有验证 `sys/vmem_utils.sail:243:9` 的最长查询改善。[基线](../../../../../.worktree/isla-merge-complete-20261125/artifacts/frozen-head-ab/baseline-STORE/) · [最终 STORE](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/candidate-STORE/)
- **LOAD。** 两个 `vmem_read_addr@149` 的执行均已开始，窗口内均无根结束记录。历史五个长根在 `MemoryOpResult_drop_meta` 的 `finish_arrivals` 内消耗的重写时间仍待同阶段验证。两个候选的 124 与 600 秒外限相符；四场日志均未见 panic，均无完整 DAG。[最终 LOAD](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/candidate-LOAD/) · [四场逐根统计](../../../../../.worktree/isla-merge-complete-20261125/artifacts/review-fix-final-ab/all-summary.jsonl)

**剩余范围。** 上述真实窗口之外，普通回跳触发的完整具体化、缺少完整候选集的重试、原生求解器失败与进程中断仍受原处理策略约束。有写再读的严格有序迹可保留多组。最少组数的证明只覆盖表示固定、原始成员完整且闭合的当前前沿；已触发的公共 collector 和 Force 的退出语义属于外部契约。两小时 STORE 重入、243:9 查询时间、LOAD 长根重写和跨已发布任务的全局最小性均列为后续。[逐项清单](result-merge-complete-list.md)

**写屏障夹具的计数口径修订。** 第一轮收口表曾将“翻译 2→1”写为普通执行对照。复审核对红测后确认，2 次发生在旧合并回滚重放，关闭合并本来只译址 1 次。新合并消除了这次重放。关闭合并与新合并的写执行次数为 2→1，逐输入写域、地址和值相同。[复审中的夹具对账](result-merge-complete-review.md#收口表其余项目逐项核对)

## 2026-11-26 并入 isarch 后的复验（私有分支 1dfb98fc）

**语义回归通过，STORE 性能未签收。** 在 `perf/merge-complete-20261125` 上合并了 PM 的 `0fd5e0fc` 和主线的 `c06bd9a4`，后者也是根仓 `0a689887` 固定的 Isla 版本。与这版主线同机、同配置各跑 600 秒，STORE 成功根 51 → 31，LOAD 为 33 → 33。STORE 的 5 次写根准入拒绝消失，候选完成了一个写根，但窗口内保留的终态也从 5 条降到 0 条。本次交付止于私有分支。[逐场命令与根统计][pm-rebase-windows]

### 600 秒窗口

|负载与版本|启动根|成功根|拒绝根／部分前缀|窗内读写根启动／成功|末快照保留终态|进程退出码／监督耗时|
|---|---:|---:|---:|---:|---:|---:|
|STORE 基线|56|51|5／0|5／0|5|137／620.47 秒|
|STORE 合并后|33|31|0／0|3／1|0|124／605.42 秒|
|LOAD 基线|37|33|0／2|4／2|2|137／620.67 秒|
|LOAD 合并后|36|33|0／1|4／2|1|137／620.43 秒|

STORE 两版各完成 4 个 `translateAddrWithPBMT` 根和 4 个 `translateDataAddr` 根。基线的写根有 5 次在 `vmem_write_addr@135` 因 `StateEffect` 被拒，随后记录到 `pmpCheck`、`pmpMatchAddr`、`pmpReadAddrReg` 等独立成功根；候选完成了一个 `vmem_write_addr@106`，另两个写根仍在途。两版记录根的粒度有差异，STORE 少 20 个成功根（39.2%）仍是本窗口的实测结果。LOAD 两版的两个已完成读根及各五个两类译址根数相同。每个版本与负载组合只跑一次，共享机负载会影响进度，整条指令的完成耗时仍未验证。[按函数和结果计数][pm-rebase-roots]

四项均经 scheduler 派到 `public-Super-Server`，使用 `-T 64`、上轮同一份冻结 IR 和各 clause 原 TOML。为对齐上轮，保留单路径 3600 秒、整程序 `timeout -k 20s 600s`，scheduler 外限 680 秒。按独立根结束事件的 `success` 计数；拒绝、部分前缀和在途根分别记录。四项监督任务均已确认结束，四份程序日志均未发现 panic。[scheduler 记录][pm-rebase-sched] · [输入、命令与退出记录][pm-rebase-windows]

### 冲突取舍与语义验收

- PM 保留内层失败后的局部回滚、闭合出口的最少分组、逐臂守卫、侧出口回调和普通分叉限额。共享 LOAD 入口同步移除了对已删除区域片段上限的引用，继续检查普通控制流限额和样例配额。
- 错误叶先用主线的守卫判定排除已知不可达臂，冻结时追加 PM 的访存守卫；向量叠加写可延至错误叶实际交付。有序寄存器事件在记录时展开对外可观察的值，并保留字段、写序和每次写入。
- 整场停止经过区域执行、续行和出口认证入口，返回停止原因。已经把工作份额全部交给侧出口的父任务不会再触发 collector。区域明细沿用主线的停止检查。两个分支新增的配置和 SMT 回归均保留。

|项目|合并提交的实测结果|
|---|---|
|格式与库|执行 `cargo fmt --all` 并通过格式检查。两个父提交至合并提交的 `git diff --check` 均通过。release 模式运行 `cargo test --offline --locked --release -p isla-lib --lib -- --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check --test-threads=8`，1508 通过、27 忽略，仅过滤指定的 1 项。UW 标签守卫复用、停止时跳过区域明细均通过。另跑共享 LOAD 编码入口的两项测试，2/2 通过。[库日志][pm-rebase-lib] · [入口日志][pm-rebase-entry]|
|Sail 场景全集|81 个场景 × 两种位宽 × 三种策略。480 项通过，D2 的 6 项保留 TODO。首轮 11 个场景与位宽组合在 Sail 编译时失败或到限；原配置单独复跑，33 项全部通过。两位宽的 I1–I8 叶数依次为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2，按关闭、递归、平铺排列。主线另一个 I7 向量场景也是 2/1/1。[最终逐项汇总][pm-rebase-sail] · [编译复跑][pm-rebase-retry]|
|独立 property 套件|B64、B129 各 166 通过。两种位宽均重现上轮记录的 `linearize_slice.unsat` 和 `source_region_foreach_match.unsat` 两项失败。[原始日志][pm-rebase-property]|
|9 个断言 IR × 3 策略|27/27 与复审保存的逐输入结果一致。每组均仅在输入 0 正常返回 true，仅在输入 1 断言失败。[守卫真值表][pm-rebase-cli]|
|MRET|通过 `make -f scripts/run.mk -o build-isarch solve-MRET` 运行，T64、单路径 30 秒、外限 55 秒，17.02 秒退出 0。Illegal_Instruction 和 Retire_Success 各一条。[求解日志][pm-rebase-mret]|
|整场停止|定向夹具确认运行中的 Z3 化简被打断。timeout、queued、TERM、INT、运行中替换二进制、零限时六种模式也均通过。queued 首轮到限时未保留预期正常路径，同配置复跑通过；timeout、zero 首轮在缓存读写期间到限，用内存临时目录复跑并将证据归回工作树。[化简中断][pm-rebase-stop] · [其余六种模式及复跑][pm-rebase-stops]|

[pm-rebase-windows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/windows.jsonl
[pm-rebase-roots]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/roots.jsonl
[pm-rebase-sched]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/scheduler.json
[pm-rebase-lib]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/final-lib.log
[pm-rebase-entry]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/entry.log
[pm-rebase-sail]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/sail/confirmed.json
[pm-rebase-retry]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/sail-retry/
[pm-rebase-property]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/sail/property.log
[pm-rebase-cli]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/cli/summary.json
[pm-rebase-mret]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/mret/output/log/MRET.log
[pm-rebase-stop]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/stop-simplify.log
[pm-rebase-stops]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/stop/

## 2026-11-26 STORE 1800 秒本机对照

**结论（b）成立，PM 在 1800 秒内仍明显落后。** 基线完成 **81 个成功根、16 条已认证正常终态**，PM 完成 **32 个成功根、1 条已认证正常终态**。上轮在途的 task 274、275 在本轮重新进入了相同的写根，到限时已经分别执行至少 1611、1562 秒，均未走完根内执行。另有 task 273 同样未完成。PM 的正常终态数低于上轮基线的 5 条。 [逐窗统计][pm-store-long-windows]

|窗口（秒）|版本|成功根|拒绝的根（原因）|部分前缀／在途根|已认证正常终态|StateEffect 拒绝（含内层）|全部推演拒绝原因（含内层）|峰值 RSS（GiB）|
|---:|---|---:|---|---:|---:|---:|---|---:|
|600|基线|57|5（StateEffect）|1／1|5|7|StateEffect 7、RetryOperand 3|5.62|
|600|PM|32|0|0／3|1|0|RetryOperand 12|6.55|
|1200|基线|74|7（StateEffect）|3／0|11|13|StateEffect 13、RetryOperand 11|7.49|
|1200|PM|32|0|0／3|1|0|RetryOperand 24|8.11|
|1800|基线|81|7（StateEffect）|3／1|16|13|StateEffect 13、RetryOperand 11|9.19|
|1800|PM|32|0|0／3|1|0|RetryOperand 24|13.05|

成功根按独立根结束事件的 `success` 计数。正常终态按 `terminal=normal certification=checked` 计数，1800 秒的 16／1 也与退出后发布的部分缓存相符。推演拒绝取窗内末次累计快照，分别约在 587、1187、1788 秒，1800 秒行与退出时的累计值一致。表内 RSS 使用 1 秒采样的进程 `VmHWM`。以进程启动为零点，三个截点前后的相邻采样对成功根、拒绝原因和终态的计数一致。 [采样与根事件统计][pm-store-long-windows] · [计数脚本][pm-store-long-analyzer] · [基线缓存][pm-store-long-base-cache] · [PM 缓存][pm-store-long-pm-cache]

### 写根逐项对照

基线所有写根都在准入阶段因 `StateEffect` 被 `vmem_write_addr@135` 拒绝。表内时间以本轮各自启动为零点。PM 各列的「在途」表示截至该窗口已执行的最少时间。 [基线逐根事件][pm-store-long-base-log] · [PM 逐根事件][pm-store-long-pm-log]

|写根|基线启动（秒）／拒绝耗时（毫秒）|PM 启动（秒）|PM 600 秒|PM 1200 秒|PM 1800 秒|
|---|---:|---:|---|---|---|
|task 276，@106|154–155／3.488|125–126|成功，耗时 39.97 秒|成功|成功|
|task 273，@106|237–238／0.090|270–271|在途 ≥329 秒|在途 ≥929 秒|在途 ≥1529 秒|
|task 274，@106|292–293／0.072|188–189|在途 ≥411 秒|在途 ≥1011 秒|在途 ≥1611 秒|
|task 275，@106|443–444／0.089|237–238|在途 ≥362 秒|在途 ≥962 秒|在途 ≥1562 秒|
|task 276，@218|525–526／0.565|无独立启动|—|—|—|
|task 273，@218|945–946／0.096|无独立启动|—|—|—|
|task 274，@218|1138–1139／0.102|无独立启动|—|—|—|

**上轮的五次准入拒绝中，四个 `@106` 入口可与本轮 PM 按调用点和进入前的路径签名对上。** 例如 task 274 的签名在两侧都是 `4ac73c863786fa71`。PM 的 task 276 走完根内执行，花约 21.23 秒认证延后义务，约在第 166 秒提交。PM 唯一一条正常终态约在第 430 秒保留。另三个 `@106` 入口到限时仍在根内推演，均只有 `execute_start`。基线第五个入口 task 276 的 `@218` 在 PM 没有独立根事件，现有记录无法把它对应到单独的认证。 [路径签名、分阶段时间与终态时间线][pm-store-long-windows]

**主要耗时在大写根内部。** 三个长写根末段都包含 `translateDataAddr@6`。约在第 1788 秒的内层快照中，task 274 在 `range_subset@13` 的 `finish_arrivals`，task 275、273 在 `matching_pma_bits_range@22` 的 `finish_arrivals`。这些记录显示写根仍在归并译址和物理访存检查产生的状态，尚未到根的出口认证。基线退回普通执行后，`pmpCheck`、`pmpMatchAddr`、`pmpReadAddrReg` 各形成 4 个独立成功根，PM 侧这三个函数各有 0 个独立成功根。根的统计范围变化解释了部分计数差，已认证正常终态 16 → 1 也记录了同窗交付差。两场各一次，耗时受共享机负载影响，数据范围止于 1800 秒。 [末窗内层位置和各函数计数][pm-store-long-windows]

### 最小复现与运行记录

复现长写根只需用 PM `1dfb98fc` 跑一场 STORE。使用原冻结 `rv64d.ir`、原 STORE TOML 和 PM 命令中的动态库及参数，在本机以 `-T 64 --program-timeout 1800` 运行，scheduler 外限 1900 秒。检查 `vmem_write_addr@106` 的 task 274、275 是否有 `execute_end`，并数 `PATH_CACHE_TERMINAL` 的 `normal/checked`。需要重现两侧差值时，同时提交基线 `c06bd9a4` 的同配置命令。 [PM 命令][pm-store-long-pm-cmd] · [基线命令][pm-store-long-base-cmd] · [队列模板][pm-store-long-batch]

两场沿用原构建、IR 和 TOML，并保留逐路径 3600 秒限时及原诊断开关。改用二进制自带的整场限时，使到限后的收尾有独立外限。scheduler `t1` 在 `public-Super-Server` 派发两场，等两场都就绪后于北京时间 00:18:54.057 同时启动。每场 64 线程，CPU 亲和性覆盖本机全部 128 个逻辑核。首次任务名含连字符，队列校验拒收。更正为下划线后成功派发。 [命令与派发记录][pm-store-long-scheduler] · [首次队列拒绝][pm-store-long-rejected]

基线和 PM 分别在 1803.27、1805.47 秒以程序码 124 退出，原因均为整场到限。两场均发布了部分缓存，运行摘要分别记录 7、3 条未完成路径和 0 个执行错误，日志中均无 panic 或栈溢出。程序在 `/dev/shm` 写日志和产物，收尾后已回收到 `/data1`。scheduler 两项均已确认退出。 [基线产物][pm-store-long-base-cache] · [PM 产物][pm-store-long-pm-cache] · [scheduler 退出证据][pm-store-long-scheduler]

[pm-store-long-windows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/windows.json
[pm-store-long-analyzer]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/analyze-windows.py
[pm-store-long-base-log]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/baseline-STORE/raw.log
[pm-store-long-pm-log]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/candidate-STORE/raw.log
[pm-store-long-base-cmd]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/baseline-STORE/command.json
[pm-store-long-pm-cmd]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/candidate-STORE/command.json
[pm-store-long-base-cache]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/baseline-STORE/
[pm-store-long-pm-cache]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/candidate-STORE/
[pm-store-long-batch]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/batch.json
[pm-store-long-scheduler]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/scheduler.json
[pm-store-long-rejected]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/scheduler-rejected.jsonl


## 2026-11-26 STORE 变慢的逐根定位与修复验收

**STORE 性能未达标。** 本机 T64 同时运行 1800 秒，基线 `c06bd9a4` 完成 **82 个成功根、16 条已认证正常终态**，修后 `1ffb6e09` 为 **32 个、1 条**。LOAD 600 秒的成功根为 **33／33**，正常终态为 **6／3**；候选在 700 秒外限被终止，未发布缓存。四项通用优化已提交到私有分支 `perf/merge-complete-20261125`。[同窗对照][sl-accept] · [调度器退出与清理][sl-scheduler]

原 81 个基线成功根中，旧 PM 完成 30 个，另 51 个没有独立启动。单独并入 `0aab0113` 就会放行此前被拒绝的外层写根。三个长写根在窗内一直执行译址和权限检查，阻住了后续终态。另有三个两侧都完成的非写译址根，旧 PM 确实慢了 1.60–1.72 倍；修后这三个根都已追回同窗基线，但整场交付差距仍在。[81 行对账][sl-roots] · [历史二分][sl-history]

### 最终同窗验收

基线 `c06bd9a4` 和候选 `1ffb6e09` 使用同一冻结 RV64D IR、各负载原 TOML、本机 `-T 64`、同一版本 Z3。每个负载向 scheduler 申请一次本机 128 核，两场就绪后同时启动；STORE 程序限时 1800 秒、外限 1900 秒，LOAD 分别为 600 秒、700 秒。成功根按独立根结束事件计数，正常终态按 `normal/checked` 计数。各窗口只跑一对，耗时会受共享机负载影响。[精确命令与 STORE 产物][sl-store] · [LOAD 产物][sl-load] · [各截点与 RSS][sl-accept]

|负载与窗口|基线成功根／正常终态|候选成功根／正常终态|基线／候选峰值 RSS（GiB）|
|---|---:|---:|---:|
|STORE 600 秒|63／4|32／1|6.11／4.78|
|STORE 1200 秒|71／10|32／1|7.64／7.94|
|STORE 1800 秒|82／16|32／1|8.84／11.25|
|LOAD 600 秒|33／6|33／3|7.05／6.37|

LOAD 的成功根数持平，候选在窗内少交付 3 条正常终态。候选第 4 条在约 608 秒才记入，未计入验收。基线 602.72 秒以程序码 124 退出并写出部分缓存。候选超过 700 秒外限，scheduler 在 710.92 秒完成整组清理并确认退出，监督码 124；未产生候选内部退出记录和缓存 manifest。已从本次任务的内存临时目录回收逐秒采样、完整日志和进程信息，最后采样为 697.00 秒。600 秒前后两个相邻采样的计数一致。[LOAD 两侧证据][sl-load] · [调度器退出记录][sl-scheduler]

STORE 基线在第 599.000 秒采样有 62 个成功根，600.000 秒采样有 63 个；最终截点相邻的两次采样计数一致。基线和候选分别在 1804.52、1806.00 秒退出，程序码均为 124，分别发布含 16 条、1 条正常路径的部分缓存。终场拒绝根 7／0，已提交部分前缀的根 3／0，两侧各有 3 个在途根。候选三个在途写根各有 0 次已结束的根内真实查询，均停留在根内执行。最终累计内外层成功合并 52,454／92,720。[窗内统计][sl-accept] · [根内阶段][sl-measure]

**局部收益集中在出口认证。** task 276 的成功写根在旧 PM 和修后分别为 39.97、23.52 秒，出口义务认证从 21.23 秒降到 4.27 秒，根内执行为 18.61、19.13 秒。三个共有的 `translateDataAddr@6` 在修后为 24.90、21.02、22.23 秒（task 273、274、275），同窗基线为 25.73、24.06、23.95 秒。代价也有反向变化：task 275 的 `translateAddrWithPBMT@13` 用了 184.61 秒，同窗基线为 43.76 秒，旧 PM 为 36.82 秒；候选这次认证的检查点重放仅 0.45 秒，检查反例却用了 161.51 秒。其他三个首轮 PBMT 译址根在候选为 24.09–27.16 秒。由此仍不能把减少重放次数等同于每一次认证都更快。[逐根时间与公式规模][sl-measure]

**三个长写根的同进度对照解释了整场为何仍然落后。** 从第一次经过 PC 303 的第 28 步到第二次经过同一 PC 的第 323,441 步，task 273、274、275 在旧 PM 约用 234、234、238 秒，修后约用 244、222、243 秒。三项同进度都还积压 199 项义务。这段只占根的一部分，后面在 1800 秒内仍未交付新的写根。末快照的单任务事务事件守卫在旧 PM 为 375–381 MB、修后为 112–114 MB，采样位置和时间不完全相同。对任务、事务栈、声明层、缓冲和检查点大小均相同的内存样本未找到配对。守卫共享的等量降幅由 512 事件夹具验证；整场 RSS 的旧 PM／修后两场实测为 13.05／11.25 GiB。[回边时间、定义规模与内存样本][sl-timeline]

### 81 个成功根的去向

用 task、完整调用栈、函数、PC 和同位置第几次出现来对账。两个进程的 attempt 编号各自分配。基线的 81 个成功根中，PM 完成了 30 个，以同一身份在途的有 0 个，另外 51 个在窗内没有独立启动事件。PM 自己新增了两个成功根，即 task 276 的 `vmem_write_addr@106` 和 `execute@886`，共 32 个。逐行表保留两侧耗时、倍率和可观测的公式与认证指标，空格表示日志没有该项。[81 行逐根表][sl-roots] · [对账程序][sl-parser]

- **46 个**缺少独立启动的根来自 `vmem_write_addr@213` 以下的调用栈，包括各四个 `pmpCheck`、`pmpMatchAddr` 和 `pmpReadAddrReg`。PM 的内层诊断能看到外层写根里的 PMP 计算；逐根日志未记录这 46 项各自在 PM 何时到达相同前态。**5 个**来自第二次经过 `vmem_write_addr@94` 的译址调用栈。日志只能确定这些独立根未启动，无法给每一行摊派一个 PM 耗时。外层三个在途根属于基线在准入时就拒绝的根，按 1800 秒截止已分别占用至少 1529、1611、1562 个任务墙钟秒。
- **30 个共有根中，三个耗时超过 20 秒的非写根确实变慢。** task 273、274、275 的 `translateDataAddr@6` 为 25.24→40.45、23.82→41.04、24.17→40.09 秒，分别为 1.60、1.72、1.66 倍。以 274 为例，根内执行 7.87→18.07 秒，义务认证 15.76→22.70 秒，两项分别解释其增量的约 59% 和 40%。执行步数 44,551→44,505，两臂均可走的分支 1,487→1,486，首个真实查询的目标 DAG 为 17,129→17,193 个节点。两边均有 15 项义务；阶段内的真实查询都是一次。四个首轮 `translateAddrWithPBMT@13` 的基线为 35.88–42.12 秒，PM 为 36.28–38.92 秒。[根与认证明细][sl-measure]

### 长写根的账

task 274 在旧 PM 的 `vmem_write_addr@106` 从进入根到 1800 秒只有 `execute_start`，根内诊断记录 0 次已结束 Z3 check，也没有进入出口认证。task 273、275 同样如此。三个根各自在 48,287 步时已有 6,957 个定义、97,507 个定义表达式节点、40 项待认证义务，到 323,441 步时分别增长到 47,012、1,850,873、199。这里统计 Rust 侧缓冲定义的表达式树，和上面的单个 Z3 查询 DAG 有不同口径。task 274 第二次到 PC 303 时，局部变量已多出 `$69=8` 和 `$70=1`。PC 相同不能认定为重放了同一前态。[循环记录、阶段与查询][sl-measure]

旧 PM 的 task 276 可以走完写根，39.97 秒中根内执行 18.61 秒，出口义务认证 21.23 秒，其中重放约 19.91 秒、check 约 1.21 秒。相比之下，基线四个 @106 入口在 @135 遇到 `StateEffect` 后交回普通执行。两份冻结版本都没有设置区域步数、嵌套深度或片段数量上限，原 1800 秒基线的七次根拒绝均为 `StateEffect`。

600 秒后，PM 只剩三个在途写根。取快照 39 到 118 的**已结束内层区域独占耗时增量**，共 1798.84 个任务秒。其中 PMP 函数组 893.5 秒（49.7%），`clint` 函数组 411.4 秒（22.9%），`checked_mem_write` 233.0 秒（13.0%）。尚未结束的父区域在这组分母之外。最后一次内存快照保存的三个任务样本中，单任务缓冲事件守卫占 375–381 MB，样本距快照约 315–390 秒。该窗口全程序成功的内外层合并为 52,452→92,720，独立成功根为 81→32。周期深度统计的最大区域嵌套为 27→22，最大事务深度为 74→64，最大调用深度两边均为 28。已结束的 check 事件为 217→96，耗时之和为 7749.43→777.83 个线程秒。它们跨线程重叠。[完整采样和累计计时][sl-measure]

两场 420 秒的栈采样重现了差异，程序外限 500 秒。基线与旧 PM 分别为 54/32 个成功根、2/1 条正常终态；末个周期快照的合并成功为 37,809/47,284；完成的 check 为 128/95 次，累计 1060.97/639.08 个线程秒。PM 的 task 274 已在第 214 秒进入写根。全进程工作线程的 29 个可分类栈样本中，有 17 个在求解、10 个在原生化简、1 个在重建原语表、1 个在复制表达式。根身份与线程阶段分开核对，其他任务在写根之前的分支求解也计入这些栈样本。最少分组夹具及真实终态另见下表。[基线采样][sl-profile-base] · [PM 采样][sl-profile-pm]

短窗可用 `loop_iteration_fold.root_attempt` 直接跟到根内。task 274 的共有译址根在两版各记录到 63 次 `pmpCheck` 循环汇合，仍从 24.05 增至 41.15 秒。对应写根在基线准入即返回，旧 PM 在 420 秒内已记录到 344 次同类汇合。循环诊断设有全进程输出条数限制，所以这些数表示实际观测到的汇合次数；全程序合并成功总量来自不受该输出限制的累计计数器。[基线诊断][sl-profile-base] · [PM 诊断][sl-profile-pm]

该共有根在短窗的实际 Z3 check 用时 1.224→1.410 秒，只增加 0.186 秒，整根却增加 17.10 秒。第一条查询时活动断言 325→311，目标 DAG 增加 64 个节点。两侧首次查询的边界序号均为 64。收益应从执行和构造认证上下文中找，单独加快这一次求解最多只能回收它实际占用的时间。[基线逐点数据][sl-translate-base] · [PM 逐点数据][sl-translate-pm]

### 哪些提交改变了 STORE

`1dfb98fc` 的两个父提交是 PM 的 `0fd5e0fc` 和主线 `c06bd9a4`。PM 从 `e900dacf` 分出，沿第一父链有 29 个提交。简报所指的 `0cf0ad42` 不在这条第一父链的祖先中。下面用可构建的中间提交做二分，并单独在同一主线上验证写根准入的因果关系。每场 T64、420 秒，外限 500 秒。[二分窗口与各根阶段][sl-history]

|第一父链序号或对照版本|成功根／已认证正常终态|写根拒绝／成功／在途|task 274 首轮译址总耗时／执行／义务认证（秒）|执行步数／目标 DAG 节点|
|---|---:|---:|---:|---:|
|0 `e900dacf`|30／1|3／0／0|59.24／14.26／21.85|45383／17576|
|1 `0aab0113`|31／1|0／1／0|53.30／13.58／18.60|45383／17576|
|7 `b7bd4493`|31／0|0／1／0|85.55／25.57／28.17|45337／17640|
|8 `5da027bd`|31／0|0／1／0|76.27／22.61／24.98|45337／17640|
|11 `e4b65533`|29／0|0／1／0|—／—／—|—／—|
|24 `76d3049f`|30／0|0／1／1|71.49／22.28／24.56|45337／17640|
|29 `0fd5e0fc`|32／1|0／1／0|71.65／22.48／24.70|45337／17640|
|主线 `c06bd9a4`|37／1|2／0／0|24.43／8.30／15.92|44551／17129|
|主线＋1 `d6afff03`|30／0|0／1／1|24.33／8.30／15.84|44551／17129|
|短窗基线 `c06bd9a4`|54／2|4／0／0|24.05／8.10／15.71|44551／17129|
|短窗 PM `1dfb98fc`|32／1|0／1／2|41.15／17.71／23.19|44505／17193|

第 11 个提交的译址根在截点仍在途。表内秒数各自按墙钟实测，剩余时间还包括该历史版本的出口检查与提交。旧版本的程序缺少整场限时选项，使用外部 `timeout -k 12s 420s`。第 8 个提交收尾用了 12 秒宽限，进程码 137、监督任务码 1；样本和日志完整覆盖 420 秒，因此只采用窗内事件。其他二分窗的程序退出码为 124。[历史命令、退出与原始日志][sl-dir]

- **写根准入可以定位到第一个提交 `0aab0113`。** 在同一份 `c06bd9a4` 上仅并入该提交，干净生成的树为 `d6afff03`。task 276 的写根从 @135 的 `StateEffect` 拒绝变为执行成功，用了 148.32 秒；task 274 的写根在途。两场分别完成 37／30 个成功根、1／0 条正常终态。相同的非写译址根 task 274 为 24.43→24.33 秒，275 为 24.60→24.20 秒。这一个提交解释了外层写根开始占用窗口以及内层根不再独立计数。[单提交基线][sl-single-base] · [只并入准入改动][sl-single-first]
- **共有译址根的第二项代价出现在第 1 至第 7 个提交之间。** 两个可运行端点的 task 274 从 53.30 增到 85.55 秒，两边均有 65 次区域真实查询，步数少 46、目标 DAG 多 64 个节点。合入主线后仍看到步数少 46、目标 DAG 多 64，但主线减少了求解查询，绝对耗时不同。第 2 个提交增加了导入延后断言的臂参数，第 2–6 个快照的并行臂调用方仍少传该参数；第 4、5、6 个原样构建报同一错误，第 7 个才补齐调用。故时间只能归到这个区间；第 7 个提交还启用了闭合前沿重组，旧配置本身没有触及区域预算。[中点编译日志][sl-midbuild] · [第 7 个提交的前一版][sl-before-budget]
- 第 8 个提交开始就地保留侧出口，task 274 为 76.27 秒，步数、目标 DAG 和第 7 个提交一致。至第 24、29 个提交这两项也保持一致。第 15 个提交缺少 `tracks_policy_forks`，第 19 个提交的条件表达式有语法错误，均未产生可测二进制。这里没有证据把固定的非写根差值归给「失败不传播」，或把所有 51 个未启动根都算成慢了相同倍数。[第 15 个提交构建][sl-build15] · [第 19 个提交构建][sl-build19]

首次按不同快照复用 Cargo target，发现旧归档时间戳会沿用上一版的库。剔除了那份 `hist_first`，两份待调度旧产物也已取消。用于定量比较的第 0 个提交和主线单提交干净树均有从对应源码编译库的记录，其他历史数据使用每版独立的空 target 重新编译。首次最终验收包装还因同名 `queue.py` 遮蔽 Python 标准库而提前退出，测试程序没有启动。修正后重新投递，最终验收取 ID 末尾为 `_r2` 的三项。[隔离构建命令][sl-build] · [调度器终态][sl-scheduler]

### 四项实现改动与红测

|私有提交|改动|同一夹具在修前和修后的表现|
|---|---|---|
| `85ef7a29` |每线程、每种位向量类型及原语元数各建一次副作用反查表。函数地址相同时仍取最保守分类。|连续查询 65 次，注册表构造 65→1 次；未知地址及冲突分类均通过。|
| `48b792e6` |同一寄存器再次读取时，保留已有守卫已覆盖的条件。只有覆盖扩大时才修改守卫。|重复 32 次读取，原实现构造 32 层析取，新实现只保留两个不同守卫的析取；另验先窄后宽的读取。|
| `a537f050` |出口反例认证在无界重写配置下，使用已有的臂入口检查点重放逻辑。保留定义和断言的原顺序，有界配置沿用原路径。|64 个选择式串联，修前调用原生化简 65 次，修后少于 8 次，求解器均找到反例。|
| `1ffb6e09` |连续事务事件的内层守卫相同时，共享加上外层条件后的不可变表达式。内层用强引用保活，提交时还原每个事件的守卫及原顺序。|512 个事件、16 层守卫，缓冲守卫占用从 634,880 字节降到 32 KiB 以下；逐项验证最终发布的 512 个事件和守卫。|

以上均为通用实现。最少分组、失败臂处理和准入规则沿用受测 PM。寄存器夹具首轮单跑缺 SMT 初始化，随后在未修版本用已初始化的测试组复现了析取增长；认证的首个加法夹具命中旧缓存，表内的失败来自改用选择式后在未修版本的复现。工作树产物保存了相应的 `red-*`、`green-*` 和构建记录。[四组测试与构建记录][sl-dir]

### 如何继续减少长写根的代价

旧 PM 从第 39 到第 118 个快照，`pmpRangeMatch@11` 完成 2,688 次，独占 179.34 任务秒；`pmpMatchAddr@18` 和 `@25` 各完成 1,344 次，分别占 131.83、103.21 秒。可以先在无副作用的译址与权限计算上记录动态输入、读取的寄存器与 RAM 版本，以及前态已经施加的约束。若十次调用中至少九次能使用同一已验证结果，则该部分计算次数有望减至十分之一。对不同守卫要分别检查结果的适用域；有写入、可观测事件或前提不同的调用仍需实际执行。当前日志给出了调用次数，未测量可复用的比例，不能据此预计整场提速十倍。[分阶段原始日志][sl-old-pm-log]

### 语义与复审回归

|项目|本轮结果|
|---|---|
|格式、全库与定向红绿测试|已运行 `cargo fmt --all`，格式检查和 `git diff --check 1dfb98fc..HEAD` 通过。执行 `cargo test --offline --locked --release -p isla-lib --lib -- --test-threads=8`，无过滤，1511 通过、1 失败、27 忽略。唯一失败 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 仍在检查 `finite_domain(previous_level)` 的既有断言处失败。零编码公告 `zero_announcement_after_join_preserves_members` 通过。[本轮全库][sl-lib] · [修前失败对照][sl-known-failure]|
|Sail 全集和最少叶数|81 个场景 × B64、B129 × 关闭、递归、平铺。首轮 480 通过，D2 的 6 项仍标为 TODO。逐一比较 162 个场景／位宽组合的三种状态和叶数，486 项均与 `1dfb98fc` 一致。两种位宽的 I1–I8 依次为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2，另一个 I7 向量场景为 2/1/1。[逐格回归汇总][sl-verify]|
|9 个断言 IR 与未触限额分组|9 × 3 策略的 27 组与独立复审的逐输入结果一致，输入 0 正常返回 true，输入 1 发生断言失败。I3、I7、I8 在递归和平铺下分别对不设限额、设置 1,000,000 的情况穷举输入成员，全部 12 组匹配；各组覆盖全部输入且不重叠。[27 组真值表][sl-cli] · [分组明细][sl-limits]|
|MRET|`make -f scripts/run.mk -o build-isarch solve-MRET`，T64、单路径 30 秒、外限 55 秒。3.78 秒退出 0，生成 `Illegal_Instruction` 和 `Retire_Success` 各一条，运行摘要为 0 个错误。[MRET 产物][sl-mret]|

历史二分、短窗诊断、最终两场对照及回归均由 scheduler 收尾。LOAD 的 600 秒结果取同步起跑的配对场，保留 700 秒外限失败；重复运行不能改变这一场的交付记录。代码止于私有分支，父仓只更新报告、发现和结果索引。[调度器终态][sl-scheduler]

[sl-dir]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/.
[sl-roots]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/81-roots.tsv
[sl-parser]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/roots.py
[sl-measure]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/measurements.json
[sl-profile-base]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/profile_base/
[sl-profile-pm]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/profile_pm/
[sl-translate-base]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/translate274-base.json
[sl-translate-pm]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/translate274-pm.json
[sl-history]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/history.json
[sl-single-base]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/single_base/
[sl-single-first]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/single_first/
[sl-midbuild]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/build-93742ae3/isolated-build.log
[sl-before-budget]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/build-eb4191da/isolated-build.log
[sl-build15]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/build-9f2c9efc/build.log
[sl-build19]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/build-efcc3c8d/isolated-build.log
[sl-build]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/build-isolated.sh
[sl-scheduler]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/scheduler-final.json
[sl-accept]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/accept-summary.json
[sl-timeline]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/write-comparison.json
[sl-store]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/final_STORE/
[sl-load]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/final_LOAD/
[sl-verify]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/checks/verified.json
[sl-lib]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/checks/isla-lib.log
[sl-cli]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/checks/cli/summary.json
[sl-limits]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/checks/limits/domains.json
[sl-mret]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/slowdown/checks/mret-output/rv64_zMRET.json
[sl-old-pm-log]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/candidate-STORE/raw.log
[sl-known-failure]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/red/i128-baseline.log


## 2026-11-26 非写根第二轮

**最终候选 `96c9722a` 未通过 STORE 完成性和 LOAD 速度验收。** 同一冻结输入、本机 T64，STORE 1800 秒的独立成功根为基线 81、候选 32，严格排除写入口后为 81／31。三个长写根均未进入出口认证，两侧均仅发布 partial DAG。LOAD 600 秒为 33／33 个独立成功根，两边各有三个读根仍在途；基线发布 partial，候选触及 700 秒外限，未发布缓存。[最终逐根明细与计时](#pm-nonwrite-final)

**两项负载的可比根均满足逐根叶数要求。** STORE 共有 30 个成功根，逐根均为 1／1 叶；LOAD 共有 33 个成功根，逐根均为 1／1 叶，另有两个共有前缀各为 2／2 叶。真实负载上的 63 对共有成功根均得到相同的义务与出口认证标签。LOAD 的两个读根分别从 10.54、10.71 秒增至 121.66、127.84 秒（根内执行）。STORE 的 task 275 前五次整数窄化累计从 319.280 秒降至 0.075 秒；该根运行 1,742 秒后仍在途。冻结 STORE 样本有一份被两侧共同接纳且后态一致，另两份只被基线接纳。完整 DAG 的全输入后态等价仍待核对。[STORE 96 行][nw-v2-store-rows] · [LOAD 38 行][nw-v2-load-rows] · [三根计时][nw-v2-clock]

### 中间版本（第五项修改后）

**STORE 完成性仍未达标，共有成功根的叶数逐项持平。** 此轮基线 `c06bd9a4`、候选 `fe9be3cd`。1800 秒截止前最后一次采样为 73／32 个独立成功根，紧接截止后的采样为 74／32。严格排除写入口为 73／31。30 个共有成功根均为 1／1 叶，三个候选长写根仍在出口认证前。LOAD 600 秒为 33／33 个独立成功根，另有两侧各自交付的前缀；共同交付的 34 对叶数逐项持平。两项负载、两侧均在收尾时发布 partial DAG。

**速度随根而变。** STORE 的 task 274 `translateDataAddr@6` 总耗时 25.32→22.05 秒，根内执行 8.60→17.33 秒，义务认证 16.50→4.54 秒。LOAD 的 task 276 和 277 `vmem_read_addr@149` 根内执行从 11.14／11.56 秒增至 133.84／140.34 秒，基线与候选的成功根数相同，但这两根均未达到速度持平。上一版 `1ffb6e09` 同两根分别为 137.61／158.58 秒。LOAD 的另一处长时是 task 275 首轮译址义务认证 13.23→83.59 秒。[上轮配对原始数据][sl-load] · [本轮 LOAD 全表][nw-load-rows]

本节按用户更正的口径取代旧报告对正常终态总数的判读。上轮的 82／32 仍是独立成功根的完成性证据。完整 DAG、独立根完成和在途时间衡量整场进度；同根工作量、执行和认证衡量速度；同根叶数及逐输入结果分别核对。未启动、拒绝或在途根留空，不给未完成根记零叶。两侧使用相同的冻结 IR、各负载原 TOML、Z3、诊断参数和程序时间，均在本机 `-T 64`、不绑核。每对同步起跑，STORE 程序／外限 1800／1900 秒，LOAD 600／700 秒。共享机器上的墙钟会波动。[两侧命令与进程记录][nw-store] · [LOAD 收尾][nw-load] · [配对入口][nw-pair]

### 完成性和实际交付的叶数

|负载／程序窗|版本|成功根|排除写入口后的成功根|在途|拒绝|DAG 清单|进程墙钟 s / 退出码|
|---|---|---:|---:|---:|---:|---|---|
|STORE 1800 s|基线|73|73|1|6|partial|1805.06 / 124|
|STORE 1800 s|候选|32|31|3|0|partial|1805.00 / 124|
|LOAD 600 s|基线|33|33|2|0|partial|603.72 / 124|
|LOAD 600 s|候选|33|33|2|0|partial|697.41 / 124|

“成功根”只计独立根的 `success`。此外，基线 STORE 有 3 个根交付了已认证前缀（各 2 叶），LOAD 基线／候选分别有 2／1 个前缀。编译探针在独立根完成认证进入交付时计正常组及侧出口，在错误叶经过过滤并真正提交时再加一。根结束事件和叶数按进程内 attempt 对账，再按 task、完整调用栈、函数、PC 和同址次序跨版本配对。收尾清单的未完成路径和窗口内的在途合并根分别计数。[叶数探针][nw-leaves] · [逐根对账代码][nw-compare]

旧清单 81 个身份的本轮去向为 30 个两侧均成功、43 个仅基线成功、1 个基线仍在途且候选未独立启动、7 个两侧均未独立启动。候选另完成 task 276 的写根和 `execute@886`，各交付 1 叶。逐根表列出 STORE 两场实际启动的 84 个身份及旧清单额外 7 个身份，LOAD 覆盖两场启动身份的并集。

#### STORE 的根与叶

两侧共有 30 个成功根，30 对得到两侧实际交付叶数。1→1 有 30 对。叶数增加 0 对，正常叶／侧出口叶／错误叶数量不同 0 对。义务和出口认证结果标签不同 0 对。

- 基线取 1799.000 秒，下一采样 1800.000 秒。该采样时有 task 273 `mem_write_value_priv_meta@25`（16.0 s）。缓存清单记录 `program-timeout`、6 条未完成路径。
  下一采样的成功根为 74 个。窗口边界有约一秒的采样不确定性。
- 候选取 1799.000 秒，下一采样 1800.000 秒。该采样时有 task 275 `vmem_write_addr@106`（1737.0 s），task 273 `vmem_write_addr@106`（1551.0 s），task 274 `vmem_write_addr@106`（1058.0 s）。缓存清单记录 `program-timeout`、3 条未完成路径。

下表列出任一侧根总耗时达到 15 秒的共有成功根。每格依次为根总耗时、根内执行、义务认证、出口可行性检查，单位均为秒。提交阶段另列在逐根 TSV。

|task|函数@PC · 次序|基线 s|候选 s|
|---:|---|---:|---:|
|273|`translateAddrWithPBMT@13` · 1|40.23/26.92/13.17/0.04|25.81/20.87/4.76/0.04|
|274|`translateAddrWithPBMT@13` · 1|40.37/26.98/13.23/0.03|30.08/20.21/9.69/0.02|
|275|`translateAddrWithPBMT@13` · 1|44.67/25.59/18.97/0.02|32.44/20.71/11.58/0.02|
|276|`translateAddrWithPBMT@13` · 1|38.93/25.18/13.64/0.03|24.34/20.15/4.01/0.04|
|273|`translateDataAddr@6` · 1|27.52/9.26/17.40/0.02|26.15/19.94/5.78/0.02|
|274|`translateDataAddr@6` · 1|25.32/8.60/16.50/0.01|22.05/17.33/4.54/0.01|
|275|`translateDataAddr@6` · 1|25.82/8.78/16.81/0.01|22.16/17.02/4.95/0.01|

[逐根 TSV][nw-store-rows] · [认证与清单汇总][nw-store-summary]

<details>
<summary>STORE 逐根叶数、执行和认证耗时（91 个根身份）</summary>

各列依次为基线／候选。叶数计正常续行、侧出口和实际提交的错误叶。拒绝、在途和未独立启动均用「—」表示叶数。执行与认证以秒计，认证包括义务认证和出口可行性检查。调用栈编号见表后。这张表也包括旧 81 根清单中两侧均未启动的身份。

|task|栈|函数@PC · 同址次序|状态|汇合后叶数|根内执行 s|认证 s|
|---:|---:|---|---|---:|---:|---:|
|273|2|`get_X@16` · 1|完成／完成|1／1|0.004／0.002|0.016／0.007|
|273|21|`get_X@16` · 1|完成／完成|1／1|0.001／0.001|0.006／0.005|
|273|3|`vmem_write_addr@106` · 1|拒绝／在途 1551 s|—／—|—／—|—／—|
|273|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／0.001|<0.001／<0.001|
|273|16|`split_misaligned@11` · 1|完成／完成|1／1|0.096／0.104|<0.001／<0.001|
|273|17|`translateDataAddr@6` · 1|完成／完成|1／1|9.26／19.939|17.413／5.799|
|273|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|26.921／20.867|13.208／4.802|
|273|18|`translateAddrWithPBMT@13` · 2|未启动／未启动|—／—|—／—|—／—|
|273|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.004／0.002|0.001／<0.001|
|273|19|`effectivePrivilege@17` · 2|未启动／未启动|—／—|—／—|—／—|
|273|20|`translationMode@2` · 1|完成／完成|1／1|0.006／0.004|0.001／<0.001|
|273|20|`translationMode@2` · 2|未启动／未启动|—／—|—／—|—／—|
|273|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.538／—|0.009／—|
|273|5|`mem_write_value_priv_meta@25` · 1|在途 16 s／未启动|—／—|<0.001／—|—／—|
|273|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|12.646／—|—／—|
|273|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.196／—|19.74／—|
|273|8|`pmpCheck@80` · 1|完成／未启动|1／—|5.134／—|0.003／—|
|273|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.003／—|0.008／—|
|273|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.037／—|0.009／—|
|273|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|273|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.071／—|18.506／—|
|273|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.122／—|<0.001／—|
|273|14|`range_subset@13` · 1|完成／未启动|1／—|0.004／—|0.01／—|
|273|15|`clint_store@18` · 1|完成／未启动|1／—|0.003／—|0.01／—|
|273|15|`clint_store@38` · 1|完成／未启动|1／—|2.988／—|19.358／—|
|274|2|`get_X@16` · 1|完成／完成|1／1|0.004／0.002|0.012／0.007|
|274|21|`get_X@16` · 1|完成／完成|1／1|0.002／0.001|0.006／0.006|
|274|3|`vmem_write_addr@106` · 1|拒绝／在途 1058 s|—／—|—／—|—／—|
|274|3|`vmem_write_addr@218` · 1|拒绝／未启动|—／—|—／—|—／—|
|274|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／<0.001|<0.001／<0.001|
|274|16|`split_misaligned@11` · 1|完成／完成|1／1|0.116／0.104|<0.001／0.001|
|274|17|`translateDataAddr@6` · 1|完成／完成|1／1|8.603／17.334|16.502／4.551|
|274|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|26.979／20.21|13.258／9.714|
|274|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.003|<0.001／<0.001|
|274|19|`effectivePrivilege@17` · 2|未启动／未启动|—／—|—／—|—／—|
|274|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.005|<0.001／<0.001|
|274|20|`translationMode@2` · 2|未启动／未启动|—／—|—／—|—／—|
|274|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.444／—|0.008／—|
|274|5|`mem_write_value_priv_meta@25` · 1|完成／未启动|1／—|<0.001／—|17.766／—|
|274|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|11.476／—|—／—|
|274|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.165／—|20.86／—|
|274|8|`pmpCheck@80` · 1|完成／未启动|1／—|4.687／—|0.002／—|
|274|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.003／—|<0.001／—|
|274|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.033／—|0.008／—|
|274|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|274|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.017／—|19.205／—|
|274|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.127／—|<0.001／—|
|274|14|`range_subset@13` · 1|完成／未启动|1／—|0.005／—|0.01／—|
|274|15|`clint_store@18` · 1|完成／未启动|1／—|0.003／—|0.01／—|
|274|15|`clint_store@38` · 1|完成／未启动|1／—|2.973／—|19.666／—|
|275|2|`get_X@16` · 1|完成／完成|1／1|0.004／0.002|0.014／0.007|
|275|21|`get_X@16` · 1|完成／完成|1／1|0.002／<0.001|0.006／0.005|
|275|3|`vmem_write_addr@106` · 1|拒绝／在途 1737 s|—／—|—／—|—／—|
|275|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／0.001|0.001／0.001|
|275|16|`split_misaligned@11` · 1|完成／完成|1／1|0.117／0.104|<0.001／<0.001|
|275|17|`translateDataAddr@6` · 1|完成／完成|1／1|8.78／17.019|16.818／4.957|
|275|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.588／20.709|18.989／11.595|
|275|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|0.001／<0.001|
|275|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／0.001|
|275|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.426／—|0.008／—|
|275|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|11.734／—|—／—|
|275|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.145／—|18.928／—|
|275|8|`pmpCheck@80` · 1|完成／未启动|1／—|4.743／—|0.003／—|
|275|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.002／—|0.007／—|
|275|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.033／—|0.008／—|
|275|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|275|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.017／—|17.933／—|
|275|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.122／—|<0.001／—|
|275|14|`range_subset@13` · 1|完成／未启动|1／—|0.005／—|0.009／—|
|275|15|`clint_store@18` · 1|未启动／未启动|—／—|—／—|—／—|
|275|15|`clint_store@47` · 1|未启动／未启动|—／—|—／—|—／—|
|276|1|`execute@886` · 1|未启动／完成|—／1|—／0.026|—／5.431|
|276|2|`get_X@16` · 1|完成／完成|1／1|0.004／0.002|0.017／0.005|
|276|21|`get_X@16` · 1|完成／完成|1／1|0.002／<0.001|0.005／0.005|
|276|3|`vmem_write_addr@106` · 1|拒绝／完成|—／1|—／20.222|—／5.866|
|276|3|`vmem_write_addr@218` · 1|拒绝／未启动|—／—|—／—|—／—|
|276|17|`translateDataAddr@6` · 1|完成／完成|1／1|0.048／0.03|11.15／2.711|
|276|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.18／20.149|13.672／4.049|
|276|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|276|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／<0.001|
|276|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|2.244／—|0.008／—|
|276|5|`mem_write_value_priv_meta@25` · 1|完成／未启动|1／—|0.001／—|13.606／—|
|276|6|`checked_mem_write@6` · 1|完成／未启动|1／—|0.437／—|14.963／—|
|276|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.129／—|15.272／—|
|276|8|`pmpCheck@80` · 1|完成／未启动|1／—|3.77／—|0.002／—|
|276|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.003／—|0.006／—|
|276|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.028／—|0.007／—|
|276|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.006／—|
|276|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.013／—|13.088／—|
|276|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.094／—|<0.001／—|
|276|14|`range_subset@13` · 1|完成／未启动|1／—|0.004／—|0.008／—|

|栈|从外层到父调用位置|
|---:|---|
|1|顶层|
|2|`execute@850/get_X_bits@15`|
|3|`execute@881/vmem_write@22`|
|4|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@3`|
|5|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7`|
|6|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20`|
|7|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1`|
|8|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1`|
|9|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@77`|
|10|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@78`|
|11|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@78/pmpMatchAddr@13`|
|12|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3`|
|13|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3/pmaCheck@1/matching_pma@18`|
|14|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3/pmaCheck@1/matching_pma@18/matching_pma_bits_range@21`|
|15|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@26/mmio_write@17`|
|16|`execute@881/vmem_write@22/vmem_write_addr@39`|
|17|`execute@881/vmem_write@22/vmem_write_addr@94`|
|18|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1`|
|19|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1/translateAddrWithPBMT@1`|
|20|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1/translateAddrWithPBMT@6`|
|21|`execute@881/vmem_write@4/ext_data_get_addr@3/get_X_bits@15`|

</details>

#### LOAD 的根与叶

两侧共有 33 个成功根，34 对得到两侧实际交付叶数。1→1 有 33 对、2→2 有 1 对。叶数增加 0 对，正常叶／侧出口叶／错误叶数量不同 0 对。义务和出口认证结果标签不同 0 对。

- 基线取 599.000 秒，下一采样 600.000 秒。该采样时有 task 275 `vmem_read_addr@149`（526.0 s），task 278 `vmem_read_addr@149`（321.0 s）。缓存清单记录 `program-timeout`、3 条未完成路径。
- 候选取 599.000 秒，下一采样 600.000 秒。该采样时有 task 275 `vmem_read_addr@149`（461.0 s），task 278 `vmem_read_addr@149`（304.0 s）。缓存清单记录 `program-timeout`、4 条未完成路径。

下表列出任一侧根总耗时达到 15 秒的共有成功根。每格依次为根总耗时、根内执行、义务认证、出口可行性检查，单位均为秒。提交阶段另列在逐根 TSV。

|task|函数@PC · 次序|基线 s|候选 s|
|---:|---|---:|---:|
|274|`translateAddrWithPBMT@13` · 1|39.68/26.35/13.23/0.01|25.83/21.05/4.54/0.02|
|275|`translateAddrWithPBMT@13` · 1|39.07/25.74/13.23/0.01|107.15/23.37/83.59/0.03|
|276|`translateAddrWithPBMT@13` · 1|38.63/25.94/12.57/0.04|24.22/20.48/3.56/0.04|
|277|`translateAddrWithPBMT@13` · 1|39.03/26.54/12.36/0.04|23.50/19.91/3.42/0.04|
|278|`translateAddrWithPBMT@13` · 1|39.23/26.07/13.04/0.03|34.32/21.19/12.92/0.03|
|274|`translateDataAddr@6` · 1|25.62/8.50/16.92/0.01|23.24/17.52/5.48/0.01|
|275|`translateDataAddr@6` · 1|24.32/8.24/15.86/0.01|22.80/17.93/4.69/0.01|
|278|`translateDataAddr@6` · 1|27.36/9.48/17.24/0.01|23.86/18.20/5.47/0.01|
|276|`vmem_read_addr@149` · 1|29.83/11.14/15.85/0.01|142.46/133.84/5.33/0.01|
|277|`vmem_read_addr@149` · 1|31.08/11.56/16.85/0.01|149.89/140.34/5.69/0.01|

[逐根 TSV][nw-load-rows] · [认证与清单汇总][nw-load-summary]

<details>
<summary>LOAD 逐根叶数、执行和认证耗时（37 个根身份）</summary>

各列依次为基线／候选。叶数计正常续行、侧出口和实际提交的错误叶。拒绝、在途和未独立启动均用「—」表示叶数。执行与认证以秒计，认证包括义务认证和出口可行性检查。调用栈编号见表后。

|task|栈|函数@PC · 同址次序|状态|汇合后叶数|根内执行 s|认证 s|
|---:|---:|---|---|---:|---:|---:|
|274|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.011／0.009|
|274|7|`split_misaligned@6` · 1|完成／完成|1／1|0.001／0.001|<0.001／<0.001|
|274|7|`split_misaligned@11` · 1|完成／完成|1／1|0.097／0.186|<0.001／<0.001|
|274|3|`translateDataAddr@6` · 1|完成／完成|1／1|8.499／17.517|16.923／5.495|
|274|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|26.35／21.05|13.247／4.559|
|274|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|274|6|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／<0.001|
|275|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.011／0.007|
|275|2|`vmem_read_addr@149` · 1|在途 526 s／在途 461 s|—／—|—／—|—／—|
|275|7|`split_misaligned@6` · 1|完成／完成|1／1|0.001／0.002|<0.001／<0.001|
|275|7|`split_misaligned@11` · 1|完成／完成|1／1|0.095／0.095|<0.001／<0.001|
|275|3|`translateDataAddr@6` · 1|完成／完成|1／1|8.245／17.931|15.87／4.698|
|275|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.737／23.369|13.243／83.616|
|275|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／0.001|
|275|6|`translationMode@2` · 1|完成／完成|1／1|0.005／0.005|<0.001／0.001|
|276|1|`execute@807` · 1|交付前缀／未启动|2／—|0.071／—|—／—|
|276|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.01／0.007|
|276|2|`vmem_read_addr@149` · 1|完成／完成|1／1|11.143／133.838|15.859／5.337|
|276|3|`translateDataAddr@6` · 1|完成／完成|1／1|0.045／0.022|10.9／2.085|
|276|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.939／20.477|12.603／3.602|
|276|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|0.001／<0.001|
|276|6|`translationMode@2` · 1|完成／完成|1／1|0.006／0.005|<0.001／<0.001|
|277|1|`execute@807` · 1|交付前缀／交付前缀|2／2|0.062／0.044|—／—|
|277|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.01／0.009|
|277|2|`vmem_read_addr@149` · 1|完成／完成|1／1|11.558／140.337|16.854／5.708|
|277|3|`translateDataAddr@6` · 1|完成／完成|1／1|0.041／0.026|10.516／2.395|
|277|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|26.538／19.906|12.4／3.46|
|277|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|277|6|`translationMode@2` · 1|完成／完成|1／1|0.006／0.004|0.001／0.001|
|278|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.014／0.005|
|278|2|`vmem_read_addr@149` · 1|在途 321 s／在途 304 s|—／—|—／—|—／—|
|278|7|`split_misaligned@6` · 1|完成／完成|1／1|0.002／0.002|<0.001／0.001|
|278|7|`split_misaligned@11` · 1|完成／完成|1／1|0.1／0.102|<0.001／0.002|
|278|3|`translateDataAddr@6` · 1|完成／完成|1／1|9.477／18.196|17.254／5.483|
|278|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|26.068／21.195|13.072／12.948|
|278|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.004／0.002|0.001／<0.001|
|278|6|`translationMode@2` · 1|完成／完成|1／1|0.008／0.004|0.001／<0.001|

|栈|从外层到父调用位置|
|---:|---|
|1|顶层|
|2|`execute@802/vmem_read@22`|
|3|`execute@802/vmem_read@22/vmem_read_addr@137`|
|4|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1`|
|5|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1/translateAddrWithPBMT@1`|
|6|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1/translateAddrWithPBMT@6`|
|7|`execute@802/vmem_read@22/vmem_read_addr@62`|
|8|`execute@802/vmem_read@4/ext_data_get_addr@3/get_X_bits@15`|

</details>

### 七个历史提交

冻结 RV64D IR、STORE 配置和 Z3，本机 T64。每个版本单独构建，每场程序限时 420 秒、调度外限 500 秒。第 1 和第 7 个版本复用同配置已有隔离场。第 2 至第 6 个版本均缺同一个实参，归档中只把已有的逻辑臂 `owner` 传给 `import_arm_assertions`，每个版本使用独立构建目录。表中「命中」指上轮 81 个基线成功根中以同一身份独立完成的数量。历史窗口按原分析器取到限后第一个采样，最终配对取到限前最后一个采样。[补编记录][nw-build] · [七版逐根原表][nw-history-rows]

|提交|成功根|其中非写根¹|命中 81 根|在途|task 274 根内执行 s|义务认证 s|根总耗时 s|
|---|---:|---:|---:|---:|---:|---:|---:|
|1 · `0aab0113`|31|30|29|0|13.58|18.60|53.30|
|2 · `0c76a596`|30|30|30|1|13.47|18.30|50.84|
|3 · `f34a1485`|31|30|30|1|12.68|17.28|49.17|
|4 · `93742ae3`|31|30|30|1|12.49|17.50|50.32|
|5 · `9f5590e2`|31|30|29|1|17.07|20.44|59.46|
|6 · `eb4191da`|32|31|30|3|15.60|21.31|57.15|
|7 · `b7bd4493`|31|30|30|0|25.57|28.17|85.55|

¹ 依独立根入口排除 `vmem_write_addr`。旧 1800 秒窗口的 82／32 统计所有成功根。task 274 的同一 `translateDataAddr@6` 在第 1 至第 6 版均为 45,383 步、目标 DAG 17,576 节点，第 7 版变为 45,337 步、17,640 节点，各版均为 65 次查询。第 6→7 版的根总耗时增幅为 50%，其中还有提交阶段 19.77→31.34 秒。共享机负载会影响秒数。该提交移除区域预算并重组闭合前沿，可以定位共有根的工作形状变化。[逐阶段日志汇总][nw-history]

独立根数量的差异出现得更早。将第一个提交单独并到基线已能放行 `vmem_write_addr@106`。旧 81 根中有 46 根的调用位置落在新写根内部，另 5 根在第二次译址处未独立启动。不能由此给这 51 行分别记一次成功。七个短窗都只命中 29–30 根，未出现一个从约 82 跌到约 32 的相邻提交。较大的独立根长时间占用后续执行，与同根执行本身变慢，需要分别对账。[准入隔离实验][sl-single-first] · [旧 81 行明细][sl-roots]

### 通用修改与红测

|私有提交|变更及实测边界|
|---|---|
|`337c1f05`|重复读同一寄存器时，将共享父条件的两个互补读守卫合回父条件。32 对互补读保留父守卫，额外的非互补读仍扩展读域。|
|`7d0214f3`|每条普通断言均是自由位向量的显式常量选择时，按变量求交，只有所有变量都有共同见证才能认证。跨变量、派生符号及其他断言走原有证明。修复原全库唯一失败的算术有限域用例。|
|`248bb75b`|两个前沿本来就是同一父条件下的互补兄弟时，状态汇合复用父守卫及现有符号。左臂选择器仍区分两份状态。|
|`f77b6924`|每项延迟断言通过上一次冻结定义引用先前的前提。缓冲后缀改写、回滚及符号重绑时撤销受影响的引用。128 项义务的定义树修前为 17,152 节点，修后实测 1,150（缩小 14.9 倍）；回滚和带守卫的另一臂仍可检出可达反例。|
|`fe9be3cd`|整数窄化只需要证明所有可能值都能表示。当前臂选择图的候选若全部可放入 i64，跳过逐组合的路径投影。含越界候选、选择图不支持或预计算未遍历完整时，回到原有完整推导。两个独立宽整数相乘的夹具将联合投影从 1 次降至 0 次，乘积越界的反例仍成立。|

[寄存器读红绿记录][nw-read] · [有限域绿测][nw-domain] · [前沿绿测][nw-fold] · [前序定义红测][nw-red] · [实测 1,150 个节点][nw-prefix] · [整数窄化红测][nw-width-red] · [整数窄化绿测][nw-width]

[nw-build]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/build-93742ae3/owner.patch
[nw-history]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/history.json
[nw-history-rows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/history-roots.tsv
[nw-read]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/read-green.log
[nw-domain]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/domain-green.log
[nw-fold]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/fold-green.log
[nw-red]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/prefix-red.log
[nw-prefix]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/prefix-nodes.log
[nw-width-red]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/width-red.log
[nw-width]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/width-green.log
[nw-store-rows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/STORE-roots.tsv
[nw-load-rows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/LOAD-roots.tsv
[nw-store-summary]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/STORE-summary.json
[nw-load-summary]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/LOAD-summary.json
[nw-old-clock]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/rate1800-summary.json
[nw-new-clock]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/candidate-clock1800-summary.json
[nw-heartbeat]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/heartbeat.py
[nw-verify]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks-final/verified.json
[nw-lib]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks-final/isla-lib.log
[nw-cli]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks-final/cli/summary.json
[nw-limits]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks-final/limits/domains.json
[nw-mret]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks-final/mret-output/rv64_zMRET.json
[nw-leaves]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/leaves.py
[nw-pair]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/paired.py
[nw-store]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_STORE
[nw-load]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_LOAD
[nw-compare]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/compare.py
[nw-profile]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/profile
[nw-late]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/late_stacks
[nw-sem]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/store_semantics
[nw-queue]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/scheduler/queue-status.json
[nw-trial]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/range-trial-summary.json

### 语义逐项核对（`fe9be3cd`）

|验收项|实际结果|
|---|---|
|isla-lib 全库|`cargo test --offline --locked --release -p isla-lib --lib -- --test-threads=8` 无过滤，1,516 通过、0 失败、27 忽略。上轮失败的整数窄化算术域用例通过。格式检查与私有提交区间的 `git diff --check` 通过。[全库日志][nw-lib]|
|81 个 Sail 场景 × 2 位宽 × 3 策略|480 项通过，D2 的 6 项沿用 TODO。162 个场景／位宽组合逐项比对三种状态及叶数，全部 486 格与冻结基线相同，本轮没有重跑项。[逐格结果与命令][nw-verify]|
|I1–I8 最少叶数|按关闭／递归／平铺排列，I1 至 I8 依次为 3/2/2、5/2/2、4/1/1、4/3/3、3/2/2、2/1/1、2/1/1、4/2/2。另一个 I7 向量用例为 2/1/1。B64、B129 相同。[逐格结果][nw-verify]|
|9 个断言 IR × 3 策略|27 组逐输入与复审真值表相同。输入 0 正常返回 true，输入 1 进入断言失败。[输入与返回明细][nw-cli]|
|两个复审反例|零编码公告对 16 个输入逐一核对成员和返回值，各策略的零编码退出回调均为 2 次。I3、I7、I8 按递归／平铺、有无 100 万限额共 12 组逐输入穷举，无重叠或遗漏。I8 的两组均为 `{00,11}`、`{01,10}`。[零编码回归][nw-lib] · [成员明细][nw-limits]|
|MRET|常规 make 入口，本机 T64、路径限时 30 秒、外限 55 秒。2.86 秒退出 0，两种返回分别为 `Illegal_Instruction(())`、`Retire_Success(())`，0 错误、0 未完成路径。[MRET 产物][nw-mret]|

STORE／LOAD 真实窗口中的认证结果标签及叶类型比较见两张逐根表。STORE 的 30 对、LOAD 的 33 对共有成功根，两侧均为“义务反例 Unsat，出口 Sat”。LOAD 那对各交付 2 叶的前缀没有根级义务与出口结果标签。两个程序均只发布 partial，完整输入域和全部后态的等价性仍未验证。

### 三个长写根的根内耗时

以下两场均用本机 T64、同一 STORE 输入，程序 1800 秒、外限 1900 秒。修前与修后分别为 `1ffb6e09`、`fe9be3cd`。按最内层活动区域把每个任务的墙钟归到其它、译址、PMP 或 PMA，进入状态汇合时单独计时。每一行的阶段互斥，不同任务的秒数可以重叠。修前在区域切换点打印，修后额外每两秒读取当前尚未结束的阶段。末次采样至程序截止的间隔单列。

|版本|task|窗内根龄 s|其它执行／汇合 s|译址执行／汇合 s|PMP 执行／汇合 s|PMA 执行／汇合 s|未采样尾段 s|出口认证|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|修前|273|1625.2|663.7／2.1|75.2／10.2|261.3／189.6|11.0／11.3|400.2|未进入|
|修前|274|1408.1|664.0／2.0|69.5／9.8|259.8／189.5|11.3／11.4|191.1|未进入|
|修前|275|1508.2|663.1／2.1|75.3／10.1|258.0／186.9|10.7／11.1|290.2|未进入|
|修后|273|1586.5|998.6／2.2|77.9／10.9|272.6／195.1|14.2／15.7|0.0|未进入|
|修后|274|1194.3|697.2／2.1|69.4／10.1|229.1／163.6|10.9／11.2|1.0|未进入|
|修后|275|1410.4|841.2／2.1|72.7／10.5|267.1／186.9|14.2／15.1|1.0|未进入|

下表将每个根两次经过相同回边时的执行量对齐。定义节点统计 Rust 缓冲中全部定义表达式。前序节点是截至该点已构造的断言前提树累计数，给出回边前后最近两次诊断的上下界。节点数与求解器某次查询的 DAG 各有独立口径。

|task|步数|义务（旧／新）|全部定义节点（旧／新）|前序节点范围（旧／新）|入根到此处 s（旧／新）|
|---:|---:|---:|---:|---:|---:|
|273|48,287|40／40|59,519／53,841|8,574–38,367／2,972–6,340|53.0／55.0|
|273|323,441|199／199|1,550,162／508,787|962,784–1,183,512／94,088–118,844|237.1／248.1|
|274|48,287|40／40|59,519／53,841|8,574–38,367／2,972–7,795|51.0／52.0|
|274|323,441|199／199|1,550,162／508,787|855,210–1,183,512／94,088–118,844|228.1／233.4|
|275|48,287|40／40|59,519／53,841|8,574–38,367／2,972–7,795|53.0／52.0|
|275|323,441|199／199|1,550,162／508,787|876,712–1,183,512／94,670–118,844|231.1／232.1|

修后还测了三种调用的累计墙钟。它们可能互相嵌套，不能与上表相加。

|task|整数窄化范围判定（秒／次数）|分支布尔化简（秒／次数）|首次读取待化简绑定（秒／次数）|
|---:|---:|---:|---:|
|273|707.1／7|221.5／65,286|359.9／91,323|
|274|415.3／6|187.1／61,155|302.4／85,343|
|275|558.1／7|216.8／65,286|347.7／91,323|

[修前计时、所有回边与周期快照][nw-old-clock] · [修后计时和热点调用][nw-new-clock] · [计量探针][nw-heartbeat]

三个长写根在这两场的根内执行阶段都没有结束的 Z3 check，也都没有进入义务或出口可行性认证。修前最大已计时项均为其它执行，约 663–664 秒；修前末段 191–400 秒没有及时切换计时作用域，不能分摊给上一个位置。修后两秒快照把在途阶段也计入。比如 task 273 在 7 次整数窄化判定上累计超过 700 秒。当前 PC 可以长期停在上一次 `finish_arrivals` 或 `fold_exit_frontiers` 的采样位置；应结合采样时间和调用栈解读。

修前线程栈 600 秒场从第 240 秒起每 17 秒采样，59 个根内工作线程样本中有 21 个正在按候选值代入路径断言，其中 17 个来自整数窄化，4 个来自求具体长度。另一个 1050 秒场从第 425 秒起每 57 秒采样，在 33 个根内线程样本中再次看到 18 个路径代入，其中 13 个来自整数窄化。分类交集按完整线程栈计算。三个长写根同次批量发布中的 ITE 定义各为 28,737 项；同输入、标签和位置的重复项各 148 个，其发布耗时各不超过 0.7 毫秒。重复 ITE 缓存解释不了这段停顿。[早期线程栈][nw-profile] · [后期线程栈][nw-late] · [逐栈分类](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/profiles.json)

### 第六项修改与同根试验

`96c9722a` 将尚未证明的整数窄化范围交给既有的出口义务。对派生整数先尝试完整上界，仍未证明时，只有已经启用延迟区域查询、允许范围义务且能用 SMT 认证的事务才沿用这条路径。义务在加入正常续行条件之前冻结。新反例让两个 128 位整数相乘，同一范围检查在不排除溢出时返回 Sat，在排除唯一越界输入时返回 Unsat。两种情况根内均无需联合投影。新增代码没有探索数量限制或新配置项。[改动与测试](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/range-trial.patch) · [首个失败夹具](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/range-trial-red3.log) · [验证通过](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/range-trial-green.log)

本机 T64、程序／外限 900／1000 秒，同窗对比 `fe9be3cd` 与第六项修改。task 275 的根龄为 834／835 秒，最后快照为 371,700／463,042 步；第 323,441 步的义务为 199／200 项。原版在 323,516 步有长达至少 285 秒的连续相同快照，新版在同一位置的停留短于两次采样间隔或未被采到。耗时也有转移：367,618 步处，原版的连续相同快照跨度为 45 秒，新版为 285 秒。task 273 的根龄为 507／590 秒、最后快照 323,516／367,618 步；task 274 的根龄为 842／525 秒、最后快照 371,700／367,618 步。三根在本短窗内均未完成。比较这些步数时需同时读根龄。[逐根回边和快照][nw-trial]


<a id="pm-nonwrite-final"></a>

### 最终配对验收（`96c9722a`）


**STORE 1800 秒完成性未达标。** 最终提交与原始基线重新同步起跑。基线 81 个成功根，候选 32 个；按非写入口为 81／31。基线另有 3 个仅交付前缀的根。候选的三个长写根在截止前最后一次根快照均到达 691,033 步，在途分别约 1,486、1,646、1,742 秒。两边都只发布 partial DAG。81 个旧身份在本轮有 30 个共同成功、49 个仅基线成功、2 个两边均未独立启动。本轮基线成功根还包括旧清单外的 2 个身份。下表覆盖两侧实际启动的 94 个根身份及旧清单额外 2 个身份。

两侧都在同一组代码位置记录叶数、八项阶段计时及三种调用时间，正式提交包含六项通用修改。1800 秒和 600 秒两场沿用相同冻结输入、本机 T64 同步起跑和原外限。单个长写根的阶段观测来自本场自身。[基线和候选的对称探针][nw-pair-instrument] · [最终 STORE 命令及采样][nw-v2-store]

STORE 的 task 274 `translateDataAddr@6` 根内执行 8.27→16.62 秒，义务认证 15.53→4.10 秒，根总耗时 24.02→20.89 秒。共有 30 个成功根在两侧均交付 1 个正常叶，侧出口叶、错误叶均为 0。


#### STORE 的根与叶

两侧共有 30 个成功根，30 对得到两侧实际交付叶数。1→1 有 30 对。叶数增加 0 对，正常叶／侧出口叶／错误叶数量不同 0 对。义务和出口认证结果标签不同 0 对。

义务反例／出口可行性的具体标签中，30 对为 Unsat/Sat 与 Unsat/Sat。

- 基线取 1799.000 秒，下一采样 1800.000 秒。该采样时有 task 274 `translateAddrWithPBMT@13`（162.0 s），task 275 `translateAddrWithPBMT@13`（29.0 s）。缓存清单记录 `program-timeout`、7 条未完成路径。
- 候选取 1799.000 秒，下一采样 1800.000 秒。该采样时有 task 275 `vmem_write_addr@106`（1742.0 s），task 274 `vmem_write_addr@106`（1646.0 s），task 273 `vmem_write_addr@106`（1486.0 s）。缓存清单记录 `program-timeout`、3 条未完成路径。

下表列出任一侧根总耗时达到 15 秒的共有成功根。每格依次为根总耗时、根内执行、义务认证、出口可行性检查，单位均为秒。提交阶段另列在逐根 TSV。

|task|函数@PC · 次序|基线 s|候选 s|
|---:|---|---:|---:|
|273|`translateAddrWithPBMT@13` · 1|36.73/23.67/12.93/0.04|23.39/19.00/4.20/0.04|
|274|`translateAddrWithPBMT@13` · 1|36.89/23.65/13.11/0.02|27.27/18.79/8.32/0.02|
|275|`translateAddrWithPBMT@13` · 1|42.63/24.07/18.44/0.02|29.41/18.58/10.68/0.02|
|276|`translateAddrWithPBMT@13` · 1|36.31/22.72/13.47/0.04|22.14/18.69/3.27/0.04|
|273|`translateDataAddr@6` · 1|24.11/7.97/15.82/0.01|22.04/17.11/4.60/0.02|
|274|`translateDataAddr@6` · 1|24.02/8.27/15.53/0.01|20.89/16.62/4.10/0.01|
|275|`translateDataAddr@6` · 1|23.82/8.02/15.59/0.01|21.33/16.63/4.52/0.01|

[逐根 TSV][nw-v2-store-rows] · [认证与清单汇总][nw-v2-store-summary]


<details>
<summary>STORE 逐根叶数、执行和认证耗时（96 个根身份）</summary>

各列依次为基线／候选。叶数计正常续行、侧出口和实际提交的错误叶。拒绝、在途和未独立启动均用「—」表示叶数。执行与认证以秒计，认证包括义务认证和出口可行性检查。调用栈编号见表后。这张表也包括旧 81 根清单中两侧均未启动的身份。

|task|栈|函数@PC · 同址次序|状态|汇合后叶数|根内执行 s|认证 s|
|---:|---:|---|---|---:|---:|---:|
|273|2|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.011／0.007|
|273|21|`get_X@16` · 1|完成／完成|1／1|0.002／0.002|0.006／0.008|
|273|3|`vmem_write_addr@106` · 1|拒绝／在途 1486 s|—／—|—／—|—／—|
|273|3|`vmem_write_addr@218` · 1|拒绝／未启动|—／—|—／—|—／—|
|273|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／<0.001|<0.001／<0.001|
|273|16|`split_misaligned@11` · 1|完成／完成|1／1|0.095／0.095|<0.001／<0.001|
|273|17|`translateDataAddr@6` · 1|完成／完成|1／1|7.969／17.108|15.833／4.619|
|273|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|23.673／19.005|12.968／4.237|
|273|18|`translateAddrWithPBMT@13` · 2|未启动／未启动|—／—|—／—|—／—|
|273|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|273|19|`effectivePrivilege@17` · 2|完成／未启动|1／—|2.471／—|0.009／—|
|273|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.003|<0.001／0.001|
|273|20|`translationMode@2` · 2|未启动／未启动|—／—|—／—|—／—|
|273|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.354／—|0.008／—|
|273|5|`mem_write_value_priv_meta@25` · 1|完成／未启动|1／—|<0.001／—|16.359／—|
|273|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|11.442／—|—／—|
|273|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.139／—|18.664／—|
|273|8|`pmpCheck@80` · 1|完成／未启动|1／—|4.406／—|0.002／—|
|273|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.002／—|<0.001／—|
|273|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.032／—|0.011／—|
|273|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|273|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.081／—|16.211／—|
|273|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.117／—|<0.001／—|
|273|14|`range_subset@13` · 1|完成／未启动|1／—|0.004／—|0.009／—|
|273|15|`clint_store@18` · 1|完成／未启动|1／—|0.003／—|0.009／—|
|273|15|`clint_store@38` · 1|完成／未启动|1／—|2.859／—|18.306／—|
|274|2|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.01／0.008|
|274|21|`get_X@16` · 1|完成／完成|1／1|0.001／0.002|0.006／0.008|
|274|3|`vmem_write_addr@106` · 1|拒绝／在途 1646 s|—／—|—／—|—／—|
|274|3|`vmem_write_addr@218` · 1|拒绝／未启动|—／—|—／—|—／—|
|274|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／<0.001|<0.001／<0.001|
|274|16|`split_misaligned@11` · 1|完成／完成|1／1|0.106／0.107|<0.001／<0.001|
|274|17|`translateDataAddr@6` · 1|完成／完成|1／1|8.272／16.615|15.534／4.109|
|274|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|23.646／18.791|13.136／8.34|
|274|18|`translateAddrWithPBMT@13` · 2|在途 162 s／未启动|—／—|52.617／—|47.242／—|
|274|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|274|19|`effectivePrivilege@17` · 2|完成／未启动|1／—|2.503／—|0.009／—|
|274|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.005|<0.001／<0.001|
|274|20|`translationMode@2` · 2|完成／未启动|1／—|0.017／—|<0.001／—|
|274|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.387／—|0.008／—|
|274|5|`mem_write_value_priv_meta@25` · 1|完成／未启动|1／—|<0.001／—|16.036／—|
|274|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|10.909／—|—／—|
|274|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.134／—|17.611／—|
|274|8|`pmpCheck@80` · 1|完成／未启动|1／—|4.663／—|0.003／—|
|274|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.002／—|<0.001／—|
|274|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.033／—|0.008／—|
|274|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|274|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.016／—|16.39／—|
|274|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.116／—|<0.001／—|
|274|14|`range_subset@13` · 1|完成／未启动|1／—|0.004／—|0.008／—|
|274|15|`clint_store@18` · 1|完成／未启动|1／—|0.003／—|0.008／—|
|274|15|`clint_store@38` · 1|完成／未启动|1／—|2.7／—|17.912／—|
|275|2|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.011／0.008|
|275|21|`get_X@16` · 1|完成／完成|1／1|0.001／0.001|0.007／0.006|
|275|3|`vmem_write_addr@106` · 1|拒绝／在途 1742 s|—／—|—／—|—／—|
|275|16|`split_misaligned@6` · 1|完成／完成|1／1|0.002／<0.001|0.001／<0.001|
|275|16|`split_misaligned@11` · 1|完成／完成|1／1|0.105／0.108|<0.001／<0.001|
|275|17|`translateDataAddr@6` · 1|完成／完成|1／1|8.02／16.634|15.599／4.534|
|275|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|24.068／18.575|18.463／10.697|
|275|18|`translateAddrWithPBMT@13` · 2|在途 29 s／未启动|—／—|—／—|—／—|
|275|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|0.001／<0.001|
|275|19|`effectivePrivilege@17` · 2|完成／未启动|1／—|2.483／—|0.008／—|
|275|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／0.001|
|275|20|`translationMode@2` · 2|完成／未启动|1／—|0.053／—|<0.001／—|
|275|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|0.392／—|0.008／—|
|275|6|`checked_mem_write@6` · 1|交付前缀／未启动|2／—|11.334／—|—／—|
|275|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.135／—|18.049／—|
|275|8|`pmpCheck@80` · 1|完成／未启动|1／—|4.243／—|0.002／—|
|275|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.002／—|0.007／—|
|275|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.032／—|0.008／—|
|275|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.007／—|
|275|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.016／—|16.601／—|
|275|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.12／—|<0.001／—|
|275|14|`range_subset@13` · 1|完成／未启动|1／—|0.004／—|0.009／—|
|275|15|`clint_store@18` · 1|完成／未启动|1／—|0.003／—|0.008／—|
|275|15|`clint_store@47` · 1|完成／未启动|1／—|<0.001／—|0.009／—|
|276|1|`execute@886` · 1|未启动／完成|—／1|—／0.023|—／4.788|
|276|2|`get_X@16` · 1|完成／完成|1／1|0.005／0.001|0.016／0.005|
|276|21|`get_X@16` · 1|完成／完成|1／1|0.002／0.001|0.006／0.005|
|276|3|`vmem_write_addr@106` · 1|拒绝／完成|—／1|—／17.172|—／4.348|
|276|3|`vmem_write_addr@218` · 1|拒绝／未启动|—／—|—／—|—／—|
|276|17|`translateDataAddr@6` · 1|完成／完成|1／1|0.051／0.023|10.198／2.002|
|276|18|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|22.725／18.695|13.51／3.313|
|276|19|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|276|20|`translationMode@2` · 1|完成／完成|1／1|0.005／0.005|<0.001／<0.001|
|276|4|`effectivePrivilege@17` · 1|完成／未启动|1／—|1.966／—|0.007／—|
|276|5|`mem_write_value_priv_meta@25` · 1|完成／未启动|1／—|<0.001／—|11.654／—|
|276|6|`checked_mem_write@6` · 1|完成／未启动|1／—|0.437／—|13.128／—|
|276|7|`phys_access_check@5` · 1|完成／未启动|1／—|0.118／—|13.179／—|
|276|8|`pmpCheck@80` · 1|完成／未启动|1／—|3.426／—|0.003／—|
|276|9|`pmpReadAddrReg@42` · 1|完成／未启动|1／—|0.003／—|0.006／—|
|276|10|`pmpMatchAddr@15` · 1|完成／未启动|1／—|0.026／—|0.007／—|
|276|11|`pmpAddrMatchType_encdec_backwards@9` · 1|完成／未启动|1／—|<0.001／—|0.006／—|
|276|12|`pmaCheck@3` · 1|完成／未启动|1／—|0.011／—|11.836／—|
|276|13|`matching_pma_bits_range@22` · 1|完成／未启动|1／—|0.084／—|<0.001／—|
|276|14|`range_subset@13` · 1|完成／未启动|1／—|0.003／—|0.007／—|

|栈|从外层到父调用位置|
|---:|---|
|1|顶层|
|2|`execute@850/get_X_bits@15`|
|3|`execute@881/vmem_write@22`|
|4|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@3`|
|5|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7`|
|6|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20`|
|7|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1`|
|8|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1`|
|9|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@77`|
|10|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@78`|
|11|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@1/pmpCheck@78/pmpMatchAddr@13`|
|12|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3`|
|13|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3/pmaCheck@1/matching_pma@18`|
|14|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@1/phys_access_check@3/pmaCheck@1/matching_pma@18/matching_pma_bits_range@21`|
|15|`execute@881/vmem_write@22/vmem_write_addr@213/mem_write_value@0/mem_write_value_meta@7/mem_write_value_priv_meta@20/checked_mem_write@26/mmio_write@17`|
|16|`execute@881/vmem_write@22/vmem_write_addr@39`|
|17|`execute@881/vmem_write@22/vmem_write_addr@94`|
|18|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1`|
|19|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1/translateAddrWithPBMT@1`|
|20|`execute@881/vmem_write@22/vmem_write_addr@94/translateDataAddr@1/translateAddrWithPBMT@6`|
|21|`execute@881/vmem_write@4/ext_data_get_addr@3/get_X_bits@15`|

</details>


#### 最终提交的三个长写根

以下为最终 STORE 配对场的候选侧。前四个时间项按当前区域分摊，根之间并行。整数窄化、分支布尔化简和首次读取绑定是调用栈上的分项，彼此可能重叠。

|task|窗内根龄 s|其它执行／汇合 s|译址执行／汇合 s|PMP 执行／汇合 s|PMA 执行／汇合 s|未采样尾段 s|根内已结束 check|义务／出口认证|
|---:|---:|---:|---:|---:|---:|---:|---:|---|
|273|1486.0|848.1／2.2|75.9／11.2|302.8／212.9|15.9／17.3|0.0|0|未进入／未进入|
|274|1646.0|1018.9／2.2|73.1／10.9|297.5／211.5|15.4／16.6|0.0|0|未进入／未进入|
|275|1742.0|1116.7／2.1|75.8／10.5|294.5／207.4|16.7／16.7|1.0|0|未进入／未进入|

|task|窄化范围累计（第五项提交后／最终提交）|最终分支布尔化简 s／次数|最终首次读取绑定 s／次数|
|---:|---:|---:|---:|
|273|7 次 707.118 s／9 次 0.172 s|247.2／69,805|396.8／97,730|
|274|6 次 415.275 s／9 次 0.171 s|241.9／69,805|391.9／97,730|
|275|7 次 558.075 s／9 次 0.172 s|239.1／69,805|384.4／97,730|

两个 1800 秒窗口内每个根的起跑时刻不同。为对齐调用量，下表取同根、同一窄化调用次数下的最后一个两秒采样，显示截至该采样的累计窄化墙钟。

|task|累计调用次数|上一版 s|末版 s|
|---:|---:|---:|---:|
|273|5|314.798|0.079|
|273|6|422.072|0.114|
|274|5|319.134|0.076|
|274|6|415.275|0.110|
|275|5|319.280|0.075|
|275|6|429.054|0.111|

[最终阶段、调用与回边数据][nw-v2-clock] · [相同的双侧计时点][nw-pair-instrument]


最终源码的全库为 1,517 通过、0 失败、27 忽略。Sail 480 项通过，D2 的 6 项原 TODO 保留，486 格状态和叶数全部匹配，首轮运行后无需重试。I1–I8、限额前后穷举、零编码公告与 9 IR × 3 策略逐输入结果均与上表一致。MRET 用时 4.71 秒，0 错误，两种返回值齐全。[最终全库][nw-v2-lib] · [全部场景与 MRET][nw-v2-verify] · [27 组真值表][nw-v2-cli] · [输入成员][nw-v2-limits]

[nw-v2-store-rows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/v2-STORE-roots.tsv
[nw-v2-store-summary]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/v2-STORE-summary.json
[nw-v2-load-rows]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/v2-LOAD-roots.tsv
[nw-v2-load-summary]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/v2-LOAD-summary.json
[nw-v2-store]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_v2_STORE
[nw-v2-load]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_v2_LOAD
[nw-v2-clock]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/v2-write-clock.json
[nw-pair-instrument]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/measure-pair.py
[nw-v2-lib]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks_v2/isla-lib.log
[nw-v2-verify]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks_v2/verified.json
[nw-v2-cli]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks_v2/cli/summary.json
[nw-v2-limits]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/checks_v2/limits/domains.json
[nw-v2-profile]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_profile

#### LOAD 的根与叶

两侧共有 33 个成功根，35 对得到两侧实际交付叶数。1→1 有 33 对、2→2 有 2 对。叶数增加 0 对，正常叶／侧出口叶／错误叶数量不同 0 对。义务和出口认证结果标签不同 0 对。

义务反例／出口可行性的具体标签中，33 对为 Unsat/Sat 与 Unsat/Sat，2 对为 未记录/未记录 与 未记录/未记录。

- 基线取 599.000 秒，下一采样 600.000 秒。该采样时有 task 275 `vmem_read_addr@149`（526.0 s），task 278 `vmem_read_addr@149`（332.0 s），task 274 `vmem_read_addr@149`（287.0 s）。缓存清单记录 `program-timeout`、3 条未完成路径。
- 候选取 599.000 秒，下一采样 600.000 秒。该采样时有 task 275 `vmem_read_addr@149`（476.0 s），task 274 `vmem_read_addr@149`（229.0 s），task 278 `vmem_read_addr@149`（68.0 s）。外限内未见缓存清单。

下表列出任一侧根总耗时达到 15 秒的共有成功根。每格依次为根总耗时、根内执行、义务认证、出口可行性检查，单位均为秒。提交阶段另列在逐根 TSV。

|task|函数@PC · 次序|基线 s|候选 s|
|---:|---|---:|---:|
|274|`translateAddrWithPBMT@13` · 1|38.59/25.05/13.43/0.02|24.27/19.69/4.40/0.02|
|275|`translateAddrWithPBMT@13` · 1|38.74/25.02/13.58/0.02|93.80/19.46/74.16/0.02|
|276|`translateAddrWithPBMT@13` · 1|36.92/24.75/12.06/0.03|23.66/19.93/3.52/0.06|
|277|`translateAddrWithPBMT@13` · 1|37.36/24.96/12.25/0.05|23.22/19.57/3.47/0.04|
|278|`translateAddrWithPBMT@13` · 1|38.74/25.79/12.82/0.04|30.69/20.40/10.11/0.02|
|274|`translateDataAddr@6` · 1|25.19/8.74/16.27/0.01|21.79/17.46/4.16/0.01|
|275|`translateDataAddr@6` · 1|25.09/9.00/15.86/0.01|21.75/17.34/4.23/0.01|
|278|`translateDataAddr@6` · 1|25.35/8.37/16.44/0.01|22.07/17.45/4.45/0.01|
|276|`vmem_read_addr@149` · 1|27.87/10.54/15.07/0.01|128.01/121.66/3.92/0.01|
|277|`vmem_read_addr@149` · 1|28.08/10.71/14.99/0.01|134.42/127.84/4.20/0.01|

[逐根 TSV][nw-v2-load-rows] · [认证与清单汇总][nw-v2-load-summary]

<details>
<summary>LOAD 逐根叶数、执行和认证耗时（38 个根身份）</summary>

各列依次为基线／候选。叶数计正常续行、侧出口和实际提交的错误叶。拒绝、在途和未独立启动均用「—」表示叶数。执行与认证以秒计，认证包括义务认证和出口可行性检查。调用栈编号见表后。

|task|栈|函数@PC · 同址次序|状态|汇合后叶数|根内执行 s|认证 s|
|---:|---:|---|---|---:|---:|---:|
|274|8|`get_X@16` · 1|完成／完成|1／1|0.004／0.002|0.016／0.009|
|274|2|`vmem_read_addr@149` · 1|在途 287 s／在途 229 s|—／—|—／—|—／—|
|274|7|`split_misaligned@6` · 1|完成／完成|1／1|0.001／<0.001|<0.001／<0.001|
|274|7|`split_misaligned@11` · 1|完成／完成|1／1|0.106／0.094|<0.001／<0.001|
|274|3|`translateDataAddr@6` · 1|完成／完成|1／1|8.736／17.464|16.272／4.17|
|274|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.055／19.693|13.448／4.42|
|274|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|274|6|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／<0.001|
|275|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.01／0.008|
|275|2|`vmem_read_addr@149` · 1|在途 526 s／在途 476 s|—／—|—／—|—／—|
|275|7|`split_misaligned@6` · 1|完成／完成|1／1|0.002／<0.001|<0.001／<0.001|
|275|7|`split_misaligned@11` · 1|完成／完成|1／1|0.107／0.094|<0.001／<0.001|
|275|3|`translateDataAddr@6` · 1|完成／完成|1／1|9.004／17.343|15.863／4.239|
|275|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.02／19.457|13.601／74.181|
|275|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.003|<0.001／<0.001|
|275|6|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／<0.001|
|276|1|`execute@807` · 1|交付前缀／交付前缀|2／2|0.036／0.032|—／—|
|276|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.002|0.01／0.008|
|276|2|`vmem_read_addr@149` · 1|完成／完成|1／1|10.536／121.656|15.074／3.93|
|276|3|`translateDataAddr@6` · 1|完成／完成|1／1|0.038／0.024|10.198／2.477|
|276|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|24.748／19.935|12.09／3.577|
|276|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|276|6|`translationMode@2` · 1|完成／完成|1／1|0.005／0.004|<0.001／<0.001|
|277|1|`execute@807` · 1|交付前缀／交付前缀|2／2|0.04／0.03|—／—|
|277|8|`get_X@16` · 1|完成／完成|1／1|0.003／0.003|0.01／0.01|
|277|2|`vmem_read_addr@149` · 1|完成／完成|1／1|10.711／127.844|14.996／4.211|
|277|3|`translateDataAddr@6` · 1|完成／完成|1／1|0.034／0.027|10.146／2.626|
|277|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|24.965／19.571|12.3／3.509|
|277|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|0.001／<0.001|
|277|6|`translationMode@2` · 1|完成／完成|1／1|0.007／0.003|0.001／<0.001|
|278|8|`get_X@16` · 1|完成／完成|1／1|0.002／0.002|0.008／0.007|
|278|2|`vmem_read_addr@149` · 1|在途 332 s／在途 68 s|—／—|—／—|—／—|
|278|7|`split_misaligned@6` · 1|完成／完成|1／1|0.001／<0.001|<0.001／<0.001|
|278|7|`split_misaligned@11` · 1|完成／完成|1／1|0.106／0.1|<0.001／<0.001|
|278|3|`translateDataAddr@6` · 1|完成／完成|1／1|8.366／17.449|16.454／4.458|
|278|4|`translateAddrWithPBMT@13` · 1|完成／完成|1／1|25.791／20.397|12.859／10.133|
|278|5|`effectivePrivilege@17` · 1|完成／完成|1／1|0.003／0.002|<0.001／<0.001|
|278|6|`translationMode@2` · 1|完成／完成|1／1|0.006／0.006|<0.001／0.001|

|栈|从外层到父调用位置|
|---:|---|
|1|顶层|
|2|`execute@802/vmem_read@22`|
|3|`execute@802/vmem_read@22/vmem_read_addr@137`|
|4|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1`|
|5|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1/translateAddrWithPBMT@1`|
|6|`execute@802/vmem_read@22/vmem_read_addr@137/translateDataAddr@1/translateAddrWithPBMT@6`|
|7|`execute@802/vmem_read@22/vmem_read_addr@62`|
|8|`execute@802/vmem_read@4/ext_data_get_addr@3/get_X_bits@15`|

</details>

#### 两项负载的完成性与认证耗时

|负载／程序窗|版本|成功根|排除写入口后的成功根|在途|拒绝|DAG 清单|进程墙钟 s / 退出码|
|---|---|---:|---:|---:|---:|---|---|
|STORE 1800 s|基线|81|81|2|7|partial|1805.97 / 124|
|STORE 1800 s|候选|32|31|3|0|partial|1804.21 / 124|
|LOAD 600 s|基线|33|33|3|0|partial|615.57 / 124|
|LOAD 600 s|候选|33|33|3|0|无清单|— / 外限内未退出|

STORE 的基线／候选另有 3／0 个仅交付前缀的根，LOAD 双方各 2 个。两项负载的截止前后相邻采样均给出相同的独立根与前缀数。LOAD 候选的最后一次进程采样在 697 秒，700 秒外限内未生成 manifest；调度器在 710.90 秒结束清理，监督进程返回 124。该侧的根与叶从运行时交付事件核对。两个交付前缀均缺根级义务与出口结果标签。[LOAD 双侧产物][nw-v2-load] · [调度退出记录][nw-queue]

根内执行、义务认证和出口认证的墙钟见逐根表。以下汇总整场所有工作线程中已结束的 check，以及实际完成重放的义务批次；累计秒数可跨线程重叠。合并成功次数取到限前最后一次周期快照，包含内层区域。

|负载|版本|成功合并快照|已结束 check（次／s）|义务重放（批／s）|义务批中 check 总 s|
|---|---|---:|---:|---:|---:|
|STORE|基线|48431|219／7497.5|31／344.90|35.48|
|STORE|候选|96902|96／618.1|18／15.42|33.14|
|LOAD|基线|76133|139／1420.5|19／169.61|21.45|
|LOAD|候选|62753|135／1726.7|19／23.02|103.93|

在 LOAD 的 task 276／277，义务认证分别从 15.07／14.99 秒降到 3.92／4.20 秒，根内执行增至 121.66／127.84 秒。task 275 的首轮 `translateAddrWithPBMT@13` 则在义务认证上从 13.58 增至 74.16 秒。同一负载的耗时变化随根和阶段而异。

LOAD 两个读根在基线各走 44,486 步，候选各走 44,440 步，四次执行的查询数都是 3。候选在第 44,335 步留下的快照连续 90 秒未更新。各根最久的三个相邻诊断事件间隔合计 104.0、109.8 秒，基线各不足 3 秒。两端事件均为任务恢复，其间的工作仍需由线程栈定位。为覆盖这个区间，另取最终候选的原产品二进制跑一次本机 T64 LOAD，程序 240 秒、外限 300 秒，在 80 至 230 秒每隔 13 秒采栈。正式配对耗时仍取上表。[两侧事件][nw-v2-load] · [短窗采样命令](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/load_root_stacks/command.json)

#### 写根还慢在哪里

最终提交的 STORE 短窗采了 22 次线程栈（程序／外限 600／700 秒，实际 602.72 秒退出）。在区域执行器内的 56 个工作线程样本中，24 个正在把符号位向量的长度求成具体值，其中 19 个正在把候选输入代入路径断言；全部 19 个代入样本都来自求长度。整数窄化的这一层在末版为 0 个样本，在前一版的两个独立窗口分别为 17、13 个。末版另有 17 个样本经过分支布尔化简、15 个经过绑定首次读取，53 个经过原生化简；同一栈可以命中多项。第 308 秒的一条完整调用链从 `concrete_length`、`proven_symbolic_i128_in_scope`、`resolve_scalar_in_scope` 经候选组合枚举到 `Rewrites::narrow` 与原生化简。600 秒窗最后三个任务的快照分别为 367,618、367,618、326,790 步。这次采样覆盖根内早段，1800 秒场第 691,033 步之后的具体调用仍待定位。[实际线程栈][nw-v2-profile] · [第 308 秒样本](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/final_profile/stack-308.txt) · [按栈分类](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/profiles.json)

下一项通用修法可针对 `concrete_length` 只消费唯一长度的契约。先在当前逻辑臂内复用已有的、依赖前缀仍有效的长度上界；若完整上界只含一个值，且满足原有路径可行性与容量要求，直接交付该长度。多值或无证明时保留原有精确推导与按守卫重试，回滚和符号重绑定时撤销依赖。验收可数同一读长位置的联合投影，用两种可达长度、一个被守卫排除的长度及回滚重放核对成员和后态。三个写根的 848–1,117 秒属于“其它执行”整项，这次采样只定位了其中一条高频调用链。其可节约的比例还没有实测。正式版冻结在第六项修改，以便在四小时内完成同版本的完整配对和语义验收。

#### STORE 部分缓存按同一输入核对后态

用两侧各自生成缓存的二进制重新读入本轮的 STORE partial DAG，分别对同三份冻结样本执行 `--check-samples`。基线耗时 417.94 秒，候选耗时 117.56 秒，两侧进程均退出 0，两份 judge 报告均为 `completed=false`。表内依次为接纳路径数／后态一致路径数／后态不一致路径数。[冻结输入](../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/sample-3.jsonl) · [基线报告](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/store_semantics/baseline/judge-report.json) · [候选报告](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/store_semantics/candidate/judge-report.json)

|样本|冻结输入的预期结果|基线|候选|可核对的结果|
|---:|---|---:|---:|---|
|0|`Retire_Success`|1／1／0|0／0／0|基线复现正常返回及后态；候选缓存未接纳，缺候选后态。|
|1|`Memory_Exception(E_SAMO_Access_Fault)`|1／1／0|1／1／0|两侧均复现同一异常地址、异常种类和后态。|
|2|`Memory_Exception(E_SAMO_Page_Fault)`|1／1／0|0／0／0|基线复现页故障及后态；候选缓存未接纳，缺候选后态。|

样本 1 的结构化 `result`、149 个寄存器后态、内存后态（0 项）、ISA 状态及前态逐项相同。两侧 judge 均确认此输入的后态及守卫赋值唯一。候选可读的 `ret_val` 保留合并后多构造子的符号表达式，基线的文本只含访问故障构造子，两侧的内部守卫编号和赋值也不同；固定输入后的结构化值已核对。样本 0 和 2 说明本次候选 partial 在具体输入上的覆盖有缺口，当前证据无法判定它们在候选完整执行中的后态。[逐字段对照](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/store_semantics/fields.json) · [命令和 judge 输出][nw-sem]

#### 两个慢读根的线程栈

最终 LOAD 短窗运行 241.99 秒，采栈 12 次。每次从线程局部存储读取 Rust 线程号，与日志中的 task、根及执行阶段对齐；采样前后根或阶段变动的记录剔除。task 276 和 277 的 `vmem_read_addr@149` 分别取得 8 和 9 个根内执行样本，各有 7 个在 `concrete_length`，其中分别有 6 和 4 个进入有限域定义投影 `project_finite_definition`。两根在第 132 秒的样本都在状态汇合发布定义时首次读取绑定。task 275 首轮译址在第 80 秒的义务认证样本落在 `check_deferred_assertions_from` 的 Z3 带假设检查。LOAD 两个读根与 STORE 根内早段共同出现了求具体长度这一热点，可用同一个长度证明改动分别验证；两种负载的下层调用和耗时仍需分别计量。[逐样本调用栈、根和阶段](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/load_root_stacks/classified.json) · [线程与日志对账脚本](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/load_root_stacks/classify.py)

#### 调度收尾

本轮 22 个独立队列项均已确认退出，21 个正常结束，最终 LOAD 配对项触及外限。队列已关闭，controller 退出 0，本机预约为 0，未发现本轮遗留的工作进程。正式代码六项中文提交保存在私有分支 `perf/merge-complete-20261125`，最后为 `96c9722a`。STORE 完成性和 LOAD 同根速度仍未通过；本轮止于该候选，完整 DAG 及未覆盖输入的后态继续留待验证。[22 项运行记录][nw-queue] · [退出及进程核查](../../../../../.worktree/isla-merge-complete-20261125/artifacts/nonwrite-r2/closed.json)
