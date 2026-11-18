## PMP 条目数 0/2/4 诊断（2026-11-17）

**结论：仅诊断，count=0/2/4；两套冻结组合的 LOAD、STORE 均未完整完成。PMP 之外仍有页表遍历预算失败、必需取值查询回退及模型异常，不能据此交付全符号64条目。** count=0 的120s基线中，LOAD／STORE在 `pt_walk@157` 分别有36／26次根预算失败；PMP循环已不参与，残余阻塞仍独立存在。

完成24项探索（3个count × LOAD/STORE × 两侧 × 30s/120s）与5项辅助操作；全部29项退出已确认，scope OOM为0，没有本路在途或待确认清理。未改Isla源码、Sail模型或基础配置，未commit/merge/push，未取消或调整其他会话任务。

### 实验边界与预算

基线只读使用 [isarch-witness-fast](raw/witness-eval-20261117/inputs/isarch-witness-fast)，defer关、见证快路开；候选只读使用 [isarch-deadarm](raw/const-false-dead-arm-20261117/inputs/isarch-deadarm)，defer开，其他开关沿用上轮comparison对应task。候选来源为HEAD `1d0f0f62` 加前置/死臂未提交补丁，来源说明沿用 [source.json](raw/const-false-dead-arm-20261117/source.json)。两套组合不是同一二进制的单开关因果试验，差异不全归给defer。

固定原冻结IR `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`（本轮部分manifest已有来源SHA256 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`，未为有效性重算哈希）。配置includes逐字冻结基础副本，仅覆盖 `const_primops.sys_pmp_count`；usable_count=32、grain=10、64项数组、符号前态、非对齐、九段PMA、自由x1/x2均保留。[配置审计](raw/pmp-small-count-20261117/inputs/config-audit.json)、[12对参数核对](raw/pmp-small-count-20261117/pair-audit.json)。

全部T32、`nodes:["public-4090server"]`、priority=0，复用共享scheduler。30s路径预算／35s包装／scheduler1m，再120s／125s／3m；包装TERM后5s强杀宽限，scheduler保留原生30s清理宽限。程序 `--timeout` 是路径预算，包装限制整项墙钟，耗时不冒充完成耗时。不加 `--smt-timeout`。每次提交前预算和选择已写 [plan.md](raw/pmp-small-count-20261117/plan.md)，实际argv/config/env保留在各task JSON。

三个count均出现正常终态，按“是否存在正常到达路径”执行count=0零路径停止条件，未触发；没有judge结果时不把正常终态叫judge一致路径。2分钟档已足够确认重复页表失败、取值回退和模型异常，按“数据够判断就提前停”不升5/10分钟，也没有允许≥30分钟的完整成功候选。首次队列因命名被拒绝时实际启动0；修正clause后每个entry只运行一次。

### 120秒档摘要

均为仅诊断，count=N。正常终态为保留下来的模型正常返回，可包含架构异常；不是完整路径总量或judge一致数。

| count | clause | 正常终态 基线/候选 | Sail异常终态 基线/候选 | RSS峰值GiB 基线/候选 | 最大已返回SMT秒 基线/候选 |
| --- | --- | --- | --- | --- | --- |
| 0 | LOAD | 138/860 | 8/13 | 3.629/4.774 | 28.687/77.582 |
| 0 | STORE | 165/559 | 5/16 | 4.576/4.813 | 26.808/54.348 |
| 2 | LOAD | 69/586 | 11/15 | 3.780/4.309 | 35.678/36.697 |
| 2 | STORE | 97/746 | 5/14 | 4.503/4.693 | 40.904/25.392 |
| 4 | LOAD | 47/551 | 11/12 | 4.165/4.602 | 27.132/30.055 |
| 4 | STORE | 52/379 | 5/12 | 4.255/5.536 | 37.788/34.179 |

完整24项的payload退出状态、实际观察时间、error/panic日志计数、按函数@PC的预算失败/solver_unknown/timeout Top、区域成功层级、真实提交事件、最远PMP轮号及在途采样见 [逐项表格](raw/pmp-small-count-20261117/tables.md) 和 [结构化汇总](raw/pmp-small-count-20261117/summary.json)。包装在测量外限后可返回0，实际payload多为124；这不是探索成功。

最大已返回单次SMT为 **77.582s**（count=0，LOAD，candidate，120s档）；已采样RSS峰值 **5.536GiB**，未触32GiB保护。未返回查询没有完成耗时，统计不能当单次耗时上界。

补正口头进展中的“超时路径数”：原先按诊断行计数，同一诊断ID可能重复。count=2 STORE基线30s的61行超时仅对应41个诊断ID，manifest记录execution-timeouts=41、unfinished-paths=0、status=partial。后者不抹去前者。无manifest的截断项不能闭合未完成路径总数；表格分开保留日志行、在途区域与任务采样，不相加。

### PMP之外的阻塞

1. **页表长区域仍超预算。** count=0已经复现，count=2 LOAD的 `pt_walk@157/@210` 又分别预算失败21／18次；count=4 LOAD的 `pt_walk@157` 预算失败16次。均为已结束根尝试，不能当作不同架构路径。PMA匹配、CLINT读取及split_misaligned也出现超时位置，具体次数见逐项表格。
2. **候选把必需取值查询回退到普通执行，未消除全局等待。** `get_X@16`、`pt_walk@210/@226`、PMA等仍有solver_unknown区域拒绝。defer会把被延迟的必需查询拒绝计入这个标签，因此不等于Z3真实返回Unknown；blocked query种类和首位置保留在summary。部分项没有超时诊断行只是包装先截断，不表示无未完成路径。
3. **模型本身有独立异常终态。** count=2 STORE基线可读部分DAG中，4份样本均为 `Error_internal_error: sys/vmem.sail:214: invalid translation mode in satp`，SATP.MODE为1或2。这是冻结输入域/模型的实际证据，不转署所有其他异常终态，也没有通过钉MODE回避。[4份具体记录](raw/pmp-small-count-20261117/model-exceptions.json)。

### DAG与简单judge核对

完整DAG为0；可用bin文件和manifest齐全的部分缓存共1项，写出中断碎片共1项。第一份可读部分DAG为count=2 STORE基线30s（31正常+4模型异常），冻结基线读回8s退出0，导出35份样本；这是缓存读回成功，不是整clause成功。

先取Normal样本0/1/2（成功、access fault、page fault），两侧30s路径预算/35s包装均124、judged输出0。再取同一SH x0,0(x8)的样本4/13/29，仅给judge指定 `--instruction-bits=0x00041023`；前后态字段原样、无prestate覆盖。基线在resident判定时因缺前态寄存器 `pmpaddr_n` panic134；候选124，仍无接纳输出。按简单核对边界停止，不补写字段、不修源码、不延长judge。探索探针未见panic；此1次panic来自辅助judge，未忽略。

**成对后态比较0份，judge一致性未验证，不把空输出当一致，也不把未接纳当语义不一致。** [选择依据](raw/pmp-small-count-20261117/inputs/judge-selection.json)、[四项judge结果](raw/pmp-small-count-20261117/judge-summary.json)。

### 尚不能回答与后续选项

没有任何完整完成时间，因此不能判定0→2→4整clause耗时是线性还是超线性，也不能外推64条目或≤2h。PMP两轮/四轮局部成功、更多正常终态都不代替完整完成。

每路径pmpCheck调用次数分布未取得：本轮日志只有区域尝试/提交，部分DAG的事件也没有函数调用/返回记录；不能把区域实例、回退重算、merge record或线程数当作每条路径调用数。未完成路径总数、全输入域一致性同样未闭合。后续可另行处理完整样本导出/resident judge输入要求、页表长区域与必需查询回退，并补调用关联诊断；本轮不实施这些选项。

所有29项的执行确认、scope OOM和后代清理证据见 [退出审计](raw/pmp-small-count-20261117/exit-audit.json)。未运行cargo测试或新增源码测试；本轮验证限冻结程序的上述诊断、缓存读回及未完成的judge核对。

