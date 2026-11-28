# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-28（T1 核销：见证池、S2、Force、H5／E5、符号位宽切片已合入；新增循环能力定义与回归；列出等用户决定的三项）。历次核销见[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | LOAD、STORE 均未生成完整 DAG；根因定为分段循环的合并方式（控制变量被合并、合并条件随段累积），正在定义循环能力并补回归，之后实现修复 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值在独立工作树 `isla-randfill-20261112`，混有变异改动，未合 | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**S1＋合并条件选边已合入 isarch `381ea4c4`（11-28；`@135` 误拒归零、C15 转 PASS，矩阵其余格不变）；出口义务依赖锥切片已合入 isarch `6926a0e0`（SD (2,4) 重放 119.6→5.9 秒、约 20 倍；(4,2) 562 条义务重放 4.7 秒，写根 656 秒首次交付；[结果](agents/path_merge_calibration_20261128/result-obligation-replay.md)）；配置单份定义（方案 4.2）已合入（TOML／运行时选项／isarch CLI 由同一份声明生成；盘点的 26 个字段都有测试依赖非缺省值，全部保留，[结果](agents/path_merge_calibration_20261128/result-config-single-def.md)）。** **LOAD、STORE 均未生成完整 DAG（主线 `isarch@e80727c4`，2026-11-27 两场 2 小时）。** 两场都跑满 7200 秒、退出 124，无 panic、栈溢出或逐路径超时丢弃，到限后 14 秒内发布 partial 缓存，读回 `dto_equal=true`。完成性与合入前的主线 `f0d13cf2` 完全相同：

| 项 | 成功根 | 已认证正常终态 | 没走完的部分 | 卡在哪 |
| --- | ---: | ---: | --- | --- |
| LOAD | 33 | 6 | 3 个长根（task 274、275、278）在途 | `vmem_read_addr@149` 读根末段，`concrete_length → proven_symbolic_i128_in_scope` 每次入口内部的有限域投影 |
| STORE | 141 | 23 | 6 条 `ProgramStop` 路径（task 273×3、274×2、275×1） | 13 个写根在 `vmem_write_addr@135` 以 `StateEffect` 被拒（入口 @106 ×10、@218 ×3），退回逐路径推演后到限未完 |

PM（让写根不再被拒）在 2 小时里把 `StateEffect` 拒绝打到 0，但 3 个写根在 `clint_store` 里耗到约 7000 秒仍未完成，已定不合入：准入只是表层，写根内部的代价才是 STORE 的瓶颈。 [LOAD 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md) · [STORE 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md) · [PM 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-2h-1126.md) · [旧正文归档](agents/status-history-20261128.md)

Carbon 的 CR、CF 两份报告（11-25）已用掉的部分：P1 → OV／OV2 已合入；CF 第一、二层 → FR 已合入；P3 → FM 实测只命中 14 次，不合入；UW 已合入。剩下 P2（只读函数参数化摘要）、P4（继续守卫下推剪死分支）、P5（依赖锥切片的有限域重写）、P6（实参常量特化区域准入），分别并入下面第 1、2 项作候选方向。 [CR](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-repeat-rounds-1.md) · [CF](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-first-read-simplify-1.md)

### 进行中（2 项）

| 项目 | 负责 | 分支或工作树 | 依赖与验收 |
| --- | --- | --- | --- |
| **循环能力**：定义与回归已交付（[结果](agents/path_merge_calibration_20261128/result-loop-capability.md)，R1–R15、L1–L14；L 组 168 格 100 PASS、64 XFAIL、4 FAIL）。XFAIL 缺口：R3／R11／R13／R14 入口轮数仍是合并值、回边走符号分支（L2、L4、L5、L10、L12、L13），R6／R7 已定选择残留与后轮守卫增长（L6、L7：四轮 1→14→29→48 节点）。FAIL：L14 有限递归长跑配置信号 11 崩溃。现两项并行：sol 把回归并到 isarch 最新、复测 L 组、修 L14 崩溃（任务 `loop-tests-integrate`）；Astra 出“区域内按控制量拆片、汇合点再合并”的实现方案；集成任务两次被内容过滤误拦（读到调试器输出），已定位触发选项为 `defer_exit_check`，现以 terra 续做（任务 `loop-tests-integrate4`）（任务 `loop-split-design`，只读，2 小时上限） | Codex sol high／astra high | `.worktree/isla-loop-capability-20261128` | [集成简报](agents/path_merge_calibration_20261128/brief-loop-tests-integrate.md) · [设计简报](agents/path_merge_calibration_20261128/brief-loop-split-design-astra.md)；方案已交（[方案](agents/path_merge_calibration_20261128/plan-loop-split-astra.md)）：在调用传参前、函数内循环入口、计数重定义后首次使用处按控制量有限值拆片，复用 `separate_nested_fragments` 等现有拆片与汇合；R6 根因定位到首段成功侧的继续帧没换成实际写版本（与后续汇合无关），R7 需守卫公因子。已并行派 sol 两路实现：入口拆片（任务 `loop-split-impl`，`.worktree/isla-loop-split-20261128`，已交付：L2、L4、L5、L10、L12、L13 的 48 格 XFAIL→PASS，原有 1,056 格一致；真实 SD 写根段数站点 `@49` 报“有限域未认证”（符号 469），没拆开、退回原执行；现派 `loop-split-domain` 定位并修定域，[结果](agents/path_merge_calibration_20261128/result-loop-split-impl.md)）、选边收回＋守卫公因子（任务 `merge-select-impl`，已交付：R6 达标，SD (4,2) 第二段首读改用首段实际写版本，全矩阵 1,224 格与基点一致；R7 未达标，L7 守卫仍 1→13→27→45，SD 第二段写侧 PMP 28.7 秒为首段 3.9 倍；分支 `perf/merge-select-20261128` 含 L 测试提交，等 L14 修好后一起合入 isarch，[结果](agents/path_merge_calibration_20261128/result-merge-select-impl.md)） |
| **并行余项（11-28 派出，均从 isarch `be425348` 建分支，合入时 Claude 解冲突）**：I8 延迟发布（`calib-i8`）；B15 透明异常转发＋S3 多正宽回到共同后续（`calib-b15-s3`）；跨种类事件顺序场景＋3.3 四处全量扫描计数（`calib-order-scan`，只测不改）；release 才失败的诊断测试与隔离失败测试（`release-diag-test`）；随机填值从 `isla-randfill-20261112` 拆出移植（`randfill-split`，[简报](agents/rust_testcase_20261112/brief-randfill-split.md)） | Codex sol high | `.worktree/isla-calib-*-20261128` 等 | 简报均在 `agents/path_merge_calibration_20261128/brief-*.md`；工作树盘点见 [清单](agents/worktree-inventory-20261128.md)（A 组 27 个只含生成物，`/data1` 余 306 G，暂不清） |
| **11-29 磁盘故障提示（用户）**：本机 public-Super-Server 约 11-28 23:00–11-29 01:00 磁盘写阻塞，该时段本机进程的性能数据不准。该时段的性能测量（定域 SD、3.3 扫描计数、选边 SD）均在 `public-4090server` 上跑；本机只跑了正确性矩阵与库测试。若后续结论依赖该时段本机计时，需重测 | Claude | — | — |
| T2 对接：整场限时已合入，长测会留 partial 缓存；T2 读回 LOAD 缓存需同次构建的 `isarch`、`rv64d.ir`、原样 `scenario-B-retry.toml` | 用户与 T2 直接沟通 | — | T2 不向主 agent 汇报。 |

### 已决定不做

- **单指令内旁路 `tlb`、非对齐访存“至多双页分解”等改 Sail 模型或平台配置的方案：不做。** 理由：`tlb` 是模型的职责，Isla 不应揽走；改 Sail-RISC-V 要保证建模语义与原来一致；这类专用改写会降低 Isla 的通用性。
- **PM 合并完备化：不合入（2026-11-26）。** 依据：2 小时里 3 个写根仍卡 `clint_store`、完成性没有提升，峰值 RSS 21→31 GiB。（原记录还写了“成功根 81→32”，该数量不是判据，已删；按“能合并就合并”待循环能力修好后复核此决定。）
- **`concrete_length` 负缓存：不做（2026-11-27）。** 同世代重复 0 次。
- **锚点“首个上界即停” v2+v3：不合入（2026-11-28，用户定“无代价才启用”）。** Astra 评审：实现正确，未见误删或误收值；但有代价——认证失败时白做（普通模式最多每候选一次 Z3，延后模式 LOAD 600 秒 36 次尝试 35 次未命中），值域变精确会改变下游拆分顺序与义务登记。[评审](agents/path_merge_calibration_20261128/result-anchor-review-astra.md)；分支 `perf/anchor-first-bound-20261128` 留档。
- **逐点优化表达式化简：不再作为主线（2026-11-28）。** 消掉全部重复化简最多快 1.26 倍；用户要求从宏观结构入手。

### 待办（按顺序）

| 顺序 | 内容 | 负责 | 依赖与验收 |
| --- | --- | --- | --- |
| 1 | **实现循环能力（修“汇合时一视同仁”）**：入口按循环控制变量拆分、出口再合并；已定合并条件收回且不在后续汇合被合回；成功／失败分歧不污染后续轮。同时适用 STORE `vmem_write_addr` 与 LOAD `vmem_read_addr` | Claude 定方案，Codex sol high 实施 | 依赖上面的能力回归；验收 L 组场景转 PASS、全矩阵不退，SD (4,2)／(8,1) 各段写侧 PMP ≤ 首段 × 1.5 |
| 2 | **STORE／LOAD 2 小时长跑复验**：第 1 项与出口义务重放后各跑一场 7200 秒，看完成 DAG、无未完成路径。LOAD 3 个长根（task 274／275／278）与 STORE 写根都在分段循环上，预期随第 1 项解决 | Claude 调度 | 估算：修复后各约 10–20 分钟（[分析](agents/path_merge_calibration_20261128/analysis-macro-feasibility.md) 第 6 节） |
| 3 | 校准方案余项：2.1（I8 延迟发布，期望 2 叶实得 4 叶）、B15（透明异常包装转发）、S3（多正宽回到共同后续）、3.3（汇合与发布全量扫描，先计数）、4.3–4.4（具体化交付共用、`try_region` 拆分；4.2 已在进行中）；评审新增的测试：部分提交恢复已有 I5 覆盖，**跨种类事件顺序（RAM 访问前后的寄存器读）没有场景，待补** | Claude 排期 | [方案](agents/path_merge_calibration_20261128/plan.md)；第 1 项之后，避免同改 `region_merge.rs` |
| 4 | 清理已合入的工作树：只删 `target` 与源码，保留 `artifacts`；11-28 已删 `isla-h5-e5-ac`、`isla-h5-e5-diag` 的 `target`（5.7 GB）；另有 15 个已合入且干净的工作树无 `target`、97 个已合入但有未提交改动（多为生成文件）待逐个确认；不删 scheduler 队列引用的文件；**`/data1` 可用低于 200 GB 即清理**（11-28 用户定，原为 10 GB；11-28 盘点时余 306 GB，[清单](agents/worktree-inventory-20261128.md)），`300G.file` 仍不动、低于 10 GB 再说。11-25 的旧 `/tmp` 目录待用户答复是否删 | Claude | 周期性 |
| 5 | 探针升至 3600 秒、推进其余 345 个 clause | Claude 排期 | LOAD、STORE 均出完整 DAG 后 |

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失前态修复的 31 项样本相关测试和 release 构建通过。long11 配对回放已验证省略 `mip` 可被接纳，期望后态的 `mip` 仍需由其余输入与路径约束确定。v2 调用点探针的 `other` 占互斥时间 99.8445%，缺少结构相等命中证据。 [配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- 11-28：L1（Rust 生成汇编与 ELF）、L2／L3（原生 emu 调度与三方判定）审查后合入 isarch `be425348`，审查修了 7 类问题（写死的内存范围改读配置、STORE 源寄存器缺失、真 S 态 `ecall` 返回误判、scheduler 并发争用、PPN 掩码漏过滤等）；生产入口默认走 Rust，历史 Python worker 需显式 `--difftest-backend python`。随机填值在独立工作树 `.worktree/isla-randfill-20261112`，混有变异与反馈改动，待单独拆分。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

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
