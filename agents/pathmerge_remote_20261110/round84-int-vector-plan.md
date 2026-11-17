# 第84轮整数向量：根因与接续

目标：原16项全部满足每项≤7200秒、无错误／panic／未完成路径。已确认VVCMPTYPE跳过，当前15项待确认。实验及脚本在`.worktree/int-vector-r84/`，Isla候选在`.worktree/isla-int-vector-r84/`；不改scheduler、主集成源码、模型标准行为或gitlink，不push。

先纠正资源分类：第83轮4项真正超过32GiB（VXMTYPE、VIMTYPE、VIMSTYPE、VXMSTYPE）；VVMSTYPE为节点20GiB保护，当时RSS27.723GiB。VVTYPE／VVMTYPE缺ISLA_STATS导致误触停写，CPU当时仍在工作；第84轮统一走原生入口，不再用该本机适配器。

步骤：先只读核对当前代码与历史完整日志；已有通用重放／依赖裁剪实验未解决内存且已撤回，不直接采用。重点区分FIFO待执行帧、完成后resident保存点、Z3重放／化简三部分；以小型全路径回归与必要真实资源数据验证通用改动，保持所有可达路径。必要时只调整单任务资源上限，不加入执行预算或模型专名。

memguard由其他Codex实施，每次派发前检查master的scheduler提交。尚无新提交时先仅派VXCMPTYPE、VICMPTYPE到4090，原R9＋atomic／同IR配置／default／T32／外限7200；新重任务等待合适资源保护。批量使用run_remote.py --watch-queue；同一实验只在一台节点执行一次，不启动本机isarch。通过结果事件推进，不新建轮询守护。

验证仅覆盖本次关键风险：路径不丢失、输出语义不变及内存实测；不扩大成无关回归。最终逐项记录完成／超时／资源／错误、耗时、峰值、慢SMT、源码与资源来源，更新报告及本人T1条目。


执行修订：现有hot queue会把proxy默认环境覆盖为空，首个比较类因此未完整结束；不把1800秒停写当作真实求解卡死。后续run用native.dispatch_paused初始暂停，在run的queue-policy环境热配置恢复ISLA_STATS等原生环境，核对已接受后resume。保留原1800秒停写保护、7200秒外限和scheduler源码不变。
实际派发修订（2026-11-13）：master已有fdfbf6ca单任务scope内存保护，已原样归档其scheduler版本。候选dfs-v1分成4090的11项与preston的4项互斥队列，目前均暂停等待其他controller释放owner；不碰其他批次。首任务运行后核对最终环境与新增runtime统计，再据真实队列／终态保留量判断内存来源。默认32GiB，若仍触线，再按该远端实际可用量设置单任务更高上限。

根因候选修订：5个历史内存问题热点及VVMTYPE均有单比特进位／借位到整数的显式数据选择。私有模型10处改unsigned(bit)，全域等价SMT检查与严格IR编译通过；6个未启动任务通过原生热配置改用该IR，其余9项保留原IR，dfs-v1二进制不变。未改mask／异常／写回控制，先实测是否消除该类分叉驻留。


## 原语新基线上的合并验收（2026-11-13，用户授权）

从原语Isla 3779c1b2及其实际继承dirty另建`.worktree/isla-int-vector-integrated-r84/`，模型从bc5aa9a2另建`.worktree/model-int-vector-integrated-r84/`，只叠加本轮进位等价改写、DFS／诊断及一份WMVV通用乘法降宽；不覆盖原语源或正在运行的其他候选。模型自有10处转换单独提交，Isla继承dirty和自有补丁分开记录，不提交别人的内容。构建／严格IR和关键回归通过后冻结同一二进制与IR，采用scheduler watch-queue在4090优先、preston补位的远端执行。

验收30个目标：原16整数向量＋原语线13项（KF1、MVVCOMPRESS及既定11目标）＋WMVVTYPE；另七组888旧输入用同候选check-samples严格认证后态。所有目标每项≤7200秒，无错误／panic／超时／未完成／遗漏；不加单次SMT设置或执行限制。成功后才接纳本地CURRENT并登记主progress／final-status，保留原语基线及旧证据；不push、不改gitlink。新证据入口`.worktree/int-vector-r84/integration-v1/`，结果追加原round84报告。


## 未确认项核对与VISG直接修复（2026-11-13）

以集成主progress及final-status同次快照核对33项，明确seg9／fflags5及无人19；逐项最近实跑、资源证据与原因界限进入unconfirmed-list.md。本线仅接手VISG，候选从已接纳模型12ce9bba另建model-visg-lookup-r85，复用既有lookup_bits表示全部32个立即数的数据选择，不改Isla二进制和标准状态转移。四份SMT证明与普通／SYMBOLIC严格检查后冻结17fa16e8／新IR。验收先VISG再原30目标及888旧输入，共38任务，仍用热队列和两远端；本地文件事件等待，不轮询长任务。全部通过并核对CURRENT未被其他线切换后才接纳；失败保留证据与314确认，不覆盖父基线。

## 2026-11-14 三节点共用热队列：18浮点给满2h复测

**主确认仍314/347；新共用队列已启动，结果尚待实际执行。** 本轮18项均核对为未确认，只用当前已接纳二进制／IR，配置沿用启用F/D的初态合法域。原生default、path-merging、T32、每项7200秒、默认单次SMT60秒，不加执行次数限制或模型绕过。诊断只增加超时SMT输出。源码与输入冻结见[source.json](../../.worktree/t1-shared-20261114/source.json)。

共享入口为[queue.json](../../.worktree/t1-shared-20261114/queue.json)，发现指针为`.worktree/integration-run-20261110/shared-queue.json`；共67条：18项当前基线浮点、VISG原38项、fflags R7的6项714旧输入回归及5目标。fflags优先级100、VISG80、本线18项50；R7仍先完成714份旧输入全部接纳／后态一致，才放行其五目标。本线不修改fflags源码，不把其未并入候选结果计为基线确认。各条目固定id/cwd/argv，别的生产者按queue.json.lock约定做原子追加，勿另开controller抢同一节点；新实验必须使用新id。

本轮复用第81轮“单项独立run_remote”隔离办法：共用队列按优先级一次派一项，每项内部都是`run_remote.py --watch-queue`；单项真实求解错误留证后接续下一项，避免取消另一个已在运行的clause。此选择使本批实际求解串行；三节点选择仍由原生调度器按4090→本机→preston、预留核数、动态空闲和max_jobs完成，不自行分配机器或改调度器默认规则。内存沿用已提交单任务32GiB RSS／可用scope，不设全机20GiB停批；磁盘全停门槛10GiB，缓存总量门槛保留。

旧VISG driver的节点筛选不含本机，冻结代码还是80GiB门槛；已在其实际执行0、预约0时保留取消／退出证据，迁移相同38份输入而不重复执行。旧run退出143、controller0，所有旧观察器已结束；不删除任何旧证据。新队列使用当前fbd1c045／fdfbf6ca。67条命令描述及不接纳未完成路径／后态不一致的小检查已通过；未重复整库测试。

当前三节点仍分别被已有controller持有，首项fflags R7 VCPOP_V在原生准入等待；未手动抢锁或停别人的任务。共用驱动PID1545002，入口[driver.py](../../.worktree/t1-shared-20261114/driver.py)，实际逐项结果写`results.jsonl`，每项完整原生日志与资源证据在items/<id>/scheduler及progress-evidence.json。只订阅本地文件事件；每项结束后一次读取完整日志，准确映射IR文件表，分别标注fdext_regs.sail:523和其他慢点。峰值RSS若没采到就留空，不当成0。当前基线的完整通过项才同步主progress；R7候选与VISG候选须各自验收后再决定并入。
