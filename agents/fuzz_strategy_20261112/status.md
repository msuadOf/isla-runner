# T2 fuzzing 策略：状态摘要

**2026-11-16 scheduler 指定节点已合入**：父仓库 `a14ed548`，队列项可写 `nodes:["preston"]`，无可用白名单节点则等待。13项新增及相关回归共74项通过；临时工作树／分支已删，未push。共享daemon未重启，下次重启生效。[交付记录](exp/sched-nodepin/result.md)。

**2026-11-14当前状态：通用合并已合入本地主线 `isarch@4c3557c4`，父gitlink同步；111项定向测试、fmt和release通过。** 第3d冻结候选LOAD45.98分钟／STORE17.15分钟均complete、各3/3 judge通过；3a LOAD触发32GiB RSS保护。跨节点不算纯加速比，基线STORE交叉judge未完成；3e继续使用原二进制，指定worktree保留，未push。此前各块“未提交”及短预算未完成是历史状态，当前以[合并报告](exp/fullsym-diag/impl-merge-3-result.md)为准。


2026-11-12：文献调研、多 agent 点子发散和 4 个小实验完成；方案为草案，待用户确认；没有改任何实现、没有提交 Git。

## 已完成

- 读论文：Drive 概览（81 篇）与 69 篇 PDF 副本（`papers/`，不入 Git）；两篇 SoK、Encarsia、CPCRFuzz、FCovFuzz、DRVFuzz 等做了关键章节核对。
- 评审与点子（`review/`、`ideas/`）：agy carbon（带 argon 子 agent）与 codex gpt-6-astra（带 gpt-6.1-sol 子 agent）各给出 11 和 10 个点子；另有两轮评审意见。
- 小实验（`exp/`，每个实验的 `result.md` 为准）：X4 离线审计完成；X1 批跑完成；X3 DUT 信号探针部分完成；X2 动态部分三轮因 Codex 连接中断未完成。

## 实验要点（限所测样本与版本）

- 缓存 v2 已按 brief 停止：实际核查六个程序，R9 和最新原语 deps 均有双格式读写且源码确认读后跳过探索，但没有从缓存独立枚举初始 corpus 的入口；两次有效 CLI 负例都要求已有 corpus。补齐需改 Rust，本轮未实现、未启动探索或远端验证。[报告与最小方案](exp/cache-v2/result.md)。与下述旧 `cache/` 轮次分别记录。

- LOAD / STORE 双格式缓存已生成，但各为 148 条路径、68 个错误的 partial；LOAD 本机／4090 的 12 个检查输入一致，STORE 在现场和缓存两侧均因路径身份变化认证失败。全类总数与身份全集未验证；按 brief 停止实现，最小方案见 [报告](exp/cache/result.md)。

- STORE 数据严重偏零，Sv48 LOAD corpus 取值集中；形态 A 很少改数据（X4）。
- 批跑约 3×（k=16），每槽边际约 0.86 s，不支持 ≥15×（X1）。
- HPM 可读且可复现，但类内无区分（样本每类最多 3 个）（X3）。
- 刀锋对 20/20 可解、几十毫秒，未验证价值（X4）。
- 分页回放已检 cause/tval/内存，通用 fault 入口只验 mepc（X2 静态）。

## 文件导航

- 方案草案：[plan.md](plan.md)
- 论文索引：[papers/README.md](papers/README.md)
- 评审：`review/out-astra.md`、`review/out-sol-verify.md`、`review/out-carbon.md`、`review/out-argon-table.md`
- 点子：`ideas/out-carbon-ideas.md`、`ideas/out-astra-ideas.md`
- 实验：`exp/common.md`（规则）、`exp/x1`–`exp/x4/result.md`

## 待用户决定

1. 第一阶段做什么：A 取值质量与刀锋对（便宜）、B 输入域与序列、还是并行。
2. X2 动态部分是否值得重跑（连接问题未解决）。
3. 是否把 Codex 允许开子 agent 这一做法写进 `AGENTS.md`（本次任务的临时放开，未改规则文件）。

## 缓存独立启动 fuzz（2026-11-13，限定缓存检查完成）

独立 `.worktree/isla-cachefuzz-20261112` 已实现缓存独立生成并认证初始corpus，24项相关测试完成，未Git提交。用户指定E-cfg／IR、class_cap=1／path_cap=4；LOAD／STORE双缓存各148路径、582／584类，探索903.652／535.402秒，均在2h内。现场／缓存／judge身份完全一致，初始corpus全部认证，各50/50 mutant接纳且完整认证，缓存执行退出0、无新探索。

4090复用已认证corpus完成一次LOAD加载／完整judge／1个认证mutant，717.895秒、582类一致、退出0；主控已退出、预约0。此前冗余bootstrap主动取消5464.637秒／143，保留输入／日志／部分输出，不计超时或PASS。远端所有文件留在用户批准目录，无在途任务。

两缓存均保留来源68条排除内容区错误、manifest partial，仅验收已捕获路径及导出的类。首次串行corpus生成成本、PMP／satp固定范围、全开7.5小时未收敛及2h超时均明确保留为局限，不再沿全开方向运行。见[最终报告](exp/cache-fuzz/result.md)、[状态](exp/cache-fuzz/status.md)、[结构化汇总](exp/cache-fuzz/inputs/ecfg-final-summary.json)与[全开历史](exp/cache-fuzz/result-full-open.md)。


2026-11-14 第2块语义补验已按限定判据通过：旧582/582份 corpus entry 被新DAG接纳且后态一致，新71/71类代表双向judge通过；78个命中类中8类各承载64个旧代表，另7类未被path_cap=4导出但仍在DAG内。未证明全输入域／未补跑全符号；程序只读、全部退出、未提交。[报告](exp/fullsym-diag/impl-2b-result.md)。


<!-- impl-3c-current -->
2026-11-14 第3c块限定验收完成：读取条件指数复制已修复，E-cfg完整、旧582份／新67份双向具体语义一致；全符号LOAD／STORE各一次均外限124、无完整DAG，已探索部分missing_arm均0，整体性能未证明。全部进程退出，不提交。[报告](exp/fullsym-diag/impl-3c-result.md)。

<!-- impl-3d-current -->
**第3d块（完成，限定结论）**：3c LOAD 45.98分钟／4090、STORE 17.15分钟／preston均complete且各3/3新代表judge通过；3a LOAD因32GiB RSS保护退出、无DAG，STORE 83.75分钟完整。3a STORE交叉抽查25分钟外限未完成，不签收跨版本一致性；不同节点不算纯版本加速比。所有本轮请求退出已确认，不改源码、不提交。[报告](exp/fullsym-diag/impl-3d-result.md)。


<!-- impl-4-current -->
**全符号第4块（完成，未接纳提速）**：通用计时诊断与8项定向回归完成；诊断LOAD／STORE分别1970.572／1215.574秒complete，最大共同成本为区域外求解。查询策略实验LOAD外限124、STORE负收益，改动已撤回；最终只保留诊断。每场景6新＋3旧代表完整judge全部通过，限这18份输入。8项请求全部最终退出、优先级始终0、未取消、不提交。[报告](exp/fullsym-diag/impl-4-result.md)。


<!-- ablation-20261114-preflight -->
**2026-11-14 消融实验（停在范围决定点）**：独立工作树已建立；原3d全符号缓存含模型内部错误及当前Rust testcase无法直接恢复的输入。六份旧judge完整样本经冻结L1预检均因新terminal协议拒绝，未启动emu。完整corpus与四臂均未运行，无反馈效果或已知问题检出结论。需在“复用缓存并明确硬件可执行交集”与“按硬件平台／非对齐设置重建缓存”（推荐）间决定，并明确Rust前置改动整合范围；无本轮scheduler任务，未提交。[证据与选项](exp/ablation/result.md)。


**2026-11-15 消融续行**：用户已明确保留3c全符号缓存、非对齐关闭，Rust显式过滤硬件子集、逐条记录原因，补齐L1合法宽度并只读整合前置实现。完整corpus两个导出已交共享daemon运行；此前范围暂停解除，四臂尚未取得正式结果。[实时状态](exp/ablation/status.md)。

<!-- fullsym-plat-current -->
**2026-11-15 全符号香山平台 LOAD／STORE（已完成实验，结果未达主预算）**：冻结78a2f132／低端PMA=hole，12项探索全部退出：旧fullsym两项complete并各6/6新代表judge通过；主两项外限124、无DAG（7323.804／7325.243秒），非对齐两项终态查询60s超时panic134，PMP／PMA／CLINT六项均外限124。PMP为主要新增求解热点，全部OOM0。16个scope已退出，不改源码、未作Git写操作；不转署T1后续MMIO配置。[最终报告](exp/fullsym-plat/result.md)。

<!-- fullsym-plat-other-variants -->
**另一路V1–V4记录（独立范围）**：原2542b1f5四变体摘要及raw/V*证据不属于本轮78a2f132的12项任务，均保留。本轮不取消或修改另一路计算，也不将其结果混入本轮统计；接手时的旧计划见[原稿](exp/fullsym-plat/raw/inherited-plan.md)。


**2026-11-15 物理地址分布调查完成**：当前修复版emu与bundled NEMU共同普通RAM为 `[0x80000000,0x80000000000)`（8190GiB），43地址主矩阵及4个刷新／别名补测完成。19个MMIO地址虽GOOD但目标指令全部skip，独立NEMU暴露设备差异／两次flash STORE宿主断言；CLINT mtime在DUT只读。T1 DRAM值正确，低端PMA“全禁”须纠正为RW不可执行；本轮只给建议、不改生产、不提交，进程全退出。[逐地址证据与配置建议](exp/physmap/result.md)。

<!-- pma-target-design-current -->
**2026-11-15 PMA 与 CLINT 禁区设计完成（未实施）**：建议将 PMA 解析／Sail 编码集中到 RISC-V target，完整记录 R/W/X、cacheable、atomic、非对齐等属性；九段权限、设备接线和测试范围分开。CLINT 按本轮要求不纳入求解／corpus／变异，推荐物理访问处约束＋导出和变异复核，默认保留 Sail 设备分支；size=0 仅列可选性能对照。Sail AMO／uncache 能力缺口、缓存迁移、六步 TDD 及待拍板项见 [设计](exp/pma-target/design.md)。仅静态及文档检查，不改生产、不动 T1／其他工作树、不提交。

补充核对：现有 excluded 能覆盖到达 RAM 后端的 PTE 读写，但漏掉设备分派和 PMA/PMP 提前 fault；完整排除需新增通用调用前置条件入口，由 RISC-V target 注册模型绑定。禁区间接限制 PPN／页表指针的可选值，不改写 PTE；schema 3 的旧缓存不会自动继承新增策略。九段 TOML、区间连续性和相对链接已检查，未做动态验证。

2026-11-15：PMA 第1、2步候选已在指定独立树完成，九段旧编码一致、新 namespace／元数据及通用接口接通，44项定向测试、fmt、编译／release和两次启动通过，未提交、待 Claude review，禁区未实施（[交付](exp/pma-target/impl-1-result.md)）。


<!-- pma-semantics-current -->
**2026-11-15 原子／非对齐语义调查完成（未实施）**：Sail应补AMO区域支持，并修通SC权限／原始对齐检查；香山普通非对齐DRAM可完成、MMIO报5／7、PBMT=NC报4／6，单改PMA配置会遇到拆分绕过；本机六个探针完成、一个MMIO LD因DUT5／NEMU4分歧中止，后两项未跑，无在途进程，不改生产、不提交，见[报告与证据](exp/pma-target/semantics.md)。

2026-11-15 用户后续决定已落实：同一PMA工作树只保留 `[[pma_regions]]`，`atomic`／`backing` 为同表可选字段，44项定向、fmt、一次release及未改动真实配置启动复验通过，旧编码一致；后续禁区复用已有内存数组约束与配套配置、不再增加调用前置条件接口，本轮不实现，未提交、不push（[更新交付](exp/pma-target/impl-1-result.md)）。

**2026-11-15 PMA 第1、2步已合入**：`isarch@1205968e`，单一 `[[pma_regions]]` 与同表可选atomic／backing，PMA解析／编码归RISC-V target；旧九段逐字段一致，44项、fmt、release和真实启动通过。审查清理通用枚举夹具的模型名与过时注释；PMA工作树已删除，后续禁区和Sail缺口未实施，不push。此前候选待review说明仅指合入前，见[本轮报告](exp/pma-target/impl-merge-1-result.md)。

## 普通非对齐候选（2026-11-15，限定验收完成）

父仓库 `775031d4`、Sail `1c44b505`、Isla `83b66fd8`；严格IR、30/30 judge及策略单测通过。未合并、不push，无本轮在途任务；边界见[交付](exp/pma-target/impl-misalign-result.md)。


**普通非对齐（2026-11-15，已合入）**：Sail bddb0d29／Isla 8799be8e，逆序提前翻译已修，32/32 judge；原子分支独立，旧冻结实验不改。[合入与IR影响](exp/pma-target/impl-misalign-merge-result.md)。

**2026-11-16 消融接续**：通用取点修复与实际四臂首请求一致性已通过。当前修复完整认证中通用路径前态检查顺序（3项红绿、相关37项通过），重新认证抽样corpus后继续四臂；正式结果未取得。见[当前结果](exp/ablation/result.md)。

**2026-11-16 消融实际运行**：LOAD四臂小跑16/16三方一致且首请求相同；STORE631份认证后保留438份，正式两随机初值已交scheduler。初始已知问题均记case0，LOAD完整认证继续，暂不推反馈有效性。[当前记录](exp/ablation/result.md)。

- 2026-11-16 全符号超时接续：内存统计已提交独立分支9b182bdd，9＋6项有限测试与release通过；最终64GiB复验待本机准入，LOAD排队30分钟取消、未执行，STORE未投，无RSS／分账实测或遗留进程。旧11bc6c2b及32GiB结果仅作历史证据，不合并／push。[本轮记录](exp/fullsym-timeout/mem-run-result.md)。

**2026-11-16 消融调度调整**：用户经Claude要求全符号化完成前每节点仅一项消融。本机STORE314159、preston STORE42继续；旧LOAD两项取消确认，LOAD42 r3／314159 r4同输入排队，旧进度不计正式数据。32000例目标尚未完成。[说明](exp/ablation/raw/scheduler-move-20261116.md)。

- 2026-11-16 [undo双短探针实测收尾](exp/fullsym-timeout/iter/result.md)：仅候选T16、程序15m／外限20m，约13分钟取消确认。预算失败仍93—95%；LOAD RSS后段趋平，STORE后段更快，旧T32及负载差异不作版本归因。下一步建议失败入口短预算试探，未实施／提交，无遗留。


**2026-11-16 消融长跑收尾（覆盖此前运行／排队状态）**：通用取点修复及四臂小跑首请求一致已通过；两项正式STORE均满12h外限124并确认退出，本轮无运行或排队计算请求。B0 seed42满2000，B1 seed42仅911次完整硬件观察（原始913，末尾2次基础设施失败），B0 seed314159完成636；其余正式无数据，32000例未完成，无反馈效果排名。已补留出覆盖／corpus曲线、共同636例的B0初值方差8；R-XS-001均case0，无新增重放签名候选。低接纳率需在加大旧定义资源与通用接口加入共同硬件输入域（推荐）间决定，未自行改协议或提交。[结果与选项](exp/ablation/result.md)。

- 证明复用续轮收尾：A／B／C／D均未整体过门，任务全退；D43项有限检查通过，12分钟LOAD合并比例仍低，STORE仅优于undo，不judge／延长／提交。后续12→30→60→≤120分钟，含停止宽限总外限≤2h，有希望才升级。[结果](exp/fullsym-timeout/iter/result.md)。

**2026-11-16 v3共同硬件输入域（执行中，覆盖上文待决定状态）**：已按brief-v3实现通用接口及Rust适配配置，4090 LOAD／STORE探针各128/128通过完整目标路径judge及L1并确认退出取回；两初值四臂小跑在4090进行中。正式32000例待首请求一致门槛后提交，nodes仅4090、每任务12h；旧部分数据不混入，不提交／合并。[本轮状态](exp/ablation/status.md)。

**2026-11-16 v3门槛通过／正式提交**：两探针各128/128目标路径judge及L1通过，两子句／两初值四臂64有效例完成，四组首请求逐字段一致。正式32000例已冻结并提交，仅4090、每任务12h；本回合等待结果，不提交／合并。小跑40三方一致、24差分不一致，无新重放签名候选，不能判断反馈效果；旧数据不混入。[本轮结果](exp/ablation/result.md)。

**2026-11-16 v3用户改节点（最新）**：用户已直接将排队的LOAD314159／STORE314159钉到preston，两个42仍限定4090；两LOAD已分别运行、两STORE排队。不得再改nodes或重复提交。仅记录并继续等待，初值与节点绑定的局限另列，不用跨节点墙钟推反馈收益。[节点变更](exp/ablation/raw/v3/user-node-steer.json)。

- 2026-11-16 配置二分收尾：9项STORE短探针全部退出确认；PMP组为主要预算失败诱因，非对齐继续放大；双关约9.8m完整，PMA字段不是已测主因。缓存方向暂停，不改源码、不提交。[差异、数据与模型建议](exp/fullsym-timeout/iter/result.md)。

## 2026-11-16 Claude 汇总（最新，覆盖上文的待办／状态描述）

- **全符号 LOAD/STORE 仍超时**：64GiB 直接复验跑 9 小时+未完成，已停（峰值 RSS LOAD 20GB、STORE 36GB，数据在 [raw/mem64-direct](exp/fullsym-timeout/raw/mem64-direct/)）；直接跑漏了外层 timeout，此后一律套外限。内存不是主矛盾，耗时才是。
- **候选全部未过门**：undo、A（失败记忆）、B（短预算）、C（证明复用）、D（合取包含）、E（延迟可行性）都是“缓存复用／缩预算／延迟查询”同一思路，成功合并／终态未达标，不再做同类变体。
- **配置二分（诊断，不作解决手段）**：12 分钟 STORE 单测，旧配置 1999 终态，现配置 73；符号 PMP 是主因、非对齐放大，PMA 字段不是主因。[结果](exp/fullsym-timeout/iter/result.md)。
- **用户纠正方向**：全符号化是目标，不能砍；只能靠 Isla path merging 等通用机制降低合并拒绝率、降低每次尝试成本，“模型侧建议”作废（已写入 [brief-iter.md](exp/fullsym-timeout/brief-iter.md)“目标约束”）。
- **最新诊断**：pmpCheck 是 64 轮循环，8192 步预算只走完前 13 轮（每轮约 626 步、75 次查询），一次失败约 985 次查询、355 次是分支可行性检查；问题是整个循环摊成一个区域装不下。已让 Codex 改做结构性方案（循环按迭代边界合并）；并整理 [advice-brief.md](exp/fullsym-timeout/advice-brief.md) 交 Fable 子代理评审，意见待回。
- **定位问题的实验规矩**：10、20 分钟起步，逐步到最长 2 小时，数据够就提前取消（已写入 AGENTS.md「实验规矩」）。
- **消融（v3 正式 32000 例）**：节点按用户新规矩改为多放 4090：LOAD/42 在 4090、LOAD/314159 在 preston 运行，两个 STORE 排队且都钉 4090；Codex 会话因内容过滤误报停止，实验靠 scheduler 继续，跑完再开窄任务取数。
- **scheduler**：节点白名单 `nodes` 已随 daemon 重启生效；在途任务热切换（阶段 1–4）实现并通过隔离测试，提交 `4e7718af` 在 `feat/sched-handover-20261116`，未合入、待评审，首次部署需等旧批次结束。
- **Codex 工具**：改为仓库自带 `tools/codex-companion/`（官方插件已卸载），连托管 app-server，新增 steer／无人值守／误报续跑；说明见 USE_CODEX.md。

