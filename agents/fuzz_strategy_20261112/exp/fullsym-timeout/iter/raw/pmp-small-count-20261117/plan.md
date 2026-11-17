# PMP 条目数 0/2/4 诊断计划

仅诊断，count=N，不作64条目交付证据。只读使用冻结二进制和IR，不改源码、模型或基础配置，不commit/push。

基线为witness-eval冻结isarch-witness-fast（defer关），候选为const-false-dead-arm冻结isarch-deadarm（defer开）；其他开关沿用comparison对应task，均T32，nodes=[public-4090server]。配置includes冻结基础副本且只覆盖sys_pmp_count，已静态核对。

先count=0，LOAD/STORE各两侧；再count=2、4。每项先程序30s、包装35s（TERM后5s强杀）、scheduler外限1m（原生另30s清理宽限）；不足才2m/125s/3m，再5m/305s/6m、10m/605s/11m。每次升级在提交前追加记录。保留最大返回SMT时间、路径/错误/未完成、提交与轮号、按位置失败和RSS。无完整路径2m即停；有完整结束即进入下一count；数据足够即停止延长。完整DAG才抽样resident judge。

共享daemon已运行，复用append_queue，不动其他任务、全局策略或节点参数。优先级保持0；4090串行准入由scheduler负责。本轮内轮询直至全部本路任务退出，再报告。

## 提交记录

- count=0：LOAD/STORE，基线/候选共4项；程序30s/包装35s/scheduler1m，T32/4090。

- 首次提交因command_task内部id含连字符被driver拒绝（clause非法），实际启动0；只将本路task内部id改为下划线后原样重载，不改队列entry id，不重复提交。

- count=0升级：LOAD/STORE基线/候选各程序120s、包装125s（TERM后5s）、scheduler3m（原生30s宽限）；30s LOAD虽有正常终态但无DAG，基线页表预算失败、候选仍有solver_unknown，需区分短窗与持续阻塞。仅追加本路4项，仍T32/4090。
- 任务命名修正同时显式填写队列clause（下划线），保留entry id；首次拒绝没有生成attempt，修正后每项仅一次实际运行。

- count=2首档提交前记录：程序30s/包装35s（TERM后5s）/scheduler1m（原生30s清理宽限），LOAD/STORE各基线/候选，T32/4090。追加在count=0的全部120s项之后，由scheduler串行准入；count=0已有两侧正常终态，不触发“2分钟无任何一致路径”停止条件，但未judge，正常不冒充一致。count=0 LOAD 120s两侧无DAG且残余页表/PMA阻塞已定位，按数据够判断原则不延长。

- count=2 STORE基线30s自然退出1，manifest=partial，31正常+4模型异常、41 execution-timeouts，已生成部分DAG；不是完整完成。按“若出现DAG”条款，增补一次缓存读回导出少量代表及两侧resident judge。此前计划“完整DAG才抽样”收窄过度，修订为部分DAG也做简单核对。导出任务程序30s/包装35s/scheduler1m、T32/4090，只读缓存、配置仍只覆盖count=2；无新增前态约束。

- resident judge提交前：count=2 STORE部分DAG读回8s退出0，35份样本中取前三份Normal（成功/access fault/page fault），不改任何前后态字段。两侧各路径预算30s/包装35s/scheduler1m、T32/4090、无固定instruction-bits或prestate；只检验这3份代表，不称完整差分。
- count=2升级提交前：四项30s均未完整，已能走完两轮；LOAD/STORE基线/候选各120s路径预算/125s包装/scheduler3m，T32/4090，仍只改count。

- 首轮resident两侧35s截断、0条输出，没有接纳也没有后态比较。补一次简单核对：改选同一SH x0,0(x8)（0x00041023）的3份原样缓存样本4/13/29，只给judge指定该指令以避免重新枚举无关指令；不设prestate、不补写寄存器、不改探索域。两侧各30s路径预算/35s包装/scheduler1m，T32/4090。若仍无接纳则记录未验证，不继续修样本/延长judge。

- count=4首档提交前：LOAD/STORE基线/候选各30s路径预算/35s包装/scheduler1m，T32/4090，排在count=2全部探针和末次judge后。count=2已有正常终态、PMP两轮局部提交；120s LOAD基线仍在pt_walk@157/@210预算失败。未将两轮成功当作整clause交付。

- judge收尾：同SH三份原样样本，baseline因缺前态pmpaddr_n触发resident判定panic134，candidate包装124，均无接纳输出。按预定边界停止judge，不补写前态、不把空输出算一致。
- count=4升级提交前：LOAD基线30s仅25个正常终态、pt_walk@157根超时15次；需同前两count的120s对照以区分短窗。四项均120s路径预算/125s包装/scheduler3m，TERM后5s/原生调度30s宽限，T32/4090，只覆盖count=4。排在本count的全部30s项之后。

## 收尾与选择

2026-11-17 24项探索和5项辅助操作全部结束；12对参数核对通过，29项退出及无后代清理残留均确认，scope OOM=0。全部探针没有完整DAG；count=2 STORE30s有可读partial，count=4 STORE30s只有无manifest碎片。最大已返回SMT77.582s，采样RSS峰5.536GiB。

没有升5/10分钟：count=0已独立重现页表预算失败，count=2/4的120s档确认持续回退，模型异常也已具体取证，数据足以回答PMP之外仍有阻塞；未有完整成功候选，不做≥30分钟。count=0有正常到达终态，未触发零路径停止条件，但正常终态不冒充judge一致路径。

缓存读回8s退出0，四项resident尝试成对后态比较0；一项缺pmpaddr_n panic134，其余包装124。不补写前态、不改实现，保留“未验证”。每路径PMP调用分布、完整未完成路径总数、0→2→4完成曲线和64条目交付均未取得，不用哈希、区域次数或终态吞吐替代。报告和仓库摘要同步；未commit/merge/push。
