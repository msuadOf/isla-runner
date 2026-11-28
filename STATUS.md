# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-28（T1 排期重整：补 STORE 写根线，旧正文归档）。历次核销见[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | LOAD、STORE 均未生成完整 DAG；下一步 LOAD 测长根入口内部投影、STORE 定位写根卡点（可并行） | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | L1／L2／L3 候选已交付，待统一审查 | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**LOAD、STORE 均未生成完整 DAG（主线 `isarch@e80727c4`，2026-11-27 两场 2 小时）。** 两场都跑满 7200 秒、退出 124，无 panic、栈溢出或逐路径超时丢弃，到限后 14 秒内发布 partial 缓存，读回 `dto_equal=true`。完成性与合入前的主线 `f0d13cf2` 完全相同：

| 项 | 成功根 | 已认证正常终态 | 没走完的部分 | 卡在哪 |
| --- | ---: | ---: | --- | --- |
| LOAD | 33 | 6 | 3 个长根（task 274、275、278）在途 | `vmem_read_addr@149` 读根末段，`concrete_length → proven_symbolic_i128_in_scope` 每次入口内部的有限域投影 |
| STORE | 141 | 23 | 6 条 `ProgramStop` 路径（task 273×3、274×2、275×1） | 13 个写根在 `vmem_write_addr@135` 以 `StateEffect` 被拒（入口 @106 ×10、@218 ×3），退回逐路径推演后到限未完 |

PM（让写根不再被拒）在 2 小时里把 `StateEffect` 拒绝打到 0，但 3 个写根在 `clint_store` 里耗到约 7000 秒仍未完成，已定不合入：准入只是表层，写根内部的代价才是 STORE 的瓶颈。 [LOAD 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md) · [STORE 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md) · [PM 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-2h-1126.md) · [旧正文归档](agents/status-history-20261128.md)

Carbon 的 CR、CF 两份报告（11-25）已用掉的部分：P1 → OV／OV2 已合入；CF 第一、二层 → FR 已合入；P3 → FM 实测只命中 14 次，不合入；UW 已合入。剩下 P2（只读函数参数化摘要）、P4（继续守卫下推剪死分支）、P5（依赖锥切片的有限域重写）、P6（实参常量特化区域准入），分别并入下面第 1、2 项作候选方向。 [CR](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-repeat-rounds-1.md) · [CF](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-first-read-simplify-1.md)

### 进行中（4 项）

| 项目 | 负责 | 分支或工作树 | 依赖与验收 |
| --- | --- | --- | --- |
| 第 2 项第二步：区域外普通检查使用 SAT 见证池（诊断 sat／unsat 分布 + 候选），STORE 1200 秒对照 | Codex sol high，job `task-mwz96poz-ujd591`（线程 `01a21e0b-5db4-7181-b8bb-81bc65014917`） | `.worktree/isla-store-witness-20261128`，`perf/store-witness-20261128` | 依据：[我的分析](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/analysis-store-bottleneck-1128.md)（第一步定位已交 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-write-root-locate.md)）；[简报](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-store-witness-depth0.md)。 |
| 第 2 项 S2（方案第 1.1 项）已合入 isarch `9b8131ed`：STORE 1800 秒同窗 SD／SW／SH 的 `checked_mem_write` 区域全部汇合，两个 RAM 写拒绝键各 3→0，SD、SW 叶 5→3，未完成路径 7→3，原生 Z3 秒 −28%，逐叶样本 11/11 接纳且一致（[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-merge-write.md)）。剩余 `vmem_write_addr@106／@218／@291 → @135`（`match_reservation`）的 `StateEffect` 共 11 次，归 S1。1.3 Force 缓存键 + 4.1 拒绝产生点已合入 isarch `61993691`（[结果](agents/path_merge_calibration_20261128/result-force-provenance.md)；STORE 300 秒短测：剩余拒绝全部是 `vmem_write_addr@135` 的 `static_reset` 配置原语 `match_reservation`）。S1 等第 0 阶段合入后派 | Claude | — | 下一步 S1。 |
| path merge 能力校准：第 0 阶段已合入 isarch `a2cecf68`（`make -C isla test-path-merge`；88 场景 × B64／B129 × 缺省／长跑 × off／recursive／flat 共 1,056 格：通过 1,016、XFAIL 24、FAIL 4、TODO 12；[结果](agents/path_merge_calibration_20261128/result-phase0.md)）。XFAIL：C15（S1 目标）、I8（2.1 目标）、B15（透明异常包装转发，新缺口）；FAIL：H5 长跑 recursive／flat 超时（回边问题）；另 E5 长跑被场景改成 `defer_exit_check=false` 才通过，原长跑策略报 `SymbolicAssertion` 交 5 叶，待查。S1 实现完毕未合入（`perf/s1-effect-defer-20261128`，[结果](agents/path_merge_calibration_20261128/result-s1-effect-defer.md)）：`@135` 误拒 11→0、C15 转 PASS、样本复核全一致；但 STORE 1800 秒里 SD／SW／SH 的 `vmem_write_addr@106` 区域放行后臂执行跑不完，成功根 86→32、发布叶 12→1。合入前须向用户汇报；诊断（[报告](agents/path_merge_calibration_20261128/result-s1-diag.md)）：区域内零次 SMT 检查，86% 时间在“求解准备”，其中 `Z3_simplify` 6.1 万次 320 秒，末段卡在 `clint_store@18` 的 `finish_arrivals`；`$27` 冲突是 End 槽删除规则不一致。已派 `$27` 修复与化简热点定位（监督器任务 `s1-next`，[简报](agents/path_merge_calibration_20261128/brief-s1-next.md)）；H5／E5 根因已查清（[诊断](agents/path_merge_calibration_20261128/result-h5-e5-diagnose.md)：有限域布尔判定不进 `Ite`、延后模式回边从不检查、延后时符号断言被当场拒绝），修复：A（`Ite` 遍历）+ C（延后模式符号断言转延后义务）已合入 isarch `df4dcb99`，H5 长跑 4 格转 PASS、E5 去掉 `defer_exit_check=false` 覆盖仍 PASS，全矩阵 1,020 PASS；300 秒短测原生查询两边都少约 100 秒，STORE 成功根 47→35（噪声范围内，待长跑复核）（[结果](agents/path_merge_calibration_20261128/result-h5-e5-fix.md)）。B（回边当场检查）不再需要、不合入；Astra 的收窄版 B（具体计数退出的循环继续延后，[报告](agents/path_merge_calibration_20261128/result-backedge-astra.md)）留作备选，等出现真实失败用例再做 | Codex sol high（线程 `01a21f2e-e44c-7022-a1c6-a6400d0991be`） | `.worktree/isla-s1-effect-defer-20261128` | 交 `result-s1-effect-defer.md`；之后 H5 回边、E5、B15、2.1。 |
| 3.1 LOAD 锚点扫描：测量显示最慢 5 次入口（52–66 秒）都是第 1 个锚点（目标本身）即给出最终值集，其余约 1,265 个锚点全为 Unknown、占 99.9% 时间（[测量](agents/path_merge_calibration_20261128/result-anchor-scan-measure.md)）。Claude 定方案：首个上界即停，第一版被 Codex 以反例否决（越界不可行值会让 `RequireWithin` 整组拒绝），改为首个上界逐值认证可行后返回 Known；v2 正确但慢入口都在延后查询模式未触发，v3 改为延后模式下只用见证池认证：正确但延后模式见证命中 1/36，LOAD 最慢入口仍 67 秒，STORE 零命中；v2+v3（`perf/anchor-first-bound-20261128`）无可测收益，倾向不合入、待用户定。gpt-6.2-astra 分析后（[报告](agents/path_merge_calibration_20261128/result-anchor-algo-astra.md)）Claude 选首选方向：让 `vector_update_subrange` 直接处理符号长度（掩码＋移位），从源头去掉 `vmem_utils.sail:193` 的长度具体化；已派（监督器任务 `sym-update-subrange`，[简报](agents/path_merge_calibration_20261128/brief-symbolic-update-subrange.md)）并做 LOAD 600 秒对照，过了再跑 2 小时（[简报](agents/path_merge_calibration_20261128/brief-anchor-first-bound.md)）。3.2 见证池已合入 isarch `e9cec8de`（1200 秒 STORE 区域外原生检查 −15%、CPU −12%，读回一致） | Codex sol high | `.worktree/isla-anchor-first-bound-20261128` | 交 `result-anchor-first-bound.md`。 |
| T2 对接：整场限时已合入，长测会留 partial 缓存；T2 读回 LOAD 缓存需同次构建的 `isarch`、`rv64d.ir`、原样 `scenario-B-retry.toml`（当前 isarch 能解析第 77 行 `senvcfg = "symbolic"`） | 用户与 T2 直接沟通 | — | T2 不向主 agent 汇报。 |

### 已决定不做

- **单指令内旁路 `tlb`、非对齐访存“至多双页分解”等改 Sail 模型或平台配置的方案：不做。** 理由：`tlb` 是模型的职责，Isla 不应揽走；改 Sail-RISC-V 要保证建模语义与原来一致；这类专用改写会降低 Isla 的通用性。若 Carbon 在 CR 中仍主张旁路 `tlb`，必须在现有代码里给出先例（例如某个 primop、`SeqMemory`），找不到就放弃；真正的问题改用通用机制解决（符号下标向量更新的通用表示、循环轮间相似工作的消解）。
- **PM 合并完备化：不合入（2026-11-26）。** 私有分支 `perf/merge-complete-20261125` 两轮修复后，STORE 1800 秒成功根 81→32、LOAD 两个读根约 11→125 秒；2 小时 STORE 3 个写根仍卡 `clint_store`、峰值 RSS 21→31 GiB。
- **`concrete_length` 负缓存：不做（2026-11-27）。** 1800 秒只有 129 次入口、同世代重复 0 次，省 0%。

### 待办（按顺序；第 1、2 项代码不重叠，可并行）

| 顺序 | 内容 | 负责 | 分支或工作树 | 依赖与验收 |
| --- | --- | --- | --- | --- |
| 1 | **LOAD 长根末段：压每次入口内部的投影工作。** 11-28 进展：依赖锚点切片已合入 isarch `9a5576c9`（展开 −95%，最慢入口 154→133 秒）；下一层是 `compute_finite_domain` 逐个上游锚点扫描（最慢入口 1,267 个锚点），方向见 [分析](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/analysis-load-concrete-length-1128.md)，并入 path merge 能力校准的方案。原计划： 先测量，不动手：从 task 274／275／278 固定根进场（前缀回放或固定根探针，不从整场起跑），1–2 分钟一档，记录每次 `concrete_length` 入口的墙钟分布、所属 sym／site、候选数、展开的定义数和断言投影数，找出占时间大头的少数几次入口。再按数据定方案：`project_finite_values` 里用已有纯 Rust 候选求值与活动守卫先判掉必死候选，或 Carbon P5 的依赖锥切片 | Claude 定方案，Codex（sol high）实施 | `probe/concrete-length-20261127`（`.worktree/isla-load-long-20261126`，观测补丁 `7370912b`，基线 `e80727c4`） | 目标：大头入口的墙钟降到 1/10。验收看三个长根的单根墙钟及能否在 2 小时内完成；展开数只作诊断。 |
| 2 | **STORE 写根（新增）。** 11-28 定位结论：时间几乎全在区域外普通路径的原生 Z3 检查（397 次、41,472 线程秒，单次最长 2,182 秒），而区域外检查从不查 SAT 见证池；第二步已派（见进行中）。原计划： 第一步不花机时：从主线 `f0d13cf2`／`e80727c4` 与 PM `1ffb6e09` 三场 2 小时的现有日志和内存快照，取出 6 条 `ProgramStop` 路径与 PM 3 个写根的最后位置、栈和耗时分布，确认退回逐路径推演后慢在哪、`clint_store` 内部慢在哪。第二步从 task 273 写根固定根进场，1–2 分钟一档采栈。候选方向：Carbon P6（实参常量特化区域准入）消 `StateEffect`，配合写根内部 `clint_store` 的提速；PM 分支 `perf/merge-complete-20261125` 已有让写根通过 @135 准入的实现（拒绝 19→0），可作起点，只取准入部分 | Claude 定方案，Codex（sol high）实施 | 待开（基线 `e80727c4`） | 先交定位报告，再定方案；目标是 6 条路径或写根在 2 小时内走完。 |
| 3 | 11-28 已完成：A 组十项 `partial_commit_*` 与 B 组 `width_closed_continuation` 缺省开，已合入 isarch（`01027dac`、`56e7e796`、`c21020be`，合入后 isla-lib 1,542 项通过）；C 组不开。余项并入 path merge 校准第 0 阶段。原条目：`partial_commit_prefix`、阶段 2（`width_closed_continuation`）、阶段 3（`incremental_choice_dag`、`coi_query_slicing`）；P-G 无净收益，保持关 | Claude 调度 | 随时可做 | 逐项本机 T64／600 秒对照；按完成性与墙钟判断，不能开的写明依据。 |
| 4 | 清理已合入的工作树：只删 `target` 与源码，保留 `artifacts` 证据；不删 scheduler 队列引用的文件；`/data1` 可用约 249 GB，低于 10 GB 才动 `300G.file` | Claude | 周期性 | isla 工作树 145 个；11-28 已删 `isla-ss-gate`、`isla-long2h` 的 `target`，其余大块 `target` 属 PM 分支（STORE 项要参考）。 |
| 5 | 探针升至 3600 秒、推进其余 345 个 clause | Claude 排期 | LOAD、STORE 均出完整 DAG 后 | — |

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失前态修复的 31 项样本相关测试和 release 构建通过。long11 配对回放已验证省略 `mip` 可被接纳，期望后态的 `mip` 仍需由其余输入与路径约束确定。v2 调用点探针的 `other` 占互斥时间 99.8445%，缺少结构相等命中证据。 [配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- L1 已在 Rust 生成汇编和 ELF。L2／L3 候选已实现启动 emu 和三方判定，本机与 4090 各 10 份实机对照通过。`.worktree/isla-testcase-20261112` 中为未提交候选，待与随机填值一起审查。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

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
