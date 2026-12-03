# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。这一条已于 12-01 通过：SD 用 3,628 秒，LOAD 用 1,967 秒。现在推进其余 clause，同时提升 path merge 能力。

最后更新为 2026-12-03（续跑前置已完成，排期 3、5、11 已续跑；项目迁到 /data2/baiyifan/workplace/isla-runner；12-03 已完成的 4 项移入[12 月 3 日归档](agents/status-history-20261203.md)，12-02 的见[12 月 2 日归档](agents/status-history-20261202.md)）。T1 已通过验收，12-01 当天合入的 9 项和已结束的任务移入[12 月 1 日归档](agents/status-history-20261201.md)。更早的核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | 主线 `6788d433`（12-03 合入后续分段共享、遍历改工作栈、循环分片并行、AMO 前缀组反证、向量写回两轮；旧头 `d49710d6` 存 tag `archive/isarch-pre-rewrite-20261203`）；原子合入后新基线两小时通过（SD 2,350 秒、LOAD 1,130 秒）；12-03 在跑：screen6 全量重筛、AMO 长查询、片间并行、向量写回超时、R10 第三轮、剩余递归；Sail 浮点修复等用户 review | Claude 调度，Codex／Opus 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。该目标已达成，现在推进其余 345 个 clause。

**现状**（isla 主线 `7e47230e`，12-02）：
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
| 3 | AMO 长查询 | **R3 已合入 isarch `d49710d6`**（到 `75be0144`：范围反证和共同低位整除反证，第 224、95 行慢 Unsat 组 4,098→4.69 线程秒；AMO 1,800 秒正常终态 0→51，仍未完成，RSS 峰值 31.6 GiB 贴近上限）。**R4 在跑**（Codex `amo-queries86-r4`，[简报](agents/path_merge_calibration_20261128/brief-amo-queries86-r4.md)）：第 222 行和物理访问第 91 行的 Sat 组检查（64 次、8,397 线程秒）与 RSS 分账。[报告](.worktree/isla-amo-queries86-20261202/codex-out/result-amo-queries86.md) |
| 6 | 超时攻坚：按卡住位置分主题 | **向量写回已合入 isarch `6788d433`**（14 项向量 120 秒档完整跑完 1→8 项）。**R3 在跑**（Codex `vec-writeback93-r3`，[简报](agents/path_merge_calibration_20261128/brief-vec-writeback93-r3.md)）攻仍到限的：VAESDM、VAESDF、VAESEM、VGHSH_VV、MASKTYPEX、ZVKSHA2TYPE 及 `write_vreg_extra` 组。screen6 的 102 项到限等排期 16 在新主线重跑后再按问题分主题开任务 |
| 13 | 合入后主线复测与 LOAD 变慢定位 | **复测完成，发现疑似回退，定位在跑**（Codex `load-regress99`，[简报](agents/path_merge_calibration_20261128/brief-load-regress99.md)）。`d49710d6` 两小时正式运行：SD 2,350→1,562 秒（-33.5%，4090），LOAD 1,130→2,027 秒（+79%，本机，多出约 900 秒在访存出口整组交付前），两项 0 错误 0 未完成，峰值 RSS 10.8→8.9 GiB；AMO 1,800 秒正常终态 5（R3 候选 51，节点不同），RSS 25.3 GiB 无 OOM。各项合入前只做过 600 秒窗口对照，没覆盖出口段；按第一父链逐项二分。[复测报告](.worktree/isla-merge-20261203/codex-out/result-recheck-merge95.md) |
| 14 | 内存读回调不合流的限制 | **在跑**（Codex `constrained-pure101`，[简报](agents/path_merge_calibration_20261128/brief-constrained-pure101.md)）。集成测试已在 `6788d433` 改为现行为，但调查发现 `52ab6383` 把 `Region::Constrained` 一律判为非纯读取是虚空防守：isarch 与 property 都不建 Constrained 区域，生成器是不可变闭包，只上游 litmus 与测试使用。改为按纯读取参与合并，带副作用的设备读仍由 `Region::Custom` 的 `is_pure_reader` 契约管 |
| 15 | 后续分段增长下一轮，顺带补回归场景 `L18-round-private-table` | **在跑**（Codex `seg-growth-r4`，astra high，[简报](agents/path_merge_calibration_20261128/brief-seg-growth-r4.md)）：上一轮已合入（完整 SD −12.7%），但 SD 最慢窗仍为首段 2.21 倍，超额在状态汇合、写时复制、解释执行。场景取自 tag `archive/migration-20261203/seg-scope20-base-probe-20261129` 的 `test/path-merge/scenarios/L18-round-private-table.{sail,off.shape}` 与 `run_scenarios.py` 配套改动，补齐 on/long 期望后合入；同 tag 的计时探针不带 |
| 16 | 新主线重跑 screen6 的 102 项到限 | **在跑**（Codex `screen7-97`，[简报](agents/path_merge_calibration_20261128/brief-screen7-97.md)）：screen6（旧主线 `bfc19ed1`）345 项结论为完成 220、到限 102、无编码 23、出错 0；6 项由完成退成到限（4 项定位到循环入口拆片）。在 isarch `6788d433` 上用同一模板与 120 秒档重跑 102 项，再按卡住的函数分主题：向量写回、访存地址翻译／PMP（多为压缩访存，完整 LOAD 本身要约 1,100 秒，需长档验证）、一般执行（`execute` 37 项、`csr_name_map_backwards` 10 项）。[screen6 报告](.worktree/isla-screen6-20261202/codex-out/result-screen6-89.md) |
| 17 | 测试重构：重点是 `test/path-merge/`（按能力重新分类；`.shape` 判定方式重新设计），非对齐访问改写成 Sail 场景，删除失效的 `test/isarch/cli/` bash 脚本；Rust 单测不动 | **方案修改中**：[plan](agents/isarch_tests_refactor_20261203/plan.md)；Astra 已审完[重映射表 v1](agents/isarch_tests_refactor_20261203/review-remap-v1.md)，[修改版 v2](agents/isarch_tests_refactor_20261203/remap-v2.md)（9 组、206 场景）待用户确认；实施前先把运行器按目录名判定的能力改成显式字段 |
| — | H 扩展（香山支持 VU/VS，Sail 没有虚拟化） | 用户 12-02 决定先不管 |
| 12 | 旧 `float` 分支里 Sail 的正确性修复：其中最要紧的是 `__isla_vector_fpr/vpr` 快速路径写寄存器时不置 `mstatus.FS/VS` Dirty，主线冻结配置开着这两个开关；另有 BF16 无活动元素仍累计 fflags、FLI/BF16 汇编文本 | **暂停，等用户 review**：sail-riscv `fix/float-semantics90-20261202` 已提交 6 项修复（快速写回补 FS/VS 置 Dirty 与回调；向量浮点按合法元素宽度与寄存器组执行；BF16 无活动元素不改异常；Zfa/BF16/精确转换汇编文本 3 项）；分类全表、新 IR 与验证报告未完成。不合入；之后 `float`、`memory` 打归档 tag 再删 |

### 环境与维护

| 事项 | 状态 |
| --- | --- |
| 迁移（12-03） | 先把三个仓库所有工作树的改动提交并 push 到 GitHub，再在 /data2 `git clone --recurse-submodules`。stash 改存为 isla 的 `wip/stash-*` 分支；游离 HEAD 上的改动存为 `wip/ablation-20261114`、`wip/seg-scope20-base-probe-20261129`。整棵树已按 /data1 补上 ACL（`user:wenhao:rwX` 加默认 ACL）。4 个暂停任务的工作树和 `codex-out` 已恢复。旧目录 `/data1/baiyifan/workplace/isla-runner` 保留待用户删，里面有未入库的 agents 证据、output、构建产物；rsync 半成品 `/data2/baiyifan/workplace/isla-runner.rsync-partial-20261203` 可删 |
| 迁移遗留的 isla `wip/*` 分支（7 个） | **已删除（12-03）**，内容保留在 tag `archive/migration-20261203/<原名去掉 wip/>`（已推到 GitHub），需要时从 tag 恢复。其中 `ablation-20261114` 是 T2 消融实验的未提交改动；`seg-scope20-base-probe-20261129` 带主线没有的场景 `L18-round-private-table`，R10 收尾时决定要不要补进回归 |
| Codex 权限模式 | 平时用受限模式（`--worktree`）：只能写私有工作树、它的分支、`scheduler/runtime/`，无法自行合入主线。全权限模式（`--write`）遇到问题时临时使用。分支名自定，但须带目录前缀。简报写明：构建目录和 TMPDIR 放工作树内的 `target/`、`.tmp/`（12-03 起不用 `/tmp`、`/var/tmp`），不用 `/dev/shm`，不用 here-document，不 rebase、不合并 |
| scheduler | 共享 daemon，systemd 常驻、durable；12-03 在新目录重新启动，home 为 `scheduler/runtime/shared-20261203`（12-02 的 home 随机器重启停止）。各任务用 `append_queue.py` 提交，不再自起 controller。每任务内存上限 32 GiB，三台节点都用 systemd scope；本机 earlyoom 兜底 |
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

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- **迁移遗留的消融代码待落地**：tag `archive/migration-20261203/ablation-20261114`（原 `.worktree` 消融工作区未提交改动，42 个文件、约 4,600 行）里的 `src/isarch/fuzz/ablation/` 整个模块（含 NEMU 观察器、输入域、可复现性）、`isla-lib/src/executor/sample_random.rs` 随机取样、`src/isarch/fuzz/value_features.rs` 等**不在 isarch**。需要：基于当前 isarch 重新整理成正式提交，补测试，与四臂消融实验一起验收后合入；是否保留由 T2 决定。
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失前态修复的 31 项样本相关测试和 release 构建通过。long11 配对回放已验证省略 `mip` 可被接纳，期望后态的 `mip` 仍需由其余输入与路径约束确定。v2 调用点探针的 `other` 占互斥时间 99.8445%，缺少结构相等命中证据。 [配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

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
