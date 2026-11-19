# 2026-11-15 执行接续点（当前，不是最终结果）

用户最新决定：先修通用取点可复现性；同seed／父entry／目标类／首请求，B0/B1/T必须同输入，只改反馈。通用层修，不加RISC-V特例。确认后继续正式四臂。长跑走既有scheduler，本回合等结果，不留脱离进程。不提交、不合并，不改T1、scheduler实现、模型或其他工作树。工作树仍 `.worktree/isla-ablation-20261114`，HEAD4c3557c4，原有大量dirty保留。无subagent，无goal工具。

## 已完成

- 必读入口、brief-v2及原brief、plan/status/result/integration-sources/loop-design/3d/perturb/相关旧实现说明已读。
- 抽样原代码强制path_cap无限、stride1；已改保留配置上限，并以 `--fuzz-inputs` 的 Sampling JSON 控制路径stride/offset及排除SailException。class_cap固定1。sample_stride只减输出不跳过类求解。
- cap1全部正常路径：LOAD3193/3193、STORE2059/2059，错误路径342/152排除；分别2100.759/1549.256程序秒，time整项35:09.70/25:56.87。raw/bounded-all-{load,store}。cap1没有同路径邻类，因此不能满足B。
- cap2补跑已完成：LOAD6278、STORE4118，仍覆盖所有正常路径。raw/bounded-two-{load,store}，程序889.009/667.217秒。不是全守卫类corpus。
- cap2初筛（还未完整judge/L1）：LOAD994条、504路径、490路径有类对；STORE631条、321路径、310路径有类对，6条路径只留下原class_id=1。raw/bounded-two-precheck-*。这说明必须支持抽样类号空洞。
- 原生 `--check-samples` 全LOAD DAG对cap1试跑的8份输入全部1条路径接纳、一致、无不一致，完成18:52.68、RSS约1.94GB：raw/bounded-pilot-judge。
- ModelExecutor原T32每线程全部路径在24G OOM（raw/bounded-smoke-load）；按路径分区但长期保存所有solver仍24G OOM（raw/bounded-smoke-load-partitioned）。已改广播输入批次、路径分区、每路径独立Context用完释放，完整检查所有路径并拒绝重复接纳。raw/bounded-smoke-load-bounded初始8条认证31.35s、内存约3.8GB，进入硬件。
- 该旧小跑（cap1）不合格：B0/B1/B2各2例，T0例644attempt，外限1800秒退出124；首请求相同记录却不同输入，不能比较反馈或宣布DUT新发现。raw/bounded-smoke-load-bounded/run。

## 可复现性根因与修复（已用实际DAG验证，实际四臂首请求还在排队）

- 新增通用诊断模式 `--fuzz-mode reproducibility-probe`，实现 `src/isarch/fuzz/ablation/reproducibility.rs`。只按指定路径认证父输入、对同父/同目标/同随机流重复首请求，不跑emu。
- raw/repro-before/run/reproducibility.json：3父×4次，9次重复均不同；solver_seed每次559959077。raw/repro-trace/formulas中每父4份原始SMT断言/条件文本完全一致；无反馈，无emu。临时debug已从生产代码撤去，smt/query.rs应无本轮diff。
- 通用最小修复：`isla-lib/src/executor/sample_mutation.rs` 删除提前 `drop(parent_solver)`，保留父绑定AST引用到本次取点结束。提前释放其HashMap内AST影响同Context AST编号回收和SAT取值顺序。约束、随机相位、随机填值算法均未改。
- raw/repro-retain/run/reproducibility.json：12/12完全相同。`repro-mutation-green.log` 7通过，`repro-random-green.log`9通过。简单新单测未复现本次问题，已撤去，不虚称其为回归；实际DAG诊断是FAIL→PASS回归。
- 第一次调用Z3 dump_solver_with打印公式使120秒诊断未完成，不当原程序性能数据，见raw/repro-dumps/interpretation.md。原始Rust trace诊断则完成并复现差异。
- `ablation.rs` 已加实际四臂first-request.json记录和first-request-comparison.json断言。Runtime.first_request_only=true、budget1时每臂仅生成首请求，不计作硬件预算；初始硬件观察仍执行。
- 取点批量可达min(batch_size,T32,budget剩余)，硬件独立 `execute_batches` 控制并发workers≤4并保持输入顺序。相关TDD1通过，原fuzz测试31通过；Runtime编译器别名TDD1通过。

## scheduler当前任务

既有daemon PID1301381，queue=`scheduler/runtime/daemon/queue.json`，run=`scheduler/runtime/daemon/run`。不要重启daemon或另起controller。最后状态：其他任务local/preston各占32，4090 No route自动paused；我们的r2排队，不能抢。

- r1 `ablation-repro-arms-load-20261115-r1` 在local启动127，漏布置本机inputs符号链接，isarch/emu均未启动。job8e08f9a6570948e38b89e78fa64c79c3，client cd5cbc5efa134d3caf1f4ea6db2254d3，退出已确认。教训：command_task的local不自动stage inputs。
- 已补齐raw/scheduler-repro-arms-load-r2全部51份input symlink，以新id `ablation-repro-arms-load-20261115-r2` 重提。JSON：raw/scheduler-repro-inputs/task-r2.json、queue-r2.json。任务prefix有systemd --scope MemoryMax24G Swap0，T32，15m外限，首请求模式，4臂×seed42。冻结binary raw/scheduler-repro-inputs/isarch。运行结果本机原地run/，若远端则现有manage_data fetch取需要的输出。
- portable工具链已准备：raw/scheduler-toolchain/inputs.json 24输入，版本GCC14.2.0，static Rust tool-launcher启动同份gcc/cc1/collect2/as/ld/nm/objdump及host loader/libs。本机用此工具链已成功从既有program.S编译ELF。source=`src/isarch/fuzz/tool_launcher.rs`（手动rustc static，未登记Cargo bin，已rustfmt）。父包装器command.rs把ISARCH_TOOLCHAIN设绝对路径并设GCC_EXEC_PREFIX/COMPILER_PATH/LD_LIBRARY_PATH。Runtime::read必须保留compiler别名，不canonicalize到cache hash，否则nm/objdump前缀失效；TDD红绿通过。
- 所有旧exec实验进程已退出；不重复wait已关闭session。CARGO_TARGET_DIR根target-ablation（独占本议题），RUSTFLAGS `-L native=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib -C link-arg=-Wl,-rpath,/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`。

## 源码现在正在做

新增 `Directory::reconfirm_sampled`：只对已完整judge的抽样corpus分配局部连续类号，保留原编号到corpus-source-class-ids.json，仍调用原reconfirm完整检查路径、guard/post唯一性、全部语义字段。普通模式仍严格原rank。classifier仅Ablation用sampled方法。红测试sampled-ranks-red.log已编译失败；绿测试 `cargo test --lib reconfirm_` 正在exec session15463，待看结果。新测试在fuzz/tests.rs尾部。rootRNG任务冻结binary尚不含此修改，但8条旧corpus的class_id均0，不影响首请求验证。

## 后续必须做

1. 等scheduler r2，检查4臂实际首请求一致；源代码generic root修复已12次通过，但不能跳过此门槛。
2. 修小跑发现的独立L1前态问题（还未写代码）：
   - mstatus.MPV是bit39（不是41！MachineLevel.scala明确39），MDT是bit42。原MPRV桥接复制原样mstatus并设置MPRV1+MPP=S，会把原Sail非虚拟S输入里本来不活动的MPV1激活为虚拟访存。应在合成桥接status中清MPV39，保留原样本不改。旧小跑case52原status b56a7a982295cb08，Sail/NEMU AF5，XS missing_trap，可能就是此桥接问题，不能报DUT bug。
   - case112原status ac90cf38d26d9ab0，MDT42=1，硬件/NEMU走RNMI，mcause/mepc仍0，检查器误报mepc。当前M trap observer不支持这种前态，应明确过滤原因 `trap_observer_double_trap` 并计数，不静默清样本MDT或把RNMI算DUT分歧。XS TrapHandleModule及MachineLevel源码已核对。这与通用RNG修复分开，不能用架构过滤掩盖RNG问题。
3. 增加纯corpus认证/过滤阶段（可Runtime.filter_only），完整DAG judge cap2初筛994/631，随后Rust L1完整过滤并导出executable-corpus.jsonl；每个入选entry须认证。用scheduler，两任务T32，不重做完整抽样。完整输入不加前态条件。
4. 正确L1后小规模端到端，两个clause含A/B邻类，旧cap1全A不能作正式验收。
5. 冻结同cache/corpus/种子42,314159/emu/信号/预算，四臂×两clause×两seed×2000=32000；长跑scheduler，在本回合等结果。现阶段正式未启动。
6. T10/留出12已审计纯脉冲，各有源码依据，B2从22593全集扣T/holdout后固定seed抽10。raw/bounded-inputs/{treatment,holdout}-audit.json。T没有合格旧响应的Sbuffer项；非对齐false使跨页拆分不覆盖，须报告局限。不要改模型/IR/缓存。
7. 报告曲线、R-XS-001首次检出（修复版+独立NEMU+未修版重放），独立分歧需judge/重放，corpus增长，两seed方差。旧小跑分歧多为前态问题，不算已确认DUT发现。
8. 更新result.md顶部主结论、ablation/status.md、话题status.md局部摘要，按根规则同步STATUS/TODOs/RESULTS/findings。旧结论保留适用版本，不提交。当前result顶部只是进行中说明，仍含历史前置审计。

## 2026-11-16最新覆盖

通用候选路径缺字段检查顺序已修，3项红绿回归、isla-lib samples相关37项通过。scheduler r2新冻结目录scheduler-filter-inputs-r2；LOAD job429a78a13cb34d0f8d55321afc0fd177本机，STORE jobe057795cf0f4490db82619e081cdeb80在preston，均在跑。桥接重放job49687cc661ba492887e0c47ad04d8ecd已退出0确认25.709秒：case52修复后两版均agree cause5，case112明确过滤MDT。正在补initial corpus共同未修版观察／case0基线／排除初始分歧的度量；新baseline.rs，TDD红编译缺State，绿fuzz测试进行中。filter r2二进制不含此后baseline改动，只有过滤不受影响。正式未启动。

## 2026-11-16第二次最新覆盖（正式STORE已启动，必须回合内等完）

- admission通用修复已完成：samples.rs::judge将required pre检查放bind接纳后，fast.classify放SAT后，check_path_with_judge先judge再核原期望。三个架构无关回归修前三失败；`cargo test -p isla-lib --lib executor::samples` 37通过，fmt。raw/admission-shape-{red,green}.log。红最早错跑root包0测试，已用-p isla-lib覆盖为真实3失败日志。
- baseline.rs新增初始共同硬件观察State：初始检出RXS独立重放后记0、初始mismatch不计新增、曲线case0。`cargo test --lib isarch::fuzz` 37通过（raw/initial-baseline-green.log）；TDD红为缺State的编译失败。已release构建，binary raw/scheduler-smoke-inputs-r3/isarch以及正式input/isarch含此改动。
- filter r2源：raw/scheduler-filter-inputs-r2/isarch不含baseline改动（filter-only不受影响），所有cwd本机input symlink齐全。LOAD job429a78a13cb34d0f8d55321afc0fd177本机，当前512/994，跑约1700秒，RSS3.5G，log scheduler/runtime/daemon/run/clients/9c0ba2a34bfb49f1a4ee7352f0e7e150/console.log，仍在跑。
- STORE filter r2 jobe057795cf0f4490db82619e081cdeb80 preston已退出0确认、738.170秒，631份全认证，L1保留438，排193（177不可DRAM重放+16缺重放字节）。已fetch，用manage_data指定destination实际是tar.gz文件，不是目录！raw/scheduler-corpus-filter-store-r2-fetched为2194507字节归档；其run文件已安全提到raw/scheduler-corpus-filter-store-r2-data/run/。
- 旧case52/112重放job49687cc661ba492887e0c47ad04d8ecd退出0确认25.709秒；raw/scheduler-bridge-replay-r1/run。case52两版三方agree cause5，case112透明排除MDT。不是DUT发现。
- 新小跑r3 LOAD/STORE：raw/scheduler-smoke-inputs-r3/{load,store}-task.json，输入cap2初筛首4对路径8份，完整DAGjudge、L1、两版初始观察、seed42每臂4例。LOAD job8798b9cd95094788a40e9aa7d47b4283本机退出0确认444.242秒，8份L1全保留，16/16三方一致、四臂首请求完全相同，A/B均覆盖。RXS初始即0。四臂attempts23/18/23/23，B1 corpus8→12，其余8；数据raw/scheduler-e2e-load-r3/run。
- STORE小跑jobb6ee818610ab4896bca1b54440310698本机还在跑！log clients/e2bbae7290ac4798b4debe29066789b6/console.log；8份judge后L1保留4，初始RXS0。初始两个entry是Sail/XS一致、NEMU AF7，已独立重放记录初始mismatch；B0完成4例但全是同一NEMU分歧，A1/B3。B1只有2例，约500+attempt被menvcfg非0／MDT过滤；原30分钟无有效输入停止条件生效。不能算DUT发现，也不能说小跑全通过；继续等，勿留下进程。新小跑T未到，但LOAD四臂实测已满足用户first-request门槛，所以开始STORE正式。
- 正式STORE已经提交两项，千万别重复提交：`ablation-formal-store-42-20261116-r1` job8c804cf21c05430db4c580af02558116 preston、`ablation-formal-store-314159-20261116-r1`本机（job见raw/scheduler-formal-inputs-20261116/jobs-store.json）。各seed单任务内四臂×2000，T32 batch32 hardware4，12h外限，原30分钟无有效输入停当前臂逻辑不变。队列与runtime/corpus/源码冻结在raw/scheduler-formal-inputs-20261116/，source/已复制全部改动与untracked源码，不仅git diff。输入同一438份已认证L1 corpus，formal每进程仍重judge。seed42已完成438认证、开始初始硬件观察（约11/438）；seed314159认证256/438。
- 正式LOAD尚未提交，须等994份完整认证、L1过滤（raw/scheduler-corpus-filter-load-r2/run/executable-corpus.jsonl），再在同一个formal inputs目录加load corpus/runtime/task/queue，各seed42/314159四臂×2000，不改STORE现有输入。新binary用formal inputs/isarch。local输入symlink必须全建。
- 没有待poll的exec session；所有编译测试fetch等均已结束，当前只有scheduler上述四个本轮在途任务。不要再wait旧session。daemon1301381不动、不重启、不另起controller、不改nodes配置、不抢T1。每次fetch远端都是tar再提取所需run（路径安全检查），只读取结果不重跑。
- result.md顶部目前是“本轮接续验证”，已写小跑／STORE过滤／case0与正式运行中；后面的先前接续记录保留适用阶段。根STATUS、TODOs、topic status、findings、RESULTS已局部更新，但最终要刷新正式结果。原result历史语句不静默抹掉。
- 尚余：等LOAD认证后提交两项正式LOAD；等STORE小跑停止和四项正式全部结果（不留脱离进程）；从formal输出曲线/summary做留出覆盖、corpus增长、seed方差、独立确认分歧（区分side xs是NEMU分歧，不算DUT新发现）、RXS基线0（不能评检出加速）。不能把incomplete或timeout当PASS。正式现阶段还无mutant结果。

STORE小跑r3最终timeout124，1810.580秒，执行确认；B0=4，B1=2/4、608attempt（605 menvcfg，386 MDT原因重叠），B2/T未运行。任务已退出，不能标小跑全PASS。正式STORE仍运行，不受此单项timeout影响；LOAD认证已到704/994。

## 2026-11-16正式任务全部已提交

LOAD filter r2已退出0确认，3055.517秒，994份全部认证，L1保留648、排346（301内存域、45缺字节），389路径259对。已提交`ablation-formal-load-{42,314159}-20261116-r1`，同formal inputs/isarch、同12h外限，queue-load.json。现四项formal（两类×两seed）全部已提交，目标32000例，不要重复提交。LOAD本地输入symlink已齐全。STORE42远端日志stream摘录滞后，不能用last40当真实进度！只读SSH核查实际initial-hardware已320/438（仍推进）；STORE314159本机initial约164/438。远端地址baiyifan@192.168.103.89，job8c804cf21c05430db4c580af02558116 attempt0004adcc9b0f47488850e40e4ff941f1，work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/scheduler-formal-store-42-r1/run。manage_data summary对活动任务拒绝“attempt未确认结束”，不当执行错误；不要fetch活动任务。每5分钟只读SSH检查远端curves/initial-observation计数即可。当前源码无后续更改，正式inputs/source为实际冻结源。

## 正式LOAD外限调整（2026-11-16，最新）

STORE42远端已完成438初始观察，RXS0，初始replayed signatures3类（side xs/side neither/side nemu），开始B0：143例／752.983 campaign秒（约5.3秒/例）。据实测速率及LOAD更多路径，LOAD外限12h可能不足，已在队列锁下：取消尚未产生mutant的LOAD42 r1（143，cancelled，执行确认，1119.898秒）；将当时排队的LOAD314159 r1改24h并已核对其实际manifest timeout24h启动。随后以新id`ablation-formal-load-42-20261116-r2`、新cwd raw/scheduler-formal-load-42-r2、task load-42-task-r2.json、queue-load-42-r2.json重提同输入24h。不要重复提交。STORE仍r1、12h外限不改，不能改已冻结在途timeout。LOAD314159仍r1；LOAD42以r2为正式有效任务，r1取消证据保留，不算测试失败或正式mutant。raw/scheduler-formal-inputs-20261116/load-timeout-adjustment.json有调整依据。jobs-all.json是旧观察映射，后续从jobs state重新生成含LOAD42r2和LOAD314159实际PID/log/attempt。STORE314159本机初始观察390/438。

## 2026-11-16后续监控（四项正式均在运行，尚不能结束回合）

四个有效正式任务：STORE42 r1 preston job8c804cf21c05430db4c580af02558116，STORE314159 r1本机（jobs-all.json给出job/PID/log）；LOAD314159 r1本机24h；LOAD42 r2本机24h job7ea622e6ca6c4bad90071558cf1e5731，PID2693159，log clients/02c1d47f6e9d4b90b5989bc394ce005d/console.log。旧LOAD42r1已取消确认，无正式mutant，勿重复等待或重提。最新完整映射raw/scheduler-formal-inputs-20261116/jobs-all.json，包含旧已取消r1，筛选时注意排除。

STORE42已完成438初始观察并进入B0，最近只读SSH读到B0=362例，campaign2128秒，留出bins26/signatures42，corpus438，known0。其curves.csv第二行baseline=0,26,24,438,0,0，与STORE314159基线一致。远端stream.log摘录始终滞后last entry40，不代表任务停写；每约5分钟用只读SSH读取实际curves即可，别改scheduler。远端实际run绝对路径在上一段。

STORE314159本机已完成438初始观察，初始RXS0，replayed signatures与seed42相同3类；最近B0=68/2000，campaign1179.444秒，heldout26bins/29signatures。正式mutant阶段速率偏低，瓶颈是每批都全DAG检查，仍沿用原认证口径，不擅改目标路径认证/跳过judge；STORE12h外限可能不足，但当前尚未到，未重启这两项避免丢进度。LOAD最新完整复核314159=416/648，42r2=256/648。无本轮新错误。

四项正式都尚未完成第一臂，不能宣称32000已完成、不能比较反馈有效性；继续回合内等完。每次progress.json含所有历史任务，筛errors必须按jobs-all当前有效job ID，勿把别人的SMT timeout或我们旧r1缺mip错误当本轮新错误。没有exec session待poll。工具用clock.sleep50秒，随后短读取，保持用户进展更新，不写等待脚本、不起controller、不spawn agents。

附：raw/smoke-l1-filter-*只是对带truncated的未judge原导出直接做L1的诊断，全部拒绝“要求完整samples”；已加interpretation.md，不能将0保留混作正式过滤统计。正式完整认证过滤是LOAD648/994、STORE438/631。

## 最新常规监控点（2026-11-16，继续等，不结束回合）

四项正式全部运行，旧LOAD42r1仅为已取消历史。LOAD314159r1与LOAD42r2均已完成648份重新judge，正在初始硬件观察，最新分别228/648、205/648；不是正式mutant例数。STORE42远端B0最新719/2000，campaign7021.465秒，heldout27bins/48signatures；STORE314159本机B0=279/2000，campaign6085.037秒，heldout27bins/39signatures。其一批几分钟未更新曲线后已继续，不是死锁。当前仍无本轮新执行错误，RSS之前约4.6–8GiB，24G限内。两STORE基线均24signatures/26bins，RXS0；初始replayed三类一致。没有任何一项完成B0，更没有正式四臂完成，不要宣称实验完成或有反馈效果结论。继续scheduler等待全部退出及结果分析。请勿因上下文压缩重新读大量旧文档或重复实现/测试；当前无代码工作待做，只有等四项结果、取回远端、汇总表/曲线/方差/局限、更新文档。

## 外部用户调度决定覆盖（2026-11-16，最新，必须读）

Claude在本agent运行时依用户新要求改了队列，见raw/scheduler-move-20261116.md：全符号化完成前，本机只留一项消融，其余走preston；随后确认preston也已有STORE42，故同节点只一项。**旧LOAD314159r1及LOAD42r2已被Claude取消，均143且execution_confirmed=true，分别6460.897／6047.047秒，旧进度按用户说明作废。** 它们目录最后initial228/205条不动是因取消，不是挂住！本agent2026-11-16后续监控误沿旧目录报“仍在运行”，已发现并向用户纠正，不能继续等这些旧目录。

现在有效正式任务：STORE42r1 preston、STORE314159r1本机仍在跑；LOAD42为`ablation-formal-load-42-20261116-r3`，cwd scheduler-formal-load-42-r3，task load-42-task-r2-r3.json；LOAD314159为`ablation-formal-load-314159-20261116-r4`，cwd ...load-314159-r4，task load-314159-task-r4.json，二者24h排队，同binary/corpus/runtime，仅task id变。LOAD314159r3已取消未启动，不再监控。不要重提，不要抢节点，不要把它们放回本机，也不要修改全符号化/T1。新队列id应从queue-status.json每轮核对，不能只读jobs-all旧映射。raw/preston-manual-20261116.md是另一agent的只读预检，确认节点忙而未启动任何手工LOAD，未留进程；不用跟进手工路线，用户当前仍是scheduler等结果。

最近STORE314159 B0已288例（campaign6633.959秒），STORE42之前743例（campaign7533.416秒）；两个STORE持续推进。根result.md、STATUS/TODOs与topic status还没同步这次外部迁移，后续应局部更新当前有效id和旧LOAD取消状态。没有代码改动待做，继续等有效两STORE和两排队LOAD。

最新：STORE42 B0已1035例，STORE314159 B0=362，仍都没完成第一臂。有效任务映射改存raw/scheduler-formal-inputs-20261116/jobs-active.json；按queue-status每轮筛running/queued，可防外部改id后误监控旧目录。LOAD42r3／314159r4各缺全部51份本机input symlink，已按现冻结task.inputs原样补齐（未启动计算、不改队列、来源不变），证据load-restaged-links.json；远端由scheduler自动stage，本机在用户条件解除后可正常启动。

最新监控：STORE42 r1 preston B0=1439/2000，campaign19178.923秒，heldout27 bins/69 signatures；STORE314159 r1本机B0=427/2000，campaign17889.488秒，27/43。初始基线均26 bins/24 signatures，known0。都仍在第一臂，尚无正式反馈结论。两新LOAD（42r3、314159r4）仍排队，勿读旧取消目录。当前RSS约8.9/6.2GiB、无本轮新错误，user节点限制继续。所有代码/构建/相关测试/输入staging已完成，目前仅等scheduler，再统计/报告。没有exec session待poll，不留脱离进程；clock.sleep50s+一次短读取即可，不写等待脚本。

## 最新节点约束收尾（覆盖此前两LOAD排队状态）

旧daemon在fullsym直接LOAD/STORE仍活着时又把LOAD42r3派回本机，违背用户“fullsym完成前本机仅一项消融”。只读确认fullsym进程3215384/3215433仍在（fullsym-mem-20261116，均T32，非fuzz）；不能动它们。根STATUS也明示nodes已合master但当前daemon未重启不生效，不能自行重启。
本agent只取消了LOAD42r3和待执行LOAD314159r4，均已确认：42r3=143、execution_confirmed=true、246.380秒、无正式mutant；314159r4=130且确认未执行。文件load-deferred-node-policy.json保存理由。**现在没有排队LOAD，只有两STORE在跑！** 请勿监控旧LOAD初始目录，不要立即重提导致又落回本机。两个LOAD输入/task/symlink已齐全，不改来源、core32、budget2000、seeds42/314159或24h外限。等用户条件允许（本机当前STORE退出后可放一项、fullsym运行结束，或已有daemon可指定节点）再用新唯一id+cwd提交，继续scheduler，不写自调度/等待脚本、不手工放preston、不重启daemon。若只剩一个合法槽，可先提交一项再按实际节点判断；不能冒险让两项同时落到仍受限制的本机。
最新STORE314159 B0=504，STORE42稍前B0=1909；仍都在第一臂，无正式反馈结论。当前两STORE无新错误、RSS约10/7G。rootresult/status已补此次取消，根STATUS/TODOs待同步为LOAD暂缓提交（不是排队）。

最新正式阶段：STORE42已完成B0=2000/2000，attempts84727，campaign31431.456秒，agree1333、infra0、corpus438不增、heldout74signatures/27bins，初始24/26；RXS0；A1110/B890；无新增重放签名候选。拒绝原因重叠：menvcfg80820／MDT39390／width2811／memory254。B1已开始（之前34例），实际B0/B1首请求parent/target/operator/rng stream及全部pre regs/mem逐字段一致、均非空；小JSON证据raw/formal-store42-first-request-live.json，含完整B0_summary。remote目前glob会出现两arm curves，SSH tail要留足输出或Python只打印目录名+最后行，勿把B0的2000当整任务完成。B2/T尚未开始。
STORE314159仍在B0，约518例，无新错误。两LOAD因用户一项约束已取消暂缓，非排队，后续用新ID按合法准入重新提交。代码不变。rootresult顶部已补首组部分数据，不能说正式四臂已完成或反馈有效；继续回合内等全部结果。


## 2026-11-16 取数／报告接续（当前）

两正式STORE均12h外限124退出，execution_confirmed=true，scheduler errors=[]，完整结果见formal-scheduler-results.json。无本轮消融运行／排队计算请求，LOAD不重提。STORE42最终：B0=2000/2000，84727请求，31431.455580秒，heldout74/27，corpus438；B1=913/2000，21952请求，9473.352864秒，heldout52/27，原始corpus868。B1末尾case912/913 infrastructure=true，只有911次完整观察、corpus867；曲线截止911，不改原文件。STORE314159 B0=636/2000，32384请求，39700.292153秒，heldout50/27，corpus438。三组均RXS首次0、new candidate=[]。正式满额1/16，记录3549次执行、3547次完整观察。

通过只读SSH先取10份原文summary/curves/first-request/initial摘要到formal-store42-curated.json，并按安全相对路径恢复到formal-store42-r1-data/run/，用于分析；不修改远端、未重跑。formal-store42-certified-audit.json对远端两arm全部certified.jsonl逐条检查，全部guard/post unique，B0 sides both1333/xs330/nemu271/neither66，B1 both575/xs179/nemu101/neither56/infra2；没有新重放候选。

raw/analyze-formal-partial.py是离线统计绘图，使用系统/usr/bin/python3已有matplotlib/CJK字体，不参与Rust fuzz实现。完整性断言、原文首请求逐字段比较、局部本机636份逐条认证记录复核已通过。输出formal-partial-analysis/{summary.json,checkpoints.csv,curves.png,curves.svg}；图已目检。B0共同636例签名46/50、均值48、样本方差8、sd2.828；B1为48；共同911例seed42 B0=59/B1=52。2000例方差均不可估计。

result.md顶部已写最终部分结论、修复验证、数据、曲线、低接纳率、选择A/B及退出。同步ablation/status、plan、topic/status、root STATUS/TODOs/RESULTS/findings/overview，旧status备份raw/status-before-formal-timeout.md；不提交、不合并、未改生产源码。报告最新链接已检查存在。

已用request_user_input_async问用户下一轮选A（保持整个类取点，增预算按臂scheduler）或B（推荐通用接口加入共同硬件输入域，复验首请求后重冻重跑），理由是brief-v2要求设计选择由用户/Claude定；尚未收到答复，不实施依赖此选择的代码或长跑。

唯一待poll执行session仍为78747（manage_data.py preston job8c804cf21c05430db4c580af02558116完整fetch）。已经运行二十余分钟，部分归档约312MiB，持续增长，远端regular文件总20.82GB；/proc只读确认worker3243023正在归档B0 case-033292/fixed/stdout.log，不是挂起。不要另起fetch。完整归档正式文件raw/formal-store42-r1.tar.gz尚未就绪；任务结束前必须等fetch收尾。届时安全只提取需要的run常规文件、拒绝路径穿越，已取原文存在则逐字节比对不覆盖；可选提取完整certified记录及基础设施末两例。把归档对照和最终无本轮队列记录写证据，再更新result/status去掉“取回收尾中”。除此没有待poll session。
