# 配置二分（2026-11-16）

A/B/C/D缓存方向暂停。本轮不改源码、不提交。

固定原9小时复验9b182bdd二进制、旧rv64d.ir、T16、STORE、default、path merging、DAG-only及诊断。历史3c的46/17分钟为T32且程序不同，因此只作背景；本轮旧/现配置同程序重新做12分钟控制组。

第一批：现配置、旧配置、仅PMP组恢复旧值（count=0，删除usable/grain显式覆盖，plat_enable_pmp=false）。第二批：仅关非对齐、仅删PMA misaligned字段、PMP旧值+关非对齐。每项单STORE。必要时根据结果补count16/32或地图组，不逐个测试与STORE无关工具链。

程序路径限15m，测量截止13m以取完整名义12m快照，scheduler每项外限20m（另有30s杀进程宽限）。每批最多3项，前批全部确认退出才提交后批。priority=1仅用于本轮，避免现有4090限定队首阻塞闲置节点；不改他人任务或节点，由scheduler分配。

比较名义12m的根step_budget成本占比、pmpCheck@76预算失败根线程秒、终态/分钟、inclusive及root成功合并/终态、RSS拟合斜率。累计线程墙钟不等于CPU时间；配置回退改变输入域，不能按优化验收或全域覆盖解释。移除PMA misaligned会回到各attr缺省（MMIO AlignmentFault，RAM NoFault），并非关闭非对齐。

所有选择采用可回退的独立配置快照；完整逐键差异见本轮config-diff.md与inputs/config-diff.json。旧9小时日志只读，不重跑9小时基线，不做judge或长跑。

## 10分钟检查点后的补充分组

首批PMP关闭消除了主要预算热点，但吞吐仍落后旧配置且RSS快速增长。预备第三批仍各12m：①现配置PMP16/usable16，grain10不变（不测试模型不允许的count32）；②在PMP旧值+关非对齐上恢复旧PMA/CLINT/符号内存组，分解剩余地图成本；③旧配置仅启用64/32/10 PMP，验证PMP能否独立制造热点。只有前批退出确认后提交，不增加并发。

证据目录：`raw/config-bisect-20261116-154612/`。
