# STATUS — 仓库当前待办与状态（只保留最新）

本文件是"现在要做什么、做到哪、谁在做"的唯一实时看板，可由多个 AI agent 和人共同维护，随 Git 提交，用来表示仓库当前状态并支持随时恢复。规则见文末"维护规则"。长期目标看 [specs/GOAL.md](specs/GOAL.md)；逐次验证结果看 [docs/RESULTS.md](docs/RESULTS.md)；历史过程看各议题 `agents/<topic>/status.md` 和 [specs/TODOs.md](specs/TODOs.md)。

最后更新：2026-11-12（T1、T2、T3更新）

## 话题总览

| 话题 | 目的 | 状态 | 负责人 |
| --- | --- | --- | --- |
| T1 全 clause path merge 符号执行 | 347 个 clause 全部在 2h 内无错误、无 panic、无未完成路径地跑完，不用 execution limit | 主确认314/347（名单与可重建来源见 [docs/baseline-314.md](docs/baseline-314.md)）；原语基线上的整数向量合并已接纳，30目标及888旧输入全部通过 | Claude（调度）+ Codex 会话 |
| T2 fuzzing 策略探索 | 基于已跑完的符号执行结果，探索 fuzzing 怎么做、策略是什么 | 修复版 emu 就绪；E1/E2 实验进行中；campaign 四场景 4000 例已完成（[状态](agents/fuzz_strategy_20261112/status.md)） | Claude（讨论）+ agy／Codex 辅助 |
| T3 testcase 生成与差分执行迁到 Rust | 去掉 Rust 拉起 Python worker 的长管线，汇编生成、编译、emu 运行、三方判定都在 isarch 内 | L1 完成未提交；L2/L3 进行中，做完再统一 review 合并（[状态](agents/rust_testcase_20261112/status.md)） | Claude（设计）+ Codex（实现） |

话题之间目的不同、互不依赖；每个话题只改自己的段落。新增话题按下面的段落格式追加到总览表和正文。

## T1 全 clause path merge 符号执行

**目标与约束**：347个clause在path merge下2h内正常结束；不加execution limit、workaround、ordered_symbolic_retries或已禁PPN绕过，不固定x1，不改模型标准行为。第84轮不新启本机isarch，4090优先、preston补位；使用已提交scheduler的单任务scope／RSS保护，不因旧20GiB节点底线全停。磁盘／缓存与真实基础设施保护保留，单项求解错误按本批授权记录后接续其他未跑项。

**当前进度**：主确认314/347。整数向量候选已在原语新基线上合并并接纳；16个整数向量＋13个原语＋WMVVTYPE共30目标全部≤7200秒完整完成，7组888旧输入全部接纳且后态一致。37任务为36 finished、C_FLW按RV64D不适用，最终错误／超时／未完成／遗漏均0；仅新增WMVVTYPE，其他为复验。最长VVTYPE1473.662秒，最大采样RSS为RMVVTYPE21.386GiB；本线全部退出、预约0、远端残留0。[最终追加报告](agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**VISG与未确认浮点复测（2026-11-14，新daemon已提交）**：float18共18项已用append_queue追加常驻daemon，id为float18-CLAUSE-r1，timeout120m／T32／当前基线，初始queued18。标准command_task携带原glibc/atomic Z3，实际summary再验收；不动fflags/seg手工任务和占位。主确认314/347，旧R7不能并入，VISG未测。[证据](agents/pathmerge_remote_20261110/unconfirmed-list.md)。

**整数向量合并验收（2026-11-13，已接纳本地基线）**：Isla为3779c1b2原语父版＋保留的实际dirty＋本线5件生产文件增量；534件原语源码不变，模型自有12ce9bba叠于bc5aa9a2，乘法降宽仅一份。10项定向测试、fmt／release、严格IR及37任务全部通过。CURRENT三入口现指向isarch-int-vector-integrated-v1／合并严格IR／12ce9bba模型；原语binary、R5 IR、源树与冻结R9保留。主登记integer-vector-baseline.json，旧确认按语义继承、未全347重跑；未push或改gitlink。

**第79轮探针结论**：两项均未完成。RFWVVTYPE本机跑满2h外限，采样峰值RSS107.07GiB；VFUNARY1在4090运行1909.141秒后内部600秒SMT超时，6条超时记录均在fdext_regs.sail523行，最长601.807秒，峰值RSS15.52GiB。未触发资源保护，主确认未增加，未修改默认值。探针结束后另一会话已启动并收尾第80轮，保留其新STOP。[探针与证据](agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。

**本批执行方式**：30目标与7组888旧输入均使用同一合并二进制／严格IR／原语配置，atomic Z3／原生default／path-merging／T32／外限7200秒／默认SMT60秒／32GiB单任务scope。scheduler fdfbf6ca默认抗波动，未改其源码；4090优先但持锁，实际37任务全部preston、各一个attempt。短暂RPC超时均恢复至原attempt；完整日志0合并拒绝／0超时。事件常驻已结束，未新启本机isarch或远端轮询；旧证据／monitor保留。

**循环合并版本（历史冻结参照）**：当前本地入口已采用上述合并版；以下保留R9与第83轮当时的来源／资源口径。冻结临时工作树（已不保证存在）（第七轮源码＋第九轮通用除法降宽补丁，已独审）；不采用第八轮General入口。第83轮仅VVMTYPE本机96GiB，其余本批32GiB；单项RSS触线不全停是用户本批例外，不改scheduler通用资源默认。[交付与独审](临时工作树（已不保证存在）)。

**terra监控**：第83轮共50次gpt-6.1-terra只读复核（准备9、实际41），追加monitor-20261112b.log；最终复核18:05:35完成，driver、监控和资源守护均已退出。9项完整日志无SMT超时／panic／Poison／unknown_extern记录，未确认旧attempt为0。实际段65条基础设施审计事件含正常重试／恢复／资源停止，不能当65次任务失败。

**seg／整寄存器修复（2026-11-14，三CPU样本已齐／R18实测中）**：三代表CPU主要在SMT／Z3（98.5%–99.7%样本，包含比例），热点range_util:22／pma:112。R17 VLSEG原次2h未完成、error0、采样峰值RSS3.193GiB；另两诊断原次手工运行中。R18查询前缀复用已通过组件与MRET旧4输入，VLSEG代表手工在途；其余8项未盲跑。旧自动器已停，新任务改用6adba182常驻daemon，不重放旧进程；所有预算保持，尚无新9项PASS。[报告](agents/pathmerge_remote_20261110/seg-fix-results.md)。

**原语方案（2026-11-13，已接纳本地基线）**：KF1修复后完整29.849秒／6条／0.627GiB；stable_pack的MVVCOMPRESS完整9.363秒／18条／0.876GiB。合并后11目标全部复验，25项按预期结束、888旧输入全部接纳且后态一致；主确认286→298/347（新增12，KF1不重复计数）。该轮采用入口为isarch-primop-abc-v1／严格R5／模型bc5aa9a2，原语内容现已保留在上述整数向量合并版中，Isla本地3779c1b2；冻结R9及他人候选保留，未push或改gitlink，未全347复测。本线controller退出、预约0。[逐项耗时、瓶颈与证据](agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**WMVVTYPE 专线（专线验收完成，已随整数向量并入）**：原独立候选4090完整117.351秒／60条，906库测试通过，定位1912行宽乘法范围证明。其通用补丁已与第84轮重复内容去重，在原语新基线合并后preston复验39.939秒／60条完整；本次新增主确认1。默认SMT60秒、模型标准行为与冻结R9保持，未重复906测试。[专线证据](agents/pathmerge_remote_20261110/wmvv-results.md)；[合并验收](agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**浮点异常候选（验收完成，未并入）**：独立模型0082b1bf仅改IEEE异常文件，sqrt/add/sub/mul/div数学及源码独审、严格新IR、35/327/8860 helper通过；两版五向量均SMT失败。R2七旧FP均完成、32旧样本全部接纳且后态一致，F_BIN_RM_TYPE_S因一次合并拒绝生成24→25条；继承框架失败未改。不建议累计补丁整体并入，集成R9保持不变。[数据、范围与建议](agents/pathmerge_remote_20261110/fpexc-results.md)。

**汇合点条件候选（fflags R10旧输入714全过，首目标失联，未并入）**：六回归完整、714全部接纳且后态一致；TDD28/库940/原缺IR七/fmt/release/独审过。五目标交现有daemon后仅RFW/4090实际启动，末次约695秒无SMT错误、RSS至少40.9GiB，之后SSH失联，结束UNKNOWN；本线单job取消，daemon按基础设施策略自行退出，另四目标未启动。旧监督3786614/isarch3786618是否退出未确认，不重放、不自行起controller；五目标与18附测未验收，不改CURRENT。[报告](agents/pathmerge_remote_20261110/fflags-isla-report.md)。

**待办**

- [ ] 依据[异常算法候选结果](agents/pathmerge_remote_20261110/fpexc-results.md)决定后续：R2最终VF超时已从VSQRT移到VREC7，归约仍难解；五向量均未完成，不建议累计补丁整体并入。候选未改集成／冻结二进制，默认SMT60秒不变。
- [ ] IR 与模型：softfloat 函数体（来自 sail-riscv d79d8b32）、`get_16_random_bits` 改模型侧 `$ifdef SYMBOLIC`、LOAD_FP 的 `word_width` 约束（isla-sail），已在 IR 重新生成中落地的部分与未落地的部分待核对后写在这里。
- [ ] 提交整理：集成树 临时工作树（已不保证存在） 的未提交改动（延迟解析工具链、查询分流、无用格式化删除等）经 review 后分块提交；根仓 scheduler 与 `remote-run` skill 改动同样待提交。合并到 master 和子模块 gitlink 先问用户。
- [ ] 全部完成后：更新 `specs/TODOs.md`、`docs/RESULTS.md`、`agents/findings.md`，向用户出最终报告。

**进行中的会话**（会话结束要在这里更新或删除）

| 会话 | 做什么 | 可写范围 |
| --- | --- | --- |
| Z3 Codex `01a1c887-cc61-7171-810b-7c90cb24902c` | Z3 锁争用候选 | 只写 临时工作树（已不保证存在） |

**待用户决定**：第79轮单次SMT默认值是否推广仍由Claude与用户决定。第83轮未完成整数向量已由第84轮全部补齐；旧STOP及资源／环境失败证据保留。

## T2 fuzzing 策略探索

**PMA 第1、2步（2026-11-15，已合入）**：Isla `isarch@1205968e`，只保留 `[[pma_regions]]`，atomic／backing 为同表可选元数据；解析、编码和符号 size 初始化已归 RISC-V target。旧九段编码逐字段一致，44项定向、fmt、独立release及真实配置启动通过；审查修正通用枚举夹具的模型名残留及过时注释，无未关闭的合入阻塞。PMA 工作树已删除，其他工作树保留；第3–6步禁区与Sail模型缺口未实施，不push。[合入报告](agents/fuzz_strategy_20261112/exp/pma-target/impl-merge-1-result.md)。

**第4块计时诊断（2026-11-15，已合入）**：Isla `isarch@2542b1f5`，父gitlink随本轮更新。计时2项、诊断6项及诊断模块5项（重叠，共8项不同测试）、fmt和独立release通过；本轮未发现新阻塞问题，无新增源码修复。区域外求解是最大共同成本，区域内最大浪费为 `step_budget`；通用查询复用实验负收益已撤回，只合入诊断。计时工作树已在保存小证据后删除，消融及其他工作树保留；不push。[合入报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-4-result.md)。以下第3步版本与未提交说明保留其历史范围。

**目标**：在 T1 已跑完的符号执行结果（corpus entry 的来源）上，探索 fuzzing 的做法和策略。术语遵循 [AGENTS.md](AGENTS.md) 的 corpus / corpus entry。

**已定（2026-11-12 用户）**：变异的本质是在符号执行解空间里取点，不是“挑字段改”；用 MPRV+MPP／MRET 设置符号特权级是实现手段，不是要放宽的限制；多指令序列支持搁置；ground truth 清单等 campaign 结果出来再议；先解决会阻塞实验的已知问题，汇报从简。

**现状**：
- 通用合并四块及v13已审查合入Isla `isarch@4c3557c4`，父gitlink随本轮文档更新；111项定向测试、fmt和release通过。第3d冻结候选LOAD45.98分钟／STORE17.15分钟均complete且各3/3 judge通过；3a LOAD触发32GiB RSS保护，跨节点不算纯加速比，基线STORE交叉judge未完成。3e仍用原二进制，工作树保留，不push。此前各块“未提交”及短预算未完成记录只代表当时状态。[合并报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-3-result.md)。
- 第2块E-cfg LOAD语义补验完成：旧582/582份被新DAG接纳且后态一致，新71/71类代表双向judge通过；旧代表命中新78类，8类各承载64个具体更新位置。146条路径口径已作废，有限范围按简报判据通过；程序只读、进程全退、未提交。[报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-result.md)。
- cache-fuzz E-cfg限定缓存检查完成：LOAD582类／STORE584类现场、缓存和judge身份一致，初始corpus全部认证，各50/50 mutant认证；4090复用corpus加载／认证完成。两缓存保留来源68条排除区错误、均partial，全开方向不再重跑。未Git提交。[报告](agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)。
- 原 `cache/` 轮次收尾：两份快照各 148 条路径、errors=68、partial；LOAD 本机／4090 的 12 个检查输入一致，STORE 现场／缓存均因路径身份变化认证失败。全类一致性未验证，未改 Rust，不作为 v2 全符号验收。[报告](agents/fuzz_strategy_20261112/exp/cache/result.md)。
- 缓存 v2 在准备阶段按 brief 停止：已有双格式读写与跳过探索，但读后只能认证已有 corpus，缺少从缓存独立枚举初始 corpus 的入口；需要改 Rust，本轮未实现、未启动 LOAD/STORE 探索或远端验证。[报告与最小方案](agents/fuzz_strategy_20261112/exp/cache-v2/result.md)。
- 求解时给没约束的值取随机（Z3 `sat.phase=random` 加 Isla 对完全无约束变量填值，种子可复现，不传选项行为不变）：Codex 已做完，在 临时工作树（已不保证存在），未审查未提交；Sv39 LOAD/STORE 数据寄存器非零率 0%→100%，judge 接纳 100%。
- XiangShan 本地已更新到 511ca530d 并打上 #6903 的移植（用户 fork `msuadOf/XiangShan` 分支 `fix-tlb-pf-over-ppn-af`，提交 3f20ac89e），clang 构建 `EMU_THREADS=4`；已知问题 R-XS-001 不再触发（12 个样本修复版 12/12 通过，基线版 12/12 分歧）。基线版与旧版 emu 已备份在 `difftest-xiangshan/emu-*`。
- agy carbon 反馈信号研究报告已出（[报告](agents/fuzz_strategy_20261112/ideas/out-carbon-feedback.md)）：`[PERF ]` 22,593 个计数器和 27 类 Difftest 探针不重编即可用；它认为 X3 的“类内无区分”是样本偏差，待验证。
- 实验 E1 已完成（[结果](agents/fuzz_strategy_20261112/exp/e1/result.md)）：4KB 叶页类的页表计数器 100% 非零，重复 40/40 一致，排除总周期混杂后 59% 的同类输入组仍有页表事件分化（样本 x1 固定、94% 为异常用例，只限这批样本）；E2（放开 x1 取点对比，Codex）进行中；E3（双指令）因缺序列支持搁置。
- 大规模 campaign 已完成：Sv39 LOAD/STORE 与 Sv48 LOAD 各 1000 agree；Sv48 STORE 998 agree、2 次远端超时，本机独立重放 2/2 agree。正式分歧及 R-XS-001 均为 0；冒烟各 50/50、public-4090server 等价性 20/20。配置修正、历史失败、并发偏差与模型探索 partial 均见 [报告](agents/rust_testcase_20261112/campaign-20261112/report.md)。

**待办**

- [ ] E1、E2 出结果后，决定反馈信号怎么用。
- [ ] X2 动态部分（其他 GPR 哨兵检查）重做（Codex 连续断流，可能自己跑）。
- [ ] 随机填值改动的审查与合并：等 T3 的 L2/L3 做完一起 review。


## T3 testcase 生成与差分执行迁到 Rust

**目标**：fuzz 主线只在 Rust isarch 内；现在差分一步由 Rust 拉起 Python worker（`isla/src/isarch/fuzz/difftest.rs`、`isla/tools/fuzz/paging_worker.py`），要把汇编生成、编译、emu 运行、三方判定迁到 Rust（2026-11-12 用户决定）。参考 isla-testgen 的 Rust 写法。

**现状**：L1（Rust 生成汇编、链接脚本并编译，含出口布局检查）已完成并通过 20 个真实样本的金标准、12 项新增测试和 8 组新旧 ELF 实机对照，在 临时工作树（已不保证存在），未审查未提交。步骤 0 结论：高地址（如 0x501e4000000）不能由 ELF 装载（boot 只装载连续紧凑的内存，高地址是启动后写入的 RAM），内存与寄存器初值用“数据表加循环”。L2、L3 进行中。

**待办**

- [ ] L2：Rust 直接启动 emu、超时与进程组清理、日志分类，去掉 Python worker。
- [ ] L3：三方判定与已知问题规则迁到 Rust。
- [ ] L1、L2、L3 和随机填值做完后统一 review，再合并。

## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。

## scheduler 网络恢复候选

独立副本已完成并通过148项测试；增量补丁根仓 --check 通过，根 scheduler 与第82轮未替换。待 Claude 在第82轮结束后合入并复验。详见[报告](agents/pathmerge_remote_20261110/scheduler-resilience-report.md)。


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](agents/pathmerge_remote_20261110/scheduler-hotreload-report.md)。


## scheduler 单任务内存保护

2026-11-13已提交master fdfbf6ca：新run不再因节点20GiB底线全停，RSS／scope OOM仅结束本任务；真实错误及磁盘等规则保留。两远端scope已验证并启用，现有历史run不追溯改写。[报告](agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。

## 普通非对齐访问（2026-11-15，独立候选）

实施与限定验收完成：Sail `1c44b505`、Isla `83b66fd8`，严格 IR／30份样本完整 judge／区域策略单测通过；全符号长探索等仍未验证。仅提交任务分支，不合并、不推送，无本轮在途任务。见[交付](agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-result.md)。
