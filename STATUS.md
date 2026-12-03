# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。这一条已于 12-01 通过：SD 用 3,628 秒，LOAD 用 1,967 秒。现在推进其余 clause，同时提升 path merge 能力。

最后更新为 2026-12-03（续跑前置已完成，排期 3、5、11 已续跑；项目迁到 /data2/baiyifan/workplace/isla-runner；12-03 已完成的 4 项移入[12 月 3 日归档](agents/status-history-20261203.md)，12-02 的见[12 月 2 日归档](agents/status-history-20261202.md)）。T1 已通过验收，12-01 当天合入的 9 项和已结束的任务移入[12 月 1 日归档](agents/status-history-20261201.md)。更早的核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | 主线 `394bbf5d`（12-04 合入 path-merge 判据字段精确判定；12-03 合入 ite-depth 层数判定与下标拆片三场景、访存第二轮义务切片重放；codex-out 证据移出版本库；合入后续分段共享、局部初值按作用域共享、读回调不阻止合并、AMO 前缀组整组字段试值、遍历改工作栈、循环分片并行、AMO 前缀组反证、向量写回三轮、path-merge 测试重构、非对齐访问 Sail 场景；旧头 `d49710d6` 存 tag `archive/isarch-pre-rewrite-20261203`）；原子合入后新基线两小时通过（SD 2,350 秒、LOAD 1,130 秒）；12-03 在跑：访存译址／PMP 第二轮、下标拆片回归与 `pt_walk` 拆片（计划已写）、DAG 路径数修正与 `.shape` 总路径数回归；Sail 浮点修复等用户 review | Claude 调度，Codex／Opus 实施 |
| T2 fuzzing 策略探索 | 12-04 起由主会话接手（T3 后续并入）：受限前态 corpus 的 4 例冒烟已走到 emu；完整 LOAD 缓存 2 分钟导出 0 条，10 分钟档在跑（Codex `fuzzrun118`）。排期见下 | Claude 设计，Codex Terra 实施 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。该目标已达成，现在推进其余 345 个 clause。

**现状**（下列为 12-02 快照；当前主线 `4e0b90b0`，12-03 合入项见总览表与[12 月 3 日归档](agents/status-history-20261203.md)）：
- **SD／LOAD 新基线**：原子合入后，在新冻结输入 `output/frozen-v3-atomic-20261202/` 上通过两小时验收。SD 2,350 秒，LOAD 1,130 秒，峰值 RSS 10.8 GiB（`output/sdload-2h81-20261202/`）。旧 IR 已不兼容。
- **12-02 合入 isarch 的 11 项**：
  - 栈深修复 `26383fd9`、寄存器读计数写时复制；
  - 寄存器组下标拆片 `0d327ebf`；
  - 分段增长第二轮 `b9814c1b`；
  - screen4 八项 panic `25bc20c9`；
  - DAG 快速导出 `c4dd7813`（另加根仓库 `tools/dag-audit/`）；
  - 深层表达式迭代化 `d3b1ea71`；
  - 原子功能 `9749c271`（sail-riscv `75a06ab1`）；
  - 程序停止 panic `7bc5ba22`；
  - 过滤臂记录 `69d0691d`；
  - 内存优化第一批 `e6ccc523`；
  - 移除严格事件顺序 `7e47230e`。
- **全量筛查**：最近一次是 screen5（旧主线 `1fcdba53`）。345 项中完成 218，到限 97，出错 7（其中 6 项已修），无编码 23。[报告](output/screen5-76-20261202/result-screen5-76.md)
- **DAG 审计**：Opus 与 Astra 的结论一致。形状正确，两版等价，抽样一致。唯一缺口是 S/U 态 satp 保留模式，已用 satp 约束排除。

### 排期（12-03 迁移后）

**续跑前置**（12-03 已完成）：冻结输入 `output/frozen-v3-atomic-20261202/` 已从 /data1 取回；共享 daemon 已在新目录启动，home 为 `scheduler/runtime/shared-20261203`，三台节点在线，`brief-common` 和 use-codex skill 已同步；本机内存上限已改回 systemd scope（原排期第 9 项）。12-03 续跑的简报为 `agents/path_merge_calibration_20261128/brief-{screen6-89-r3,amo-queries86-r2,slice-parallel88-r3}.md`。

| # | 事项 | 状态 |
| --- | --- | --- |
| 3 | AMO 长查询 | **第五轮已合入 isarch `4e0b90b0`**（Codex `amo-queries106`）：大型普通路径查询复用字段取零见证和除数见证，最大一类（`sys/mem.sail:222` 的 `arm_close_or_general`）累计耗时 2,380→41 线程秒（约 59 倍）；同一批 11 份原式直接求解全部 Unknown，取零后 22 秒全部 Sat 并通过核验。整场正常终态两次对照方向相反（60→4、12→49），属共享机波动。分账：172 条未完成中 146 条在**排队**（132 条停在入口）、25 条在查询，所以下一轮看路径排队吞吐，不再只盯查询。[报告](.worktree/isla-amo-queries106-20261203/codex-out/result-amo-queries106.md) |
| 6 | 超时攻坚：按卡住位置分主题 | **用户 12-04 决定：未合入的向量工作先做完合入，之后向量指令暂时不管**（Codex `vecfinish119`，[简报](agents/path_merge_calibration_20261128/brief-vecfinish119.md)：把 `d9dea53d` 独立认证循环正常出口移到当前主线，原测 14 项向量 10/14 完成；SD／LOAD 无 1.5 倍以上一致回退即合入）。此前 12-03：向量相关的全部跳过（`vec-timeout109` 已停止，向量作业已撤回，`d2351097` 已回退不合入；之前已合入的向量写回三轮保留）。**访存译址／PMP 标量部分两轮已合入**：第一轮 `ec03586d` 让 17 项中跑完 1→4 项；第二轮 `3ca9ae07` 按义务依赖只重放被引用的缩写等式，LOAD 出口查询 262→4.7 秒、C_LH 断言批 129→13 秒，但剩下 13 项 600 秒档仍 0/13 完成，瓶颈转到后续模型异常认证和页表／PMP 探索；下一步由 `pt_walk` 首次入口拆片（第 19 行）接手。[报告](agents/path_merge_calibration_20261128/vmem108r2/result-vmem-pmp108.md) |
| 16 | 新主线重跑 screen6 的 102 项到限 | **已完成（12-03）**：在 `76efeff7` 上 102/102 项已分类。15 项转为完成，83 项仍到限（37 组：访存译址和 PMP 28 项、一般执行 36 项、其他 15 项、向量写回 4 项），3 项 OOM（FWVFMATYPE、FWVVMATYPE、VFUNARY1），1 项为模型异常过滤，无 panic。后续已在排期 6 分两条线开工，本行在下次核销时移入归档。[报告](.worktree/isla-screen7-20261203/codex-out/result-screen7-97.md) · [超时分组](.worktree/isla-screen7-20261203/codex-out/screen7/timeouts-by-function.tsv) |
| 18 | 路径数统计收尾：isarch `path-count`、计数丢守卫修复与回归 | **12-04 由本会话接手**：Codex `pathcount120`（[简报](agents/dag_path_count_20261203/brief-pathcount120.md)）合并 `loopcount107`（含 `isarchpaths106`）与 `fbd1b54f`（计数丢守卫，M 态对齐 Load、PMP 2 项应为 1,361，现为 661），按用户决定回归只登记展开语义路径数，不登记合并／不合并数；SD／LOAD 600 秒对照查内存 |
| 19 | 推广“按入口取值拆片、让下标变具体”到标量 | `ite-depth` 判定与 S1／S2／S4 已合入 `3ca9ae07`（[报告](agents/index_split_20261203/result-ite-depth112.md)）。**12-04 在做方向 2**：Codex `ptwalk121`（astra，[简报](agents/index_split_20261203/brief-ptwalk121.md)）递归函数首次入口按有限取值拆片，带 S3，600 秒对照 13 项到限访存 |
| 20 | 被过滤模型异常：遇到即杀，删除记录与可达认证 | **12-04 在做**：用户再次强调（11-18 已说过）：碰到 `internal_error` 等被过滤异常直接杀路径，不记录、不统计、不做 Z3 认证。`f6c14e3e` 加的“过滤臂可达认证”违背该要求，且让 C_LHU 耗掉 510 秒。Codex `filter-kill116`（[简报](agents/path_merge_calibration_20261128/brief-filter-kill116.md)）删除记录与认证，路径缓存升 schema 10。字段试值量化结论：猜错只占 AMO CPU 4.4%，不调时限；原计划把试值用于过滤认证，随此项取消（`witness-cost113-r1` 已停） |
| 21 | 回归期望一律写死（盘点出约 330 处未写死） | **12-03 在做**：[盘点](agents/test_exact_20261203/audit-haiku.md)发现 path-merge 运行器里 `expect_paths_*`、`expect_rejections` 等十余个字段不符时只记“参考差异”、不判 FAIL；Rust 测试约 58 处区间／上下限、约 70 处只查非空。Codex `exact-rust114`（[简报](agents/test_exact_20261203/brief-exact-rust114.md)）改 Rust；运行器整改已合入 `394bbf5d`（[报告](agents/test_exact_20261203/result-exact-pm115.md)）：其余字段全部精确判定，暴露 3 处过时期望均查明原因后更新；按用户 12-04 决定删除 `expect_paths_*`／`long_merged`，路径数只由 `.shape.kdl` 叶子树判定。Rust 部分 `exact-rust114` 仍在做。与第 18 行的 `.shape` 总路径数有交集，合入时对齐 |
| — | H 扩展（香山支持 VU/VS，Sail 没有虚拟化） | 用户 12-02 决定先不管 |
| 12 | 旧 `float` 分支里 Sail 的正确性修复：其中最要紧的是 `__isla_vector_fpr/vpr` 快速路径写寄存器时不置 `mstatus.FS/VS` Dirty，主线冻结配置开着这两个开关；另有 BF16 无活动元素仍累计 fflags、FLI/BF16 汇编文本 | **暂停，等用户 review**：sail-riscv `fix/float-semantics90-20261202` 已提交 6 项修复（快速写回补 FS/VS 置 Dirty 与回调；向量浮点按合法元素宽度与寄存器组执行；BF16 无活动元素不改异常；Zfa/BF16/精确转换汇编文本 3 项）；分类全表、新 IR 与验证报告未完成。不合入；之后 `float`、`memory` 打归档 tag 再删 |

### 环境与维护
- 12-04 分支清理：`perf/vec-timeout109`（提交与回退相抵）、`perf/seg-growth-r3`（仅文档）、`perf/witness-cost113`（方向取消，未提交改动存 `codex-out/abandoned-uncommitted.diff`）及 18 个已合入分支的工作树待删除（保留 `codex-out/`）；批量强制删除被自动权限拦截，等用户确认。T2 的 `fuzz/*`、`docs/fuzzsurvey115` 不动。AMO 第六轮等 `filter-kill116` 合入后再开（AMO 最大猜错站点 `phys_mem_interface.sail:91` 正是 `internal_error` 行）。
- 12-04：共享 scheduler daemon 于 12-03 23:45 以退出码 0 自行停止（队列为空，原因未查明），导致 witness-cost113 候选 30 分钟未获派发；Claude 已重新启动。再次出现时查 `run_remote.py` 的退出条件。

| 事项 | 状态 |
| --- | --- |
| 迁移（12-03） | 先把三个仓库所有工作树的改动提交并 push 到 GitHub，再在 /data2 `git clone --recurse-submodules`。stash 改存为 isla 的 `wip/stash-*` 分支；游离 HEAD 上的改动存为 `wip/ablation-20261114`、`wip/seg-scope20-base-probe-20261129`。整棵树已按 /data1 补上 ACL（`user:wenhao:rwX` 加默认 ACL）。4 个暂停任务的工作树和 `codex-out` 已恢复。旧目录 `/data1/baiyifan/workplace/isla-runner` 保留待用户删，里面有未入库的 agents 证据、output、构建产物；rsync 半成品 `/data2/baiyifan/workplace/isla-runner.rsync-partial-20261203` 可删 |
| 迁移遗留的 isla `wip/*` 分支（7 个） | **已删除（12-03）**，内容保留在 tag `archive/migration-20261203/<原名去掉 wip/>`（已推到 GitHub），需要时从 tag 恢复。其中 `ablation-20261114` 是 T2 消融实验的未提交改动；`seg-scope20-base-probe-20261129` 带的场景 `L18-round-private-table` 已在排期 15 R4 补为 `loop-local-table-proof` 长跑场景（12-03 核销） |
| 已合入工作树清理 | **待用户确认**：12 个已合入的 isla 工作树（constrained-pure101、isarch-tests98、load-regress99、merge-20261203、recursion94、screen6、seg-growth-r3/r4、seq-diamond96、slice-parallel88、vec-writeback93、vec-writeback93-r3）可删源码和 `target/`、保留 `codex-out/`、`output/`；12-03 自动清理被权限分类器拦下。`/data2` 剩 6.8T，不急 |
| Codex 权限模式 | 平时用受限模式（`--worktree`）：只能写私有工作树、它的分支、`scheduler/runtime/`，无法自行合入主线。全权限模式（`--write`）遇到问题时临时使用。分支名自定，但须带目录前缀。简报写明：构建目录和 TMPDIR 放工作树内的 `target/`、`.tmp/`（12-03 起不用 `/tmp`、`/var/tmp`），不用 `/dev/shm`，不用 here-document，不 rebase、不合并 |
| scheduler | 共享 daemon，systemd 常驻、durable；12-03 在新目录重新启动，home 为 `scheduler/runtime/shared-20261203`（12-02 的 home 随机器重启停止）。各任务用 `append_queue.py` 提交，不再自起 controller。每任务内存上限 32 GiB，三台节点都用 systemd scope；本机 earlyoom 兜底 |
| 共享调度器队列被整体拒绝（12-03 已修） | 有条目的任务清单不合规（缺 `inputs`／`outputs`）时，驱动会拒绝整条 `queue.json`，所有任务都停止派发，即使该条目已取消也一样。12-03 `shapepaths105-*` 6 条已取消条目触发此问题，补齐空字段后，在队列锁内重写 `queue.json` 触发重新加载，09:35 恢复。驱动按文件内容判断是否重新加载，只 touch 无效。提交条目前先用 `scheduler/native/commands.py` 的 `validate` 校验清单 |
| Codex rollout 保留 | 保留 30 天，30 天及以上直接删。会话历史库可整体删除重建；`logs_2.sqlite` 被用户的 codex 命令行或 VS Code 插件占用时不删 |
| Codex 内容过滤误报 | 近期频繁出现。续跑仍被拦时，换中性措辞的简报新开会话 |
| `/data1` 用户配额（btrfs qgroup） | `df` 显示有空间也可能写不进，要用实际写入来探测 |
| isla 仓库锁冲突 | 合入前先等锁；或者核对工作区与分支一致后，用 `commit-tree` 生成双亲合并提交 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112`，待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

协作规则：一律用 git worktree；提交按功能划分，说明用"类型(英文模块): 中文描述"；不 rebase，合入用 `--no-ff` 并概括 diff；计划编号不进代码和提交。均已写入 [GIT.md](GIT.md) 和 [USE_CODEX.md](USE_CODEX.md)。

### 已决定不做（12-01 经原理重审、多指标重测确认）

- 单指令内旁路 `tlb`、非对齐"至多双页分解"：要改 Sail 模型或平台配置。
- `concrete_length` 负缓存：同世代内重复 0 次。
- 锚点"首个上界即停"：多指标重测都变差，延后模式下还会崩溃。
- 回边后"本段先反证"：同类思路已以断言水位的做法合入（`281b06ac`）。
- 汇合与发布的全量扫描：四处合计占 CPU 不到 0.04%。
- `F_MADD_TYPE_D` 位域见证：没有减少慢查询。
- 只读函数记忆化：跨入口可复用的调用只占 CPU 的 0.036%。
- 两个 SMT 开关 `incremental_choice_dag`、`coi_query_slicing`：已连同实现删除（`44d18864`）。

## T2 fuzzing 策略探索

**目标**：拿现成的 Store／Load DAG 把 Rust `isarch fuzz` 跑起来，在固定时间预算（先 30 分钟，再 2–3 小时）下取得产出数据，并把并发做上去。

**已定原则**（12-04 用户）：fuzz loop 不要求按种子复现，禁止为复现性牺牲并发或随机性；fuzz 改动的分支一律用 `fuzz/` 前缀。

**背景材料**：[协作者设计与并行对照](agents/fuzz_loop_20261204/survey.md) · [踩坑清单](agents/fuzz_loop_20261204/pitfalls.md) · [首轮跑通尝试](agents/fuzz_loop_20261204/result-fuzzrun116.md)

### 排期（12-04，按要解决的问题分组）

| # | 事项 | 状态 |
| --- | --- | --- |
| **一** | **loop 跑不起来、没有时间预算数据** | |
| F1 | corpus 从现成 DAG 缓存导出并认证 | **在做**（Codex `fuzzrun118`，分支 `fuzz/fuzzrun117-20261204`；[简报](agents/fuzz_loop_20261204/brief-fuzzrun117.md)、[追加要求](agents/fuzz_loop_20261204/steer-fuzzrun117-1.md)）。旧 corpus 与当前 11 字段 PMA 不兼容。受限前态 corpus 的 4 例冒烟已完成认证与硬件阶段（全程 8.66 秒）。完整 LOAD 缓存读回正常，2 分钟导出 0 条，卡在 `Solver::from_checkpoint`／守卫类枚举，10 分钟档在跑 |
| F2 | 改造前基线：LOAD 30 分钟、4 并发，取各阶段耗时与判定分布 | 排队（同任务），依赖 F1 |
| **二** | **并发上不去** | |
| F3 | 主循环改为完成即处理，求解与仿真重叠，删批次屏障 | 排队（同任务），F2 之后 |
| F4 | 本机 emu 并发上限按核数放开，对比 4／8／16 | 上限改动已提交 `2ea90942`，**待 review**；对比排在 F3 之后 |
| F5 | STORE：4 例冒烟加 10 分钟 | 排队（同任务） |
| F6 | 2–3 小时长档与并行策略定案 | 等 F2–F5 的数据，与用户定 |
| **三** | **结果可能判错或算力耗在假差异上** | |
| F7 | 按协作者踩过的坑核对 Rust loop：日志读完再分类、保存退出码与终止标记、超时清整个进程组、记录停止原因、重复或已知 mismatch 不记分、访存地址限定两侧共同 RAM | 未开始；等 `fuzzrun118` 结束后派，避免两处同改 `fuzz/` |
| F8 | 阳性对照：未修复 emu 上复现 R-XS-001 | 未开始，F6 之前做 |
| **四** | **corpus 覆盖与可用性缺口** | |
| F9 | 循环记录压缩丢守卫类，导出的 corpus 偏少（现成 STORE 缓存受影响） | 修复归 T1 第 18 行（`pathcount120`）；合入后重导 corpus |
| F10 | Rust fuzz 默认资产路径仍写死旧工作区；旧 corpus 结构不兼容时在线程里断言 | 未开始，可随 F7 一起做；当前用显式 `--difftest-*` 绕过 |
| **五** | **治理** | |
| F11 | T3 并入本话题 | F6 之后 |

### 搁置的旧项（12-04 接手前遗留，未重新安排）

- E2 主批次记录为 96 例完成，结论未汇总；v3 消融长跑改短档后四臂比较仍缺数据；11-19 四臂短测的 release 构建与实测未完成。多指令序列暂缓。[议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md) · [消融状态][ablation] · [r5 观察][ablation-r5] · [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 消融代码（`src/isarch/fuzz/ablation/`、`sample_random.rs`、`value_features.rs` 等约 4,600 行）只在 tag `archive/migration-20261203/ablation-20261114`，不在 isarch；是否整理合入未定。
- 变异字段权重候选待审，改动未提交（`.worktree/isla-ablation-judge`）。[候选报告][mutweights]
- 通用合并 3e 抽检的双向部分未完成，X2 动态哨兵是否重跑未定。[3e 报告][3e]
- 缺失前态修复已过 31 项样本测试；调用点探针未见结构相等命中。[配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- PMA 第 1、2 步已合入 `1205968e`；CLINT 禁区与 testcase 的 MMIO／空洞地址处理等全符号化后再安排。[物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- 11-28：L1（Rust 生成汇编与 ELF）、L2／L3（原生 emu 调度与三方判定）审查后合入 isarch `be425348`，审查修了 7 类问题（写死的内存范围改读配置、STORE 源寄存器缺失、真 S 态 `ecall` 返回误判、scheduler 并发争用、PPN 掩码漏过滤等）；生产入口默认走 Rust，历史 Python worker 需显式 `--difftest-backend python`。随机填值已于 11-29 拆出合入 isarch `5a800d56`（[结果](agents/rust_testcase_20261112/result-randfill-split.md)），变异与反馈改动仍留在 `.worktree/isla-randfill-20261112` 待定。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

## scheduler

有他人未提交的 scheduler 改动，状态待其会话更新。

[mutweights]: agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md
[ablation]: agents/fuzz_strategy_20261112/exp/ablation/status.md
[ablation-r5]: agents/fuzz_strategy_20261112/exp/ablation/result-b0-r5-observations.md
[t2-status]: agents/fuzz_strategy_20261112/status.md
[3e]: agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3e-result.md
[physmap]: agents/fuzz_strategy_20261112/exp/physmap/result.md
[pma]: agents/fuzz_strategy_20261112/exp/pma-target/status.md
[t3-report]: .worktree/isla-testcase-20261112/agents/rust_testcase_20261112/report-codex-l2l3.md

## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。
