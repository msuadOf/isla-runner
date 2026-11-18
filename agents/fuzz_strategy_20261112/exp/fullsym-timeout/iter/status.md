# 区域预算配置收尾：-1关闭，合成IR通过，真实热点未重现

2026-11-17，指定no-budget工作树，96549e16加未提交差异；TOML `region_step_budget` 与CLI `--region-step-budget`，默认8192、-1关闭、非法值报错。普通共享与循环独立/逐轮预算全部覆盖，步数诊断保留。长区域及长单轮覆盖/结果等价，区域118通过/5忽略、去重义务14、配置/CLI非法值、fmt/diff/release通过。

同冻结二进制T32/PMP=0/4090的30秒及120秒对照，StepBudget均0；120秒默认/-1的pt_walk根成功246/193、作废367/261，正常终态919/709、RSS采样峰5.342/5.170GiB。30秒终态变化反向，不签性能收益/退化；真实预算热点、完整DAG与真实judge未验收。按小实验范围停在2分钟。

共享daemon失效后改用scheduler独立前台批次；8请求执行退出均确认，包含启动127和两项取消，旧失联请求仅标记本轮cancel防止重放。scope OOM0、本路在途0；不改模型/基础配置/他人工作树，不提交/合并/push。原失败、调度选择与未验证项保留。

[完整报告](result.md#区域预算可配置-1-关闭) · [对照数据](raw/no-budget-20261117/comparison.json) · [退出审计](raw/no-budget-20261117/exit-audit.json)

---

# 延迟 Z3 作用域 PMP=2 judge：关闭侧完成，开启侧OOM，按停止条件收尾

2026-11-17，指定96549e16树，源码未改。短档未进judge是墙钟不足：--timeout30s为逐路径预算，resident等待探索队列清空；两侧远端完整r4输入逐字段一致，mtime/mip正确。程序路径预算保留30秒，墙钟逐级至5分钟后双方均进入resident。

关闭侧1419条保留路径、228.80秒完成两输入判定：sample0未接纳、sample1接纳一次，guard/post唯一，147后态寄存器及内存/返回与历史普通执行模型逐字段相同。开启侧1923路径已恢复，301.55秒触发32GiB scope OOM，输出0行，无成对后态证据；命中停止条件，不升10分钟或加内存，不签成对语义PASS。关闭侧探索仍partial/261路径超时，零接纳不是全域排除证明。

6项全部退出确认、retrieval complete、无清理残留/本路在途；OOM1。只改实验配置、取证与记录，无Git写操作，不动源码、模型、基础配置或scheduler。后续需先降低resident内存或另议资源，完整DAG/全域语义及上轮下游/RSS仍开放。

[完整结果](result.md#延迟-z3-作用域-pmp2-judge) · [阶段汇总](raw/lazy-pmp2-judge-20261117/summary.json) · [退出审计](raw/lazy-pmp2-judge-20261117/exit-audit.json)

---

# 延迟 Z3 作用域收尾：64轮可提交，PMP judge及整clause仍开放

2026-11-17执行指定简报，独立a286b00c树加默认关闭 ISLA_REGION_LAZY_Z3_SCOPE，只改变defer内临时native scope；创建时guard AST、完整到达守卫、读取足迹及原查询拒绝语义保留。T1–T5、区域116（5忽略）/去重义务14、fmt/release通过；额外事务31过1失败，原基线同项复现。

同二进制T32/4090，30秒共同轮号斜率STORE/LOAD下降43.5%/42.0%，native斜率0；按门槛升程序2m/包装130s/scheduler3m。候选64轮提交30/29次（含收尾），基线0/0；出口检查约24ms、提交148–151ms。STORE目标下游仅2条返回22.069/26.352s，LOAD关联样本0；RSS峰10.38/10.51GiB，终态数下降，未签整体非退化或完整DAG。

PMP=2两输入开/关均未进入resident judge，过滤/接纳与后态一致未验证。10项全部退出、OOM0、无在途/清理残留；按brief止于2分钟，不加机制、不提交/合并/push，不改模型/基础配置。待补两输入认证、下游慢查询与RSS及完整clause。

[结果](result.md#延迟-z3-作用域) · [数据](raw/lazy-z3-scope-20261117/comparison.json) · [退出审计](raw/lazy-z3-scope-20261117/exit-audit.json)

---

# 每轮耗时归因收尾：Z3 push的内部化主导增长，短档已过停止门槛

2026-11-17执行brief-per-round-cost，指定segment-dedup@f3cf4715只加默认关闭诊断；同冻结isarch-round-cost、defer+死臂均开、T32/4090，STORE诊断关/开各30s/包装35s/scheduler1m。新增分账TDD1项、111区域（5忽略）/14去重义务、fmt/release通过。

780条目标回边的互斥分项/墙钟中位1.00000059，未归因总时间10.95%。增长份额：native push/pop/assert约65.27%，保存点整表克隆3.19%，guard构造0.30%，Frame克隆11.36%；第16–25轮独立窗口native仍53.03%。两侧最远25轮、轮内check0；不能由零check排除Z3成本。

perf因缺节点kernel对应工具包不可用，未改权限/安装软件；同项libprofiler约31秒CPU采样成功，不换分配器。循环调用栈内约73.2%样本经过Z3_solver_push→internalize_assertions→位向量内部化/位爆破，pop另约9.2%，基线也一致。叶符号未解析约8.5%，不猜测隐藏malloc/free。

已写仅缓冲的defer事务、延迟native scope的通用方案及必须保留的guard/rollback/查询/模型引用边界，**未实施**。数据达到增长>=50%停止判据，因此不追加LOAD或2分钟；结论只限本次STORE，不能转署LOAD。

两项任务都退出确认，无OOM/清理残留/本路在途；未提交/合并/push，未动模型/基础配置/其它任务。LOAD、64轮出口/下游、优化后收益和语义、广义分配/释放分账与RSS所有者仍未验证。

[结果章节](result.md#每轮耗时归因)、[成本及CPU汇总](raw/per-round-cost-20261117/comparison.json)、[循环栈Top](raw/per-round-cost-20261117/roundcost-20261117-store-on-30s-r1-loop-hotspots.txt)、[退出审计](raw/per-round-cost-20261117/exit-audit.json)。

---

# 死臂候选2分钟对照收尾：展开仍随轮号变慢，未到出口

2026-11-17执行brief-2min-pair，指定segment-dedup@516b4608仅加默认关闭日志，6文件未提交。新增只读快照1项、111区域（5忽略）/14去重义务、fmt/diff与release通过；同源码冻结isarch-deadarm2，守卫/死臂/查询策略未改。

四项T32/4090，程序120秒/包装130秒/scheduler180秒，不加smt-timeout：基线STORE/LOAD最远17/16轮，候选均52轮，完整64轮提交0。目标出口check和commit开始/结束均0；已结束目标仅timeout，未结束仍在execute，不能归为get_X/窄化拒绝或出口查询慢。

候选单轮中位从1–8轮约0.43秒升到41–48轮约3.8秒，轮内Z3 check均0。线性粗外推展开64轮STORE约179–186秒、LOAD约174–178秒，未实测、不含出口/下游，不能作为性能承诺。RSS峰8.018/8.059GiB，90–120秒斜率3228/3268MiB/min，不将收尾释放误读成负增长。

新增断言raw树线性3×轮号+7，旧断言按事件位置保持；本测点未展开定义或待提交外层守卫，旧离线+37口径未对齐，不能宣称复现。保存声明表项同步增长，不能由相关性断定具体瓶颈。

已记录普通区域后第一批查询及同task提交序列；64轮目标后样本0，P50/P90/P95/P99/MAX与提交耗时仍NA。四项全部退出确认，无OOM/清理残留/本路在途；不符合申请5–10分钟的前提，按简报不升级，未提交/合并/push，未动其他会话。上轮PMP语义门与完整DAG未验收的限制保留。

[结果章节](result.md#2-分钟对照)、[全数据](raw/deadarm-2min-20261117/comparison.json)、[退出审计](raw/deadarm-2min-20261117/exit-audit.json)。下方保留其它会话的PMP条目数诊断与历史状态。

---

# PMP 条目数0/2/4诊断收尾：PMP之外仍有阻塞

2026-11-17仅诊断，count=0/2/4；冻结witness-fast/defer关与deadarm/defer开，T32/4090。24项探索均先30s再120s，均未完整完成；未升5/10分钟。count=0的120s基线LOAD/STORE在pt_walk@157仍有36/26次根预算失败，PMP之外的页表阻塞已独立复现。count=2/4有PMP局部区域成功，不代表整clause完成。

可读部分DAG仅count=2 STORE基线30s（31正常+4模型异常），读回8s退出0。4份模型异常均为非法SATP.MODE的Error_internal_error。count=4 STORE30s留下无manifest碎片。四项resident尝试成对后态比较0，一项缺pmpaddr_n panic134，其余包装124；不称一致或不一致，不补写前态。

最大已返回SMT77.582s、采样RSS峰5.536GiB；日志超时行会重复，未完成路径总数不能闭合。每路径PMP调用分布、完整完成时间形状、64条目性能和全域语义均未验证。完整64条目目标仍开放。

全部29项退出已确认、scope OOM=0、无本路在途或待确认清理。只读使用冻结程序/IR，配置副本仅覆盖count；未改源码、模型或基础配置，未commit/merge/push，未干预其他任务。

详见[result.md的PMP条目数诊断章节](result.md)、[24项表格](raw/pmp-small-count-20261117/tables.md)、[参数核对](raw/pmp-small-count-20261117/pair-audit.json)、[退出审计](raw/pmp-small-count-20261117/exit-audit.json)。后续可另行处理页表长区域、必需查询回退、完整judge输入和调用关联诊断；本轮未实施。

<details>
<summary>上轮常量假断言死臂状态（历史，原文保留）</summary>

### 死臂候选2分钟对照已收尾

当前结论与证据见文件开头；此前进行中记录对应本轮准备阶段。

---

# 纯函数摘要原型：步骤 1–3 限定通过，真实 64 轮仅留方案

2026-11-17 执行 `brief-pure-summary-proto.md`。源码只在 `.worktree/isla-summary-reuse-20261117`，分支 `exp/pure-summary-20261117`，基线 `516b4608`；默认关闭、未提交／合并／push，不接入默认调用路径。

通用分析器在指定真实 IR／count=64／grain=10 下得到相同五项传递读集，19 个加载后函数无纯度拒绝；原始 20 个中的通用比较函数被加载器改写为原语。具体 false 断言已分类，真实循环终止性仍未证明。

2／3／4 轮合成循环的完整返回关系、正常域和三个寄存器读取守卫差异均 UNSAT；早返回、重叠优先级、默认返回与死臂同时覆盖。读集写入后重建，实例内部符号不串用，构造子／向量长度及枚举载荷验证通过。原型写入通知由调用者提供，尚未连接正式执行帧，不能用于生产跳过调用。

24 项定向（含 13 项新增）／真实 IR 1 项／区域 111 项（5 忽略）／去重与义务 14 项及 fmt／diff 检查通过。官方 Z3 5.4.0、64MiB 测试栈、独立数据盘 target。真实 64 轮、完整 DAG、性能和 PMP judge 未测；步骤 4 仅写方案，不运行。全部本轮进程已退出，无在途任务。

前轮常量假断言死臂、defer 与性能结果仍按原版本成立，详见 result.md 原章节；本轮不扩大其验收范围。

[完整结果与下一步](result.md#纯函数摘要原型) · [实施计划](raw/pure-summary-20261117/plan.md) · [逐函数分析](raw/pure-summary-20261117/analysis.json) · [验证](raw/pure-summary-20261117/verification.md)

</details>


## 整条 clause 运行已收尾（2026-11-17）

冻结lazy-scope程序，完整配置、T32/4090；STORE按7200s/7500s提交，226.083s触32GiB scope OOM；LOAD首档600s/900s，数据足够后取消，195.651s退出。各32次完整64轮目标提交，正常终态均0、无完整DAG。PMP后明确慢点为PMA的range_subset（core/range_util.sail:22）；已返回查询中位65.634/47.492s。get_X/split_misaligned必需查询拒绝仍在，pt_walk预算失败本窗口未重现。2项全退出/清理确认，无本路在途；不升档、不改源码/基础配置、不提交。下一步仍是PMA真实查询与内存增长及完整DAG，不能继承局部性能PASS。[完整结果](result.md#整条-clause-运行)。


## STORE 64GiB 原 4090 预检（2026-11-17，历史）

按 brief 停止在提交前：4090 物理内存 62.460 GiB，小于单任务 64 GiB，可用 47.439 GiB。未提交／未执行，无本轮在途；64 GiB 内存收敛、PMA 后续推进与完整 DAG 均未验证。须有充足物理内存的 4090，或先修订实验条件；不改默认、不提交 Git。[预检证据与后续选项](result.md#store-64gib-整条运行)。

## STORE 64GiB 本机运行已收尾（2026-11-17）

依最新节点变更在 `public-Super-Server` 实际执行一次，T32／程序7200s／外限7500s／64GiB；约125秒触线，scope 181.767s OOM，scheduler 188.841s确认退出137。32次PMP64完整提交，正常终态0、SailException9，无DAG；PMA两处已返回查询占T32时间容量33.35%，活动执行帧逻辑净增长2.173GiB，未能归属全部RSS。新增观测到pmaCheck／phys_access_check必需查询拒绝。两项前置启动失败未进入STORE；三请求全退出、无在途，临时任务资源覆盖已清除。未改源码／基础配置，不提交Git；完整clause、全部内存归因与judge仍未验收，跨节点不计算加速比。[本机报告与证据](result.md#store-64gib-整条运行本机)。


## 分段去重线开关迁移（2026-11-18收尾）

16项功能／诊断已改TOML＋CLI，无旧环境兼容；区域111通过5忽略／去重义务14／查询32／配置3／CLI2／release／fmt通过，默认样本逐字节相同。exec原7项缺IR失败仍在，继承过滤提交新增exec／path_cache各1通过。唯一scheduler本机T32／64GiB、逐路径30秒／墙钟310秒仍在探索，judge124、0行输出，未完成sample0／1及历史后态复验。已确认全部退出，无本路在途；工作目录整合完成，正式Git操作留Claude，不签整体合入PASS。[清点、证据与交接](result.md#分段去重线环境变量改配置)。


## 2026-11-18 延迟作用域语义签收

2026-11-18 延迟作用域语义签收未完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧仅一次T32本机96GiB；逐路径30s/包装310s/外限360s，实际311.451s返回124，仍在探索、2853条已保留路径，0份judge。scope峰5.340GiB、采样RSS峰5.307GiB、OOM0；未进入resident，不能证明大内存解决历史OOM。只读确认全部恢复solver同时保留，已描述按路径/有界批次判完释放方案，未实施。已退出无遗留，不改源码/基础配置，无Git写操作。 [结果](result.md#延迟作用域语义签收) · [内存分析](raw/lazy-judge-signoff-20261118/memory-analysis.md)。

## 2026-11-18 延迟作用域语义签收（第二次，15 分钟窗口）

两输入有限签收已完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧本机T32/96GiB仅一次；逐路径30s、包装900s、scheduler外限1000s。403.234s退出1，探索332.617s保存2810路径，恢复17.845s、judge25.547s；sample0未接纳，sample1接纳一次且guard_unique/post_unique为真，148前态/147后态寄存器、前后内存与返回逐字段同关闭侧及历史模型。scope峰68.816GiB、RSS采样峰68.586GiB、OOM0。有限两输入签收PASS；探索partial/394路径超时/3模型异常，全域等价与完整DAG未验证。本任务已退出无残留，不改源码/基础配置，无Git写操作，首次报告保留。 [完整结果](result.md#延迟作用域语义签收第二次15-分钟窗口)。


## 2026-11-18 无 SMT 生成 DAG

2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。正常候选不等于已认证路径；最终未发布缓存。第三种在defer内恢复BooleanProof，30s真实查询耗时更高，未测长档或完整PMA成本。[结果](result.md#无-smt-生成-dag) · [全数据](raw/no-smt-20261117/comparison.json) · [退出审计](raw/no-smt-20261117/exit-audit.json)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](result.md#无-smt-内存归因)。[对账数据](raw/nosmt-memory-20261118/summary.json)。


## 合并历史共享候选（2026-11-18，按OOM停止）

2026-11-18 合并历史共享候选按OOM停止：指定caa1b084独立树11文件／661行，4项新TDD及118区域／14去重义务／7转储／59配置／3 CLI通过，原7缺IR失败保持。100秒LOAD末次RSS11.082→7.852GiB、记录clone采样22.03%→未观察到；正常终态0、无完整DAG。关键PMP=2两输入judge恢复3683路径后触96GiB scope OOM，0行输出、语义未验收；8请求全退出无遗留，不提交／合并／push。后续推荐单独处理resident按路径／有界批次恢复判完释放，再复验。 [结果](result.md#合并历史共享)／[交付状态](raw/shared-merge-history-20261118/status.md)。


## 共享合并历史语义签收（2026-11-18）

2026-11-18 共享合并历史两输入有限语义签收PASS：冻结isarch-final，本机T32／190GiB、逐路径30s／包装900s／外限1000s，518.199s退出1；探索386.879s保存3935路径、judge59.763s。sample0未接纳、sample1唯一接纳，148前态／147后态寄存器、内存及返回逐字段同关闭侧和历史模型；scope峰111.471GiB／OOM0。探索partial／222路径超时，完整DAG与全域等价未验证；实际judge仅一次，前置127启动失败原证据保留，所有请求退出无遗留，不改源码／基础配置、不提交。 [报告](result.md#共享合并历史语义签收)。


## resident judge 分批恢复（2026-11-18）

2026-11-18 resident judge 分批恢复候选收尾：指定 caa1b084 独立树，默认批大小=T、flag/TOML；3新TDD、118区域／14去重义务／7转储／60配置／3 CLI、release/fmt通过，exec原76＋7缺IR失败保持。本机T32／96GiB，4260路径134批、8520次bind，solver峰32、scope峰7.355GiB（历史68.816）；接纳报告及全部Sample字段同历史。守卫记录编号不同导致历史整行字节FAIL，按最保守停止，不签整体严格验收、不投4090；1项实际模型执行已退出无残留，不提交／合并／push。 [结果与证据](result.md#resident-judge-分批恢复)。


## 探索限制最终核查

独立分支修复 5 组默认遗漏，Isla 提交 `c652949e`。指定配置、区域串行和嵌套 property 通过。 [报告](result.md#2026-11-19-探索限制最终核查)
