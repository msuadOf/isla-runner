# Path Merge 补完候选第二次独立复审

**结论：需修后合入。** 原字符串断言反例及其变体已通过。仍有一个正常输入会从零指令侧出口恢复后变成断言失败。另有一个合并策略缺口：即使普通 fork 限额实际碰不到，仅开启它也会让 I8 的正常终态从两组增至四组。

审查对象为 `perf/merge-complete-20261125@53618b88`。代码复审范围是上次评审点 `2b4fa7ad` 之后的 17 个修复提交。STORE 使用简报指定的独立基线 `isarch@0cf0ad42`，它与候选的共同祖先为 `e900dacf`。本轮仅在独立目录增加夹具和证据。[上次评审](result-merge-complete-review.md) · [本轮证据][ev]

## 合入前修复清单

1. **P1，零指令侧出口须保留原成员，或证明其后续可以安全共享。** 两个成员分别令 `first=false/true`，汇合后执行 `INSTR_ANNOUNCE(opcode)`。零编码退出，非零编码继续执行 `pessimistic_assert(first)`。输入 `(进入外臂, first, 执行公告, opcode)=(1,1,1,1)` 在关闭合并时正常，递归和平铺均报断言失败。另一个输入 `(1,0,1,1)` 本应失败，合并把这个失败扩到了两个成员。验收应逐个核对 16 个输入的终态类型，并检查零编码退出的 collector 回调次数。[测试夹具][extra] · [逐输入差异][zero]
2. **P2，去掉只因配置存在而放弃合并的条件。** 实际截断、采样和可观察的分叉历史须继续服从普通执行策略。可在成员历史不同但剩余程序可证明不会再触限时放行合并，或在合并帧内保留后续需要的逐成员历史。验收用同一 IR 比较不设上限和上限 100 万，另保留上限 0 的截断与采样测试。[配置、叶数及退出码][limits] · [逐输入守卫][domains]

## 原 P1 和零指令反例

用最终提交归档构建的 B64 `isla-property` 独立运行原 IR。沿用原 `off/recursive/flat` 配置，开启终态及断言导出。对每个导出的 SMT 守卫分别加入 `a=0`、`a=1`，用与候选配套的 Z3（构建号 `d6c9b4fbb`）求解。下表每格都是三种策略的结果。其他两个形参未参与计算。[生成及检查脚本][cli-script] · [27 组终态][cli]

|分支写入的槽|直接断言 flag|断言 AND(flag, switch)|断言 ITE(switch, flag, false)|
|---|---|---|---|
|字符串 `p/q`（原例）|一致|一致|一致|
|两位位向量 `01/10`|一致|一致|一致|
|布尔 `true/false`|一致|一致|一致|

每组恰有一条正常终态，返回 true，守卫只接纳 `a=0`；一条断言失败终态，守卫只接纳 `a=1`。`1c8f1d1e` 在顶层续行交付前检查余下的控制流；无法证明后继安全时保留原到达组。入口见 `region_merge/top_level_continuation.rs:222`，后继检查见同目录 `top_level_continuation/suffix.rs`。非字符串两行检验的是执行器对这些输入的实际结果。[顶层续行源码][top]

零指令反例走的是普通侧出口。启用 `defer_exit_check`、`partial_commit_prefix`、`partial_commit_control`，改用原中断夹具的分支形状。仅向归档源码的独立副本追加测试，生产代码与最终候选相同。三种模式都用公共 `start_single` 收集全部回调，再按具体输入与回调守卫求交。[夹具][extra] · [全部回调及守卫交集][zero-log]

|普通侧出口后的指令|关闭合并|递归|平铺|
|---|---|---|---|
|仅返回，统计零编码退出回调|2 次|1 次|1 次|
|仅返回，16 个输入的终态类型|全部各一次|与关闭合并一致|与关闭合并一致|
|断言 `first`，统计正常／断言失败的输入数（另有两个零编码输入退出）|13／1|12／2|12／2|

`53618b88` 在 `prefix_commit.rs:31` 阻止两种原因改走部分前缀交付，修到了原中断夹具。零指令也能从另一条路交付：`special_policy.rs:61` 选择普通执行，`executor.rs:3403` 只有中断遇到已有合并记录才返回错误。零指令可直接由 `side_exit::save` 发布已合并的成员；非零编码恢复后，悲观断言只要能找到一个假值，就把整个普通任务判为失败。应在**保存侧出口之前**保留或恢复各成员。单改前缀拒绝表覆盖不到这条路线。[调用分派][exec-src] · [侧出口保存][side] · [前缀拒绝][pref]

## 其余修复逐项复核

从 `53618b88` 最终归档的 release 单测二进制重跑与本轮修复相关的 15 项，15 项通过。下表注明各夹具实际检查的内容。新增零指令夹具单独按逐输入差异判定。[本轮定向日志][targeted]

|项目|复核结果|
|---|---|
|有序寄存器写迹|**原反例已修。** `9f2c9efc` 记录每次实际写入的寄存器、字段与值；可延后时按原顺序在出口发布。定向回归覆盖按输入不应有的写、兼容重复写的两个值及内存屏障前的写。见 `region_merge.rs:486`、`region_engine.rs:665`。|
|普通侧出口恢复后再出错|**原守卫已保留。** `d9f60f47` 按整条访存迹的绝对序号追加后缀。本地冻结与并行错误叶导入都走追加逻辑。实跑夹具将读、写、读三次访问序列化再恢复，逐一核对索引 0、2 的两个读取守卫的四种真假组合，目标错误回调一次。见 `frame.rs:419`、`region_engine.rs:139`、`parallel_arms.rs:372`。|
|侧出口回调与中断|**全臂移交与原中断反例已修。** `56c5704b` 标记已全部移交的空前沿，普通 collector 只收到实际任务。全写侧出口、不透明读写回调、触发中断及零编码单成员夹具均通过。`53618b88` 的中断夹具在 16 个输入上各覆盖一次，复位回调两次。多成员零指令另见 P1。|
|普通限额|**耗尽时的处置已修，未触限时仍影响分组。** `efcc3c8d`、`a799acb7`、`76d3049f` 调整分叉判定顺序及成员历史处理。上限 0 的截断／采样、嵌套分叉的采样签名、深度错误回调均通过。未触限的独立实测见下节。|
|四成员循环出口|**已得到可证明的最少两组。** `e4b65533` 在缺少兼容性证明时保留原始到达项，闭合后统一分组。夹具中的冲突边为 0–2、2–3、3–1，一组不可能，分成 {0,3}、{1,2} 可行。实跑关闭合并有 4 条，递归、平铺均为 2 条，并逐输入核对循环出口。证明范围为这个已闭合前沿。|

## 限额与失败传播

对 `isla-lib/src` 用 `rg` 核对了旧预算字段及原因名，并在 `executor.rs`、`executor/region_engine.rs`、`executor/region_merge*` 追踪 `tracks_policy_forks`、`has_sampled_branch`、`max_path_depth`、`max_backjumps_per_loop`、`pc_limit` 和超时出口。

- **区域专用预算已移除。** `step_budget/max_merge_depth/max_fragments` 在配置解析时被拒绝；旧原因名和统计字段留在分类、诊断或测试中。未发现对应的运行时扣费或以余额决定区域准入的分支。并行臂最小指令数与成本比决定是否派给另一线程，可选布尔证明的 `bool_proof_rlimit` 约束一次证明。[配置][config] · [并行臂][parallel]
- **普通限额仍参与能否合并。** `execution_limits.rs:471` 在设置路径 fork 上限时就使 `tracks_policy_forks()` 成立。`region_merge.rs:704` 据此限制未经普通 fork 记账的局部拆分；`region_engine.rs:865` 对使用不同历史对象的两帧要求后续是简单返回，否则可报 `SamplingState`。`region_merge.rs:2522` 还会关闭循环出口的提前折叠，原成员仍可在闭合时重新分组。深度与回跳历史不同时的兼容性检查，以及 PC 限额寄存器被写时的保护，分别见 `region_engine.rs:906–919`。[区域分派][region] · [成员兼容性][engine]
- **Limit 和 SemanticPolicy 都仍可向父层传播。** 例如真实回跳要具体化时可在 `executor.rs:2630` 发出 `LimitSampling`；截断侧出口无法保存时也会发出 `LimitTruncation`。内层常规拆分明确排除这些原因及 `SymbolicAssertion`。中断原回调需要已汇合前的状态时会拒绝直接交付，嵌套层可返回错误，顶层 Adaptive 可转普通重放。路径墙钟和带中断载荷的原生求解失败也有原处理策略。向父层返回拒绝本身不说明输入丢失，P1 的结论来自实际终态差异。[分叉处理][exec-src] · [回滚和重放][region]

额外 CLI 检查仅改变 `max_forks_per_path` 和其截断策略。不设上限与上限 100 万的两组实际均正常结束，逐输入的正常守卫完整且互斥。递归和平铺得到相同的下表。[实测配置及叶数][limits] · [各组输入域][domains]

|场景|不设上限|上限 100 万|上限 0，truncate|
|---|---:|---:|---|
|I7，1 位输入|1 组|2 组|0 条正常叶，PC 14 截断|
|I8，2 位输入|2 组|4 组|0 条正常叶，PC 17 截断|
|I3，3 位输入|1 组|4 组|0 条正常叶，PC 20 截断|

## STORE 截窗逐根对账

**少的三个译址根在原窗口结束时仍在执行。** 按 `merge_root_start/end` 的 origin 和 PC 计数，再按同场的 attempt 配对；跨场匹配 task、origin 及调用栈 `execute@881 → vmem_write@22 → vmem_write_addr@94`。基线 33 启动、30 成功、3 拒绝；候选 31 启动、27 成功、0 拒绝。其余成功根数量一致。候选最后的快照（`snapshot=21`）仍列着下表三个独立 attempt。[原窗口及复跑逐根证据][roots]

|task|基线 `@6`|候选 600 秒的 attempt 与状态|同候选复跑的 attempt 与成功耗时|
|---:|---|---|---|
|273|成功|33845，在 `_get_Mstatus_MPRV@3`，31 步|35052，76.67 秒|
|274|成功|31104，在 `range_subset@13`，44,013 步|30562，78.28 秒|
|275|成功|32317，在 `pmpMatchAddr@15`，25,878 步|30392，94.55 秒|
|276|成功|30392，已成功|30563，13.87 秒|

选择延长同一场景的整程序观察窗，以保留真实的分叉、调用栈和调度。通过 scheduler 提交到本机 `public-Super-Server`，沿用冻结的 `isarch`、`rv64d.ir`、原 `scenario.toml`、`-T 64` 和单路径 `--timeout 3600s`。程序窗口 1140 秒，提前终止后给子进程 12 秒清理，scheduler 外限 1180 秒。原窗口已经有三个独立启动记录，延窗后同源四根各自成功，足以区分推迟与丢弃或被另一根吸收。[完整命令][cmd] · [调度记录][sched]

首次提交在采集阶段退出 1，未留下目标根，未计入结果。调整采集器为只读取完整的根结束日志行，并单独记录采集异常；原次退出未保留 Python 错误栈。重提的 `merge-complete-review2-store-20261125-b` 在 1016.68 秒见到第四个成功根，按预定条件发送 TERM，scheduler 返回 0。此时共 34 根启动、32 根成功。task 276 的 `vmem_write_addr@106` 在原候选窗口已经通过原先的 @135 准入拒绝点，停在认证阶段；这次还录到该写根成功结束，耗时 73.83 秒。写根单独记账。共享机上的一次延窗能确定这四个根的去向，整条 STORE 的完成时间及两小时重入性能仍未验证。[提前停止记录][exit] · [原始日志][raw]

**复现零指令检查。** 取 `53618b88` 的独立源码副本，将夹具追加至该副本的 `isla-lib/src/executor/tests/region_special_policy_tests.rs`，构建 `cargo test --offline --locked --release -p isla-lib --lib --no-run`。直接运行生成的测试二进制，参数为 `--exact executor::tests::region_merge_tests::special_policy_tests::review2_zero_announcement_after_two_members_join --nocapture --test-threads=1`。将 stdout 保存为 `zero-observed.log` 后运行同目录的 `zero-check.py`；只要有任一具体输入的终态类型与关闭合并不同，比较器就返回 1。[夹具][extra] · [比较器][zero-check]

[ev]: ../../../../../output/merge-complete-review2-20261125/
[extra]: ../../../../../output/merge-complete-review2-20261125/review/extra.rs
[zero]: ../../../../../output/merge-complete-review2-20261125/review/zero-summary.json
[limits]: ../../../../../output/merge-complete-review2-20261125/review/limits/summary.json
[domains]: ../../../../../output/merge-complete-review2-20261125/review/limits/domains.json
[cli-script]: ../../../../../output/merge-complete-review2-20261125/cli/check.py
[cli]: ../../../../../output/merge-complete-review2-20261125/cli/summary.json
[top]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_merge/top_level_continuation.rs
[zero-log]: ../../../../../output/merge-complete-review2-20261125/review/zero-observed.log
[exec-src]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor.rs
[side]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_merge/side_exit.rs
[pref]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_merge/prefix_commit.rs
[targeted]: ../../../../../output/merge-complete-review2-20261125/review/targeted.log
[config]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/config/path_merge.rs
[parallel]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_merge/parallel_arms.rs
[region]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_merge.rs
[engine]: ../../../../../.worktree/isla-merge-complete-20261125/isla-lib/src/executor/region_engine.rs
[roots]: ../../../../../output/merge-complete-review2-20261125/review/store-roots.json
[cmd]: ../../../../../output/merge-complete-review2-20261125/store-retry/command.json
[sched]: ../../../../../output/merge-complete-review2-20261125/review/scheduler.json
[exit]: ../../../../../output/merge-complete-review2-20261125/store-retry/exit.json
[raw]: ../../../../../output/merge-complete-review2-20261125/store-retry/raw.log
[zero-check]: ../../../../../output/merge-complete-review2-20261125/review/zero-check.py
