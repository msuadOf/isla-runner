# Path Merge 实施与复审记录

**I7 达到 1 条正常叶，I8 仍有 4 条，I9 仍有 2 条正常叶。全库 release 已通过，整项尚未验收。** 基线为 Isla `e900dacf`。代码位于独立工作树 `.worktree/isla-merge-complete-20261125` 的 `perf/merge-complete-20261125` 分支。下文的 `artifacts/` 相对于此工作树。[审查清单与 Carbon 设计对照](result-merge-complete-list.md)

## 实施范围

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

### 交付决定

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
