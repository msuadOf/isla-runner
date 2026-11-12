# STATUS — 仓库当前待办与状态（只保留最新）

本文件是"现在要做什么、做到哪、谁在做"的唯一实时看板，可由多个 AI agent 和人共同维护，随 Git 提交，用来表示仓库当前状态并支持随时恢复。规则见文末"维护规则"。长期目标看 [specs/GOAL.md](specs/GOAL.md)；逐次验证结果看 [docs/RESULTS.md](docs/RESULTS.md)；历史过程看各议题 `agents/<topic>/status.md` 和 [specs/TODOs.md](specs/TODOs.md)。

最后更新：2026-11-12（T1、T2、T3更新）

## 话题总览

| 话题 | 目的 | 状态 | 负责人 |
| --- | --- | --- | --- |
| T1 全 clause path merge 符号执行 | 347 个 clause 全部在 2h 内无错误、无 panic、无未完成路径地跑完，不用 execution limit | 主确认286/347；第83轮节点20GiB保护全停，已收尾，仍有未跑项 | Claude（调度）+ Codex 会话 |
| T2 fuzzing 策略探索 | 基于已跑完的符号执行结果，探索 fuzzing 怎么做、策略是什么 | 修复版 emu 就绪；E1/E2 实验和大规模 campaign 进行中（[状态](agents/fuzz_strategy_20261112/status.md)） | Claude（讨论）+ agy／Codex 辅助 |
| T3 testcase 生成与差分执行迁到 Rust | 去掉 Rust 拉起 Python worker 的长管线，汇编生成、编译、emu 运行、三方判定都在 isarch 内 | L1 完成未提交；L2/L3 进行中，做完再统一 review 合并（[状态](agents/rust_testcase_20261112/status.md)） | Claude（设计）+ Codex（实现） |

话题之间目的不同、互不依赖；每个话题只改自己的段落。新增话题按下面的段落格式追加到总览表和正文。

## T1 全 clause path merge 符号执行

**目标与约束**：347个clause在path merge下2h内正常结束；不加execution limit、workaround、ordered_symbolic_retries或已禁PPN绕过，不固定x1，不改模型标准行为。第83轮按用户授权：单项执行错误与任务RSS触线只结束该项；VVMTYPE固定本机96GiB，其余32GiB，本机保留60GiB余量。节点可用内存低于20GiB、OOM计数增加或磁盘／缓存保护仍全停；其他批次默认规则不变。

**当前进度**：确认286/347。第83轮VVCMPTYPE完整204条（1505.564秒、峰值13.109GiB）；四次单项RSS终止均正常接续。最终4090可用内存19.922230GiB触20GiB保留底线，VVMSTYPE节点资源终止、VXCMPTYPE取消，7项未派；VVTYPE／VVMTYPE两项适配器补跑尚未执行。0墙钟超时、0求解错误，全部本批进程和预约归零，STOP保留。[逐项报告](agents/pathmerge_remote_20261110/round83-int-vector-results.md)。

**第79轮探针结论**：两项均未完成。RFWVVTYPE本机跑满2h外限，采样峰值RSS107.07GiB；VFUNARY1在4090运行1909.141秒后内部600秒SMT超时，6条超时记录均在fdext_regs.sail523行，最长601.807秒，峰值RSS15.52GiB。未触发资源保护，主确认未增加，未修改默认值。探针结束后另一会话已启动并收尾第80轮，保留其新STOP。[探针与证据](agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。

**本批执行方式**：第83轮专用单项run隔离RSS与求解错误，不改scheduler默认。VVMTYPE仅本机96GiB、其余32GiB，本机60GiB余量；节点20GiB／OOM／磁盘仍全停。本机复用原生监督器，不创建第二controller；远端按owner准入。17项专用测试4.116秒通过；原生抗波动实际恢复及统计环境修复证据已记录。三份配置已同步4090优先，驻留外层旧排序缓存限制如实保留，未重启已跑任务。[方案](agents/pathmerge_remote_20261110/round83-int-vector-plan.md)。

**循环合并版本**：冻结`.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`（第七轮源码＋第九轮通用除法降宽补丁，已独审）；不采用第八轮General入口。第83轮仅VVMTYPE本机96GiB，其余本批32GiB；单项RSS触线不全停是用户本批例外，不改scheduler通用资源默认。[交付与独审](.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/status.md)。

**terra监控**：第83轮共50次gpt-6.1-terra只读复核（准备9、实际41），追加monitor-20261112b.log；最终复核18:05:35完成，driver、监控和资源守护均已退出。9项完整日志无SMT超时／panic／Poison／unknown_extern记录，未确认旧attempt为0。实际段65条基础设施审计事件含正常重试／恢复／资源停止，不能当65次任务失败。

**seg／整寄存器诊断**：已完成九项历史取证及四代表各1800秒独立诊断。旧最后尝试均为第75轮1145秒；round9下VLXSEGTYPE已证实单次SMT导致9条路径错误及1次最终收集超时，VLSEG／VSSEG另有可回退的慢SMT，PMA静态效应摘要是通用合并障碍候选。四项均外限退出，采样峰值10.88／12.88／15.30／20.80GiB，无内存触线；2h完整完成未验证。27次terra调用26完成、1次基础设施超时，最终复核成功，后台退出。未改生产或主队列。[逐项结论与证据](agents/pathmerge_remote_20261110/seg-diagnosis-report.md)。

**原语方案**：步骤3–4通用查表／VIOTA前缀及严格r3 IR已完成；lookup候选EF520.845秒、SM4R1866.737秒、VIOTA148.338秒完整，KF1仍触32GiB。新通用重放DAG优化921库／241顶层通过，最终BIN已构建，待远端整项及888旧样本验收，暂不合入。会话中断已核对退出证据；后续isarch仅远端，4090优先100，当前两节点主队列占用，独立调度和terra常驻。MVVCOMPRESS不做。[计划](agents/pathmerge_remote_20261110/primitive-step34-plan.md)／[结果](agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**浮点异常候选（验收完成，未并入）**：独立模型0082b1bf仅改IEEE异常文件，sqrt/add/sub/mul/div数学及源码独审、严格新IR、35/327/8860 helper通过；两版五向量均SMT失败。R2七旧FP均完成、32旧样本全部接纳且后态一致，F_BIN_RM_TYPE_S因一次合并拒绝生成24→25条；继承框架失败未改。不建议累计补丁整体并入，集成R9保持不变。[数据、范围与建议](agents/pathmerge_remote_20261110/fpexc-results.md)。

**待办**

- [ ] 在节点余量安排后接续第83轮未完成项：7项未派、VXCMPTYPE随全停取消、VVTYPE／VVMTYPE适配器问题待补跑。新资源STOP保留；完整清单、原配置和触发证据见第83轮报告。
- [ ] 单独处理第80轮WMVVTYPE在vext_arith_insts.sail1912行的内部SMT超时；该项不跑第81／82／83轮，也不阻塞本批其余项，不擅自放宽单次SMT默认值。
- [ ] 依据[异常算法候选结果](agents/pathmerge_remote_20261110/fpexc-results.md)决定后续：R2最终VF超时已从VSQRT移到VREC7，归约仍难解；五向量均未完成，不建议累计补丁整体并入。候选未改集成／冻结二进制，默认SMT60秒不变。
- [ ] IR 与模型：softfloat 函数体（来自 sail-riscv d79d8b32）、`get_16_random_bits` 改模型侧 `$ifdef SYMBOLIC`、LOAD_FP 的 `word_width` 约束（isla-sail），已在 IR 重新生成中落地的部分与未落地的部分待核对后写在这里。
- [ ] 提交整理：集成树 `.worktree/isla-integration-20261110/` 的未提交改动（延迟解析工具链、查询分流、无用格式化删除等）经 review 后分块提交；根仓 scheduler 与 `remote-run` skill 改动同样待提交。合并到 master 和子模块 gitlink 先问用户。
- [ ] 全部完成后：更新 `specs/TODOs.md`、`docs/RESULTS.md`、`agents/findings.md`，向用户出最终报告。

**进行中的会话**（会话结束要在这里更新或删除）

| 会话 | 做什么 | 可写范围 |
| --- | --- | --- |
| fflags-cond Codex | v2库916/顶层仅原缺IR7失败，四目标523处SMT错误；VF0在preston继续，随后旧样本回归；新isarch仅远端 | `.worktree/isla-fflagscond-20261112/`、本专题报告及T1条目；不改模型/集成/主队列 |
| Z3 Codex `01a1c887-cc61-7171-810b-7c90cb24902c` | Z3 锁争用候选 | 只写 `.worktree/z3-lock-20261111/` |

**待用户决定**：第80轮WMVVTYPE内部SMT错误的单独处理；第79轮单次SMT默认值是否推广仍由Claude与用户决定。第83轮两项统计环境问题已修复，但新节点内存全停阻止补跑；未完成队列需在资源安排后接续，20GiB全局规则未放宽。

## T2 fuzzing 策略探索

**目标**：在 T1 已跑完的符号执行结果（corpus entry 的来源）上，探索 fuzzing 的做法和策略。术语遵循 [AGENTS.md](AGENTS.md) 的 corpus / corpus entry。

**已定（2026-11-12 用户）**：变异的本质是在符号执行解空间里取点，不是“挑字段改”；用 MPRV+MPP／MRET 设置符号特权级是实现手段，不是要放宽的限制；多指令序列支持搁置；ground truth 清单等 campaign 结果出来再议；先解决会阻塞实验的已知问题，汇报从简。

**现状**：
- 求解时给没约束的值取随机（Z3 `sat.phase=random` 加 Isla 对完全无约束变量填值，种子可复现，不传选项行为不变）：Codex 已做完，在 `.worktree/isla-randfill-20261112`，未审查未提交；Sv39 LOAD/STORE 数据寄存器非零率 0%→100%，judge 接纳 100%。
- XiangShan 本地已更新到 511ca530d 并打上 #6903 的移植（用户 fork `msuadOf/XiangShan` 分支 `fix-tlb-pf-over-ppn-af`，提交 3f20ac89e），clang 构建 `EMU_THREADS=4`；已知问题 R-XS-001 不再触发（12 个样本修复版 12/12 通过，基线版 12/12 分歧）。基线版与旧版 emu 已备份在 `difftest-xiangshan/emu-*`。
- agy carbon 反馈信号研究报告已出（[报告](agents/fuzz_strategy_20261112/ideas/out-carbon-feedback.md)）：`[PERF ]` 22,593 个计数器和 27 类 Difftest 探针不重编即可用；它认为 X3 的“类内无区分”是样本偏差，待验证。
- 实验 E1 已完成（[结果](agents/fuzz_strategy_20261112/exp/e1/result.md)）：4KB 叶页类的页表计数器 100% 非零，重复 40/40 一致，排除总周期混杂后 59% 的同类输入组仍有页表事件分化（样本 x1 固定、94% 为异常用例，只限这批样本）；E2（放开 x1 取点对比，Codex）进行中；E3（双指令）因缺序列支持搁置。
- 大规模 campaign（修复版 emu + 随机填值）已启动：先跑 Sv39 LOAD/STORE 各 50 例本机冒烟，再做远端 20 例等价性和四场景各 1000 例。仅用 T8、本机 emu≤4，进度见 [campaign-progress.md](agents/rust_testcase_20261112/campaign-progress.md)。

**待办**

- [ ] 完成修复版 campaign 的本机冒烟、远端等价性及四场景各 1000 例，分组报告新分歧；结果出来再议 ground truth。
- [ ] E1、E2 出结果后，决定反馈信号怎么用。
- [ ] X2 动态部分（其他 GPR 哨兵检查）重做（Codex 连续断流，可能自己跑）。
- [ ] 随机填值改动的审查与合并：等 T3 的 L2/L3 做完一起 review。

## T3 testcase 生成与差分执行迁到 Rust

**目标**：fuzz 主线只在 Rust isarch 内；现在差分一步由 Rust 拉起 Python worker（`isla/src/isarch/fuzz/difftest.rs`、`isla/tools/fuzz/paging_worker.py`），要把汇编生成、编译、emu 运行、三方判定迁到 Rust（2026-11-12 用户决定）。参考 isla-testgen 的 Rust 写法。

**现状**：L1（Rust 生成汇编、链接脚本并编译，含出口布局检查）已完成并通过 20 个真实样本的金标准、12 项新增测试和 8 组新旧 ELF 实机对照，在 `.worktree/isla-testcase-20261112`，未审查未提交。步骤 0 结论：高地址（如 0x501e4000000）不能由 ELF 装载（boot 只装载连续紧凑的内存，高地址是启动后写入的 RAM），内存与寄存器初值用“数据表加循环”。L2、L3 进行中。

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
