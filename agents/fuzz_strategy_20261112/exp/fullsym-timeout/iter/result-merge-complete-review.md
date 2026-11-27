# Path Merge 补完候选独立复审

**结论：暂缓合入 `2b4fa7ad`。** 开启递归或平铺合并后，有一个本应正常返回的输入被交付成断言失败。另有有序写迹多出写事件、普通侧出口恢复后可能丢失访存守卫的问题。区域专用的三种预算已移除，但普通限额仍参与能否合并的判断。最少组数的证明只覆盖交给规划器的当前成员，四个循环出口已有可复核的反例。

审查范围是 Isla `e900dacf..2b4fa7ad` 的九个提交。下文源码行号相对于[候选工作树](../../../../../.worktree/isla-merge-complete-20261125/)，实验目录相对于该树的 [artifacts](../../../../../.worktree/isla-merge-complete-20261125/artifacts/)。逐项验收采用[清单最上方的收口表](result-merge-complete-list.md)，历史阶段的数字按各自版本读取。

## 按严重度排列的问题

### P1　最后一次使用字符串后合并，能把正常输入变成断言错误

**已复现。** 一位输入 `a=0` 选择字符串 `"p"`，`a=1` 选择 `"q"`。先计算 `flag = (label == "p")`，再执行 `pessimistic_assert(flag, "must be p")`。对照与候选用的是相同 IR 和配置，只切换执行策略。

|程序与策略|正常终态|断言失败终态|
|---|---|---|
|候选，关闭合并|1，守卫 `a=0`，返回 true|1，守卫 `a≠0`|
|候选，递归、平铺分别运行|两者均为 **0**|两者均为 1，错误覆盖全部输入，导出的守卫为空|
|早于基点的 `ee7db87e` 留存程序，三种策略|每种均为 1，守卫 `a=0`|每种均为 1，守卫 `a≠0`|

`isla-lib/src/executor/region_merge/top_level_continuation.rs:76` 只检查字符串槽之后是否还会被读取。第 222、247、263 行移除旧槽、汇合各组并恢复带守卫的字符串。比较结果 `flag` 仍然存活，其取值已是符号布尔。接下来的普通悲观断言只要在当前任务找到一个反例，就终结整个任务（`isla-lib/src/primop.rs:398`）。`isla-lib/src/executor.rs:3061` 的推演内断言保护在根交付之后不再生效。引入这段顶层续行的是 `2b4fa7ad`。建议在该类消费者前保留原成员域和检查点，按原路径分别处置。最小可回退修法是先禁用这类提前交付单组的续行，直到能证明后续消费者允许这样合并。

**复现方法。** 使用 `artifacts/final-release-regression/scenes/I3-fewest-paths-equivalent-fragments/B64/model.ir` 的声明与初始化部分，添加下面的外部声明，并用下列函数替换原 `zprop`。实际复审用匿名内存文件提供 IR 和接收 JSON。运行 `artifacts/final-release-regression/bin/isla-property -A <IR> -p prop -T 2 -C <同目录的 off.toml、recursive.toml 或 flat.toml> --print-paths --scenario-observations --observe-assertion-failures --dump-paths <正常及错误终态 JSON> --dump-assertions <断言 JSON>`。每次外限 30 秒。该观测模式下三种运行均退出 0，须检查正常叶数和断言守卫。

```text
val zmy_assert = "pessimistic_assert" : (%bool, %string) -> %unit
fn zprop(za, zzz, zw) {
  zlabel : %string `0;
  zflag : %bool `0;
  zswitch : %bool `0;
  zswitch = zeq_bits(za, 0b0) `0;
  jump zswitch goto 7 `0;
  zlabel = "q" `0;
  goto 8;
  zlabel = "p" `0;
  zflag = zeq_string(zlabel, "p") `0;
  zresult : %unit `0;
  zresult = zmy_assert(zflag, "must be p") `0;
  return = true `0;
  end;
}
```

### P1　写在新汇合点时，不透明回调能看到已合并的操作数

给上例的两臂分别加上 64 位地址赋值，`"p"→0x1000`、`"q"→0x1001`。字符串比较后立即调用 `platform_write_mem((),64,address,1,0x5a)`。**实际观测**为普通模式及旧程序的两种合并模式各有两条写迹，地址分别是两个具体值。候选的递归和平铺各有一条写迹，地址都是符号 `k!9`。此探针使用默认内存，直接返回写原语的未约束布尔，property 均退出 1；这里对照的是写事件。

对普通符号 RAM，两地址可以由守卫解释。对仓库已支持的回调，操作数表示会改变结果。现有 `ConcreteAddressWrites` 回调明确将写结果约束为 `matches!(address, Val::Bits(_))`（`isla-lib/src/executor/tests/region_admission_tests.rs:470`）。把它接到上述输入，按 `isla-lib/src/memory.rs:1203` 的分派，普通两臂返回 true，合并帧会返回 false。此回调组合是源码推导；上段的地址表示差异已实跑。写位于顶层新汇合点时，执行在写之前暂停并提交（`top_level_continuation.rs:98`、`:247`）。`region_merge.rs:518` 只预检活动区域内的写，故 `region_merge/side_exit.rs:55` 的不透明回调保护碰不到这条指令。已有绿色夹具把写放在外层区域内部，能触发保护。建议把操作数表示纳入提交条件；遇到此类回调，保留原成员直至写完，覆盖区域内和汇合点紧随其后的两种写法。

### P1　严格有序写迹会给一个输入补上它从未执行的写

候选自己的夹具给出了完整输入。`isla-lib/src/executor/tests/region_global_state_tests.rs:1249` 第一轮取 `first=b, second=a`。外层为假、内层为真时，普通执行只写一次 `b=true`；接受的单组却按 **b、a、c** 发布三次写。初值均为 false，后两次即使写回原值，也属于 collector 可见的额外事件。`region_engine.rs:1150` 取写集合与顺序边的并集，`:663` 逐寄存器无条件发布 `WriteReg`。第 1279–1289 行的测试检查返回值、寄存器后态和合并后的统一顺序，未逐输入核对写事件的存在性。独立重跑该用例通过，因此通过本身也能复核上述差别。

并集发布在基点已存在，本次读写偏序改动扩大了能进入同一组的写序组合，且新增用例把这种输出列为通过。建议在有序模式、特别是缓存不能编码写守卫时，要求可观察写足迹和次数一致才合并。若使用带守卫的写事件，还需要逐输入投影和缓存往返验证，再承诺等价。

### P1　普通侧出口再次遇到错误时，样本可能失去先前的访存守卫

**源码反例。** 前一个区域内只有 `b=true` 读取地址 X，两臂汇合，然后从未版本化写的侧出口恢复普通执行。让后续另一个区域的一臂触发可交付的断言失败，设置 `partial_commit_prefix=false`。写侧出口在 `region_merge/side_exit.rs:98` 把读取 X 的条件保存在帧内；后面的错误冻结在 `region_engine.rs:126` 用新快照的守卫**覆盖**原表。新快照从已有访存数开始编号，只收本事务后缀（`isla-lib/src/smt/transaction.rs:798`）。若 X 的条件只在首次侧出口快照中，导出错误样本时，`b=false` 也会保留对 X 的读取。样本收集使用记录与帧的守卫表，只有打开前缀选项才从主迹补录（`src/isarch/samples.rs:324`）。

后一次冻结逻辑原用于终态；本次新增了携带该表、还能继续执行的普通任务。建议本地及远端错误冻结都继承先前守卫，再按绝对访存序号追加新守卫（远端见 `region_merge/parallel_arms.rs:364`）。加一条“侧出口→另一区域错误→样本/缓存恢复”的逐输入对照。现存读序缓存夹具未覆盖这条链，本次未单独运行该组合。

### P2　所有臂都从普通侧出口继续时，会额外交付一个 Dead 回调

**源码反例。** Adaptive 下两个符号分支各有一条独立的未版本化 RAM 写，写后跳到同一个正常出口。内存无不透明回调，未配置路径深度限额。普通执行有两个正常完成回调。两臂均成功保存写前状态时，`executor.rs:2435` 为每臂入队并返回 `Run::Dead`，空的正常前沿在 `region_engine.rs:561` 返回根 Dead。`region_merge.rs:1089` 只在配置深度上限时为这种情况撤回候选。两条普通任务仍被发布（`region_merge/delivery.rs:42`），根的 Dead 也由 `executor.rs:2754`、`:4066` 交给公共 collector。会计数或追加日志的调用者可观察到第三次回调。property 路径收集忽略 Dead（`src/property/paths.rs:437`），单看正常叶数发现不了。建议复用其中一个普通续行作为当前执行，或在调度器内部消费“所有臂均已移交”；用计数 collector 同时核对两次写和全部回调。

### P2　普通限额和内层失败仍可撤销父区域

区域自身的步数、嵌套深度和共享片段余额已删除；旧键在 `config/path_merge.rs:112` 和 `config.rs:1962` 被拒，正值、零以外的旧用法及 `-1` 的覆盖见 `config.rs:2877` 附近的测试。历史原因枚举仍可读取。普通 fork、回跳、路径深度、PC、百分比或区域限额只要**配置存在**，`region_merge.rs:637` 就关闭循环折叠或局部拆分，`:1495` 关闭波前，`top_level_continuation.rs:22` 关闭顶层续行。例如给内层 Off 的原夹具加一个实际到不了的 `max_forks_per_path=1000000`，`executor.rs:2728` 的父内拆分被禁用，`:2735` 返回 `PolicyOff`。这已经影响“能否合”，无需等到第一次真实截断。

反方向也有缺口。普通 `on_branch_fork` 检查总 fork 数（`execution_limits.rs:750`、`:892`），调用在 `executor.rs:2763`。可表示的符号菱形可从 `:2738` 先进入合并，成功后 `:2753` 直接继续。在限额已用尽、处置为 truncate 时，普通路径应截断，该菱形仍可完成。这个调用顺序沿袭基点；清单所称的普通策略不能据此签收。建议在原分叉处按原始成员计数、签名决定其去向，再对确实获准继续的成员分组，移除只检查配置存在性的闸门。

|内层失败类别|实际处置及具体缺口|
|---|---|
|Limit|单独路径深度覆盖部分 Jump/Goto/Call。加上 fork 限额就跳过 `policy_exit.rs:50` 的局部出口；真实采样、混合截断从 `executor.rs:2588`、`:2597` 或 `:2779` 拒绝，`region_merge.rs:1162` 排除普通拆分。|
|SemanticPolicy|无显式限额的内层 Off、有正常兄弟的 Exit 和部分 Arbitrary 已能局部处置。触发中断或零指令在 `executor.rs:3315`、`:3352` 仍走拒绝；已汇合的悲观断言在 `:3065` 拒绝，根义务发现反例在 `region_merge.rs:1031` 回滚。建议保留触发指令、已求值操作数和成员域，由普通处理器执行一次。|
|StateIncompatible，含 StateEffect|预检遇无版本五参数写可保存本臂；不纯读、其他写效应及已累计出口后遇另一种循环继续形状仍有 `region_merge.rs:529`、`:577`、`:2497` 的错误出口。若没有可用的局部切点，父臂重新遇到该指令可一路回滚。建议为需要普通执行的成员保留写前或读前帧，不透明效应按原成员执行。|
|Indeterminate|有限域未知和延后查询的部分拒绝可从完整 Jump 恢复。原生查询带错误载荷时，本地处理仍取决于选项及是否已回滚（`region_merge.rs:1138`）；默认失败策略及全局中断仍可上行。不能把 unknown 当成可达证明。|
|结构不支持|普通内层 Jump 的结构拒绝可以拆成互补片段。具体值消费者遇回边或内层区域分析失败会从 `region_merge.rs:2574` 直接返回错误。应把原控制位置和父边界带回本层。|
|NeedsConcretization|有互补操作数的部分 RetryOperand 能局部重试。`region_merge.rs:2602` 排除已有 split 的情况，`:2629` 仅对指定原因返回普通重试，其余内层错误仍上行。应保留完整操作数域和该次求值状态。|

这些错误最终可走 `region_merge.rs:1127` 回滚、`:1263` 向父层返回；顶层 Adaptive 恢复普通分叉。测试覆盖的无副作用拒绝及区域内不透明写重放保住了原路径。Force 的退出 86、真实墙钟到期及原生求解器中断另有契约。并行最小指令数、入口成本比、错误叶批大小属于调度（`config/path_merge.rs:91`、`region_merge/parallel_arms.rs:219`），不能解释上述未触限即拒绝的例子。

### P2　四个实际循环出口仍是三组，最少只需两组

`region_engine.rs:321` 成功合并最后两项后只保留合成帧；`region_merge.rs:2225` 虽在闭合时再规划，原始成员已无法重配。保留的夹具让第 0、1、2、3 轮出口仅有三条冲突边 `(0,2)、(2,3)、(3,1)`。先配 0、1 最终得三组；改配 **{0,3}、{1,2}** 即为两组，任一冲突边给出下界 2。红测记录实际 3、期望 2。建议保留可展开的合并树，闭合时重划；已有退出前沿和历史共享回归也应同时满足。此例是有限闭合输入，可以直接验证。[反例](../../../../../.worktree/isla-merge-complete-20261125/artifacts/region-loop-original-members-repro.rs) · [红测](../../../../../.worktree/isla-merge-complete-20261125/artifacts/red-loop-original-members.log)

## 收口表其余项目逐项核对

|收口项目|源码、验证和可签收范围|
|---|---|
|预算与普通策略|`executor.rs:2949` 允许活动区域运行原 Assume；内层 Off 和单一深度的测试位于 `executor/tests/region_policy_exit_tests.rs:106`、`:146`。三个区域预算删除成立，通用策略隔离见上。|
|STORE 准入、别名、新鲜符号|仅从已初始化的布尔形参取事实；特化否决不写通用负缓存，有具体实参时绕过缓存的效应拒绝（`region_merge.rs:849`、`:890`、`:913`）。`ir/regions/constants.rs:50` 移除被取地址或重赋值的槽，遇入参引用的间接目的地即放弃证明，第 76 行保留未知两边；逐指令预检仍在。配置的 Uninit 闭包按身份和实际类型表验证（`config.rs:1370`、`:1418`，`executor/region_summary.rs:283`），枚举及含枚举的实际展开类型保守拒绝；联合体标签域和回滚有测试（`config.rs:2489`，`primop_util.rs:808`）。别名红测、布尔实参交替调用及回滚证据支持这三项。|
|STORE 写屏障|夹具逐输入证明可写域为 `in0 ∧ in2`，地址为 `in1 ? 0x1001 : 0x1000`、数据为单字节 `0x5a`。5 条普通叶变 2 组成立（`region_admission_tests.rs:389`、`:412`）。**翻译 2→1 的对照是旧合并重放→新合并**，旧基点红测明确实际 2；关闭合并本来就是 1。普通→新合并的写执行数是 2→1。已重跑该夹具和区域内不透明回调夹具。真实 STORE 默认版本化内存使用另一条执行路径。见 `artifacts/red-store-e900-side-exit.log:45`。|
|Carbon 1、10，规划与证书|`region_engine/join_groups.rs:284` 用严格槽位冲突给下界；`:337` 按成员数和最早成员排序，枚举每次折叠的两个方向；`:429` 比较上下界或搜索，`:529`、`:678` 核对构造组数并输出证明。四成员左右合成及构造子夹具在 `region_join_plan_tests.rs:504`、`:544`。10/64 成员的 9/63 次是 fold 次数，均得到两组。成立条件是固定表示、同一基帧及交入的原成员齐全。证书先于根的可达认证，不能证明所有可达输入上最终叶数最少。|
|Carbon 2、4，波前和正常延续|`region_engine/organizer.rs:14`、`region_merge.rs:1397`、`:1536` 检查无环次序和动态帧身份，`ir/regions.rs:759`、`region_merge/normal_continuation.rs:67` 汇集提前返回前仍会继续的成员。六菱形 helper 的 65→1、公共观测 126→6 和合并历史数为夹具范围（`flat_region_merge_tests.rs:130`）；提前 End 的共享尾块有独立夹具（`region_normal_continuation_tests.rs:5`）。|
|Carbon 3、7，侧出口与义务|`smt/deferred_assertions.rs:350` 按逻辑臂挑选义务，`region_merge.rs:744` 在分组认证时单独删 UNSAT 组；只在相应认证模式下执行（`:1045`）。单一普通成员的悲观断言有八个具体输入对照（`region_obligation_tests.rs:94`）。I9 的正常叶数 4/1/1 均覆盖同样 12 个输入，退出 3；`policy-I9/semantic.log` 核的是正常域，错误回调的类型和域另由 Rust 夹具验证。通用错误叶和全侧出口仍有上述反例。|
|Carbon 5、6，顶层任务与值|I7、I8、I3 在两位宽的夹具分别达 2/1/1、4/2/2、4/1/1。公开帧按求解模型读回字符串有专测（`top_level_continuation.rs:295`）。`region_engine.rs:779` 识别立即覆盖；顶层续行只在公开交付前生效。未来消费者、跨已发布任务和原始成员域均不在其保证内，见首个 P1。|
|Carbon 8，访问顺序与缓存|`region_merge.rs:145` 保存真实先后边，`region_engine.rs:837` 在有序且无法保留读守卫时要求读取相同。新夹具用 `TracePlan → LinkedSegment → TraceReader` 验读迹往返；旧格式丢读守卫，开启缓存收集时改为分组（`region_global_state_tests.rs:1110`、`:1190`）。支持所测读序、真实逆序分组；写事件存在性及连续侧出口的访存投影须单验。|
|Carbon 9、循环报告 6|共享 let 表走指针相等快路，End 继续处理局部整数清除（`region_engine.rs:875`）。16 轮夹具计的是访问槽次数 8576→320，约 26.8 倍（`region_loop_exit_tests.rs:388`）；没有据此推算整条 LOAD 提速。闭合重规划有实现，四出口反例仍开放。|
|循环报告 4、5|`region_engine.rs:27` 的分支臂携带祖先守卫；有限域稀疏代入与 `smt/finite_domain/rewrites.rs:176` 的 narrow 沿用既有机制。本区间没有新增跨轮锚点索引或完成五个 LOAD 长根的证据。|

对无界程序，预测另一条路径是否最终到达同一出口可以编码停机问题；已发生的公共回调也无法撤销。这些边界均不能免除四成员有限反例。各层叶数只有在组的组合确实可达且彼此不能继续合并时才相乘，例如内外层用同一个布尔条件时只会出现两种组合。

## STORE 的 27 个根、退出 137 和既有 property 失败

同一 rv64d.ir、本机 T64、单路径 3600 秒，监督命令 `timeout -k 20s 600s`。重新用 `artifacts/count-store-roots.py` 读取 JSON，并按 `(task, origin.function, origin.pc)` 对账。各行的目标拒绝均指 `vmem_write_addr@135`。

|STORE 对照|成功根|目标拒绝|task 273 译址启动/结束|退出|
|---|---:|---:|---:|---:|
|真正基点 baseline-STORE|30|3|1/1|124|
|追加前 final-STORE|29|2|1/1|124|
|实参特化|32|0|1/1|124|
|加局部侧出口|31|0|1/1|124|
|收口 closeout-STORE|27|0|1/0|137|

与 29 相比，收口少了 task 273 的 `translateAddrWithPBMT@13`、task 273 和 274 的 `translateDataAddr@6` 三次成功结束，多了 task 276 的 `vmem_write_addr@106` 一次成功。task 273 首个翻译在收口日志结尾仍在途，各窗口均无额外启动。两次峰值 RSS 为 5,295,828→4,989,764 KiB，退出时间 600.95→620.56 秒。137 与监督器在 600 秒发 TERM、20 秒宽限后强杀吻合，日志末尾被截断，未见 Rust panic。日志没有记录信号发送者、收尾线程栈或 OOM 事件，无法归因到特定提交或排除所有外部因素。**窗口内完成数下降是实测，整场性能不退步未签收**；共享负载可能影响进度，两边均无完整 DAG。短于 600 秒的重复运行触发不了这个收尾边界，故此次直接对账原始日志。对应 LOAD 是追加前 46→收口 47 个成功根，均退出 124。

独立 property 的两个失败**确实早于本分支**。确认 `ee7db87e` 是 `e900dacf` 的祖先，并用其留存程序和候选程序读取收口实验相同的两个 IR。命令为 `isla-property[129] -A <用例>.unsat.ir -p prop -T 2 -C configs/plain.toml`，仅 `linearize_slice` 加 `-L lin`。两个版本 × 两个位宽 × 两个用例，八次均输出 `fail`、退出 1。当前套件汇总是两位宽各 166 通过、2 失败。此结论只确认失败既有。[祖先原始日志](../../../../../.worktree/isla-pg-entry-20261124/artifacts/baseline-suite-recheck.log) · [收口套件日志](../../../../../.worktree/isla-merge-complete-20261125/artifacts/final-release-regression/property.log)

**版本证据边界。** 本次只读，使用留存 release 程序与测试二进制，未重新构建。收口套件的 `commands.json` 记录构建工作区当时的 HEAD 为 `93742ae3`；后续功能随后才分提交，其工作文件差异未随该清单保存。因此 474 项场景通过、库测试 1443/303 通过及 MRET 两条路径可作为留存运行结果，不能独立证明它们来自干净的最终 HEAD。上面的阻塞项均已核对最终提交的源码，并分别标明实跑与源码推导。复审仅写本报告。
