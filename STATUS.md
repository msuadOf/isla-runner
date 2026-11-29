# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-29（T1 改按问题分主题 A–D：措施作为各主题下的二级点）。历次核销见[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | LOAD、STORE 均未生成完整 DAG。主题 A（分段访存循环）：拆片、共享首段、同片单次化简已达标，后续段译址墙钟已降到 2.2–2.6 倍，剩余增长在修（`coi-prune11`），段宽特化已合入（`a491b13c`）；主题 B 剩 4.3–4.4 与宽松判据写死（`pin-exact12`）；主题 C：2 小时长跑找到的 `Ok` 分支长查询已修（`811d3cff`，待实测），clause 续筛中 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**S1＋合并条件选边已合入 isarch `381ea4c4`（11-28；`@135` 误拒归零、C15 转 PASS，矩阵其余格不变）；出口义务依赖锥切片已合入 isarch `6926a0e0`（SD (2,4) 重放 119.6→5.9 秒、约 20 倍；(4,2) 562 条义务重放 4.7 秒，写根 656 秒首次交付；[结果](agents/path_merge_calibration_20261128/result-obligation-replay.md)）；配置单份定义（方案 4.2）已合入（TOML／运行时选项／isarch CLI 由同一份声明生成；盘点的 26 个字段都有测试依赖非缺省值，全部保留，[结果](agents/path_merge_calibration_20261128/result-config-single-def.md)）。** **LOAD、STORE 均未生成完整 DAG（主线 `isarch@e80727c4`，2026-11-27 两场 2 小时）。** 两场都跑满 7200 秒、退出 124，无 panic、栈溢出或逐路径超时丢弃，到限后 14 秒内发布 partial 缓存，读回 `dto_equal=true`。完成性与合入前的主线 `f0d13cf2` 完全相同：

| 项 | 成功根 | 已认证正常终态 | 没走完的部分 | 卡在哪 |
| --- | ---: | ---: | --- | --- |
| LOAD | 33 | 6 | 3 个长根（task 274、275、278）在途 | `vmem_read_addr@149` 读根末段，`concrete_length → proven_symbolic_i128_in_scope` 每次入口内部的有限域投影 |
| STORE | 141 | 23 | 6 条 `ProgramStop` 路径（task 273×3、274×2、275×1） | 13 个写根在 `vmem_write_addr@135` 以 `StateEffect` 被拒（入口 @106 ×10、@218 ×3），退回逐路径推演后到限未完 |

PM（让写根不再被拒）在 2 小时里把 `StateEffect` 拒绝打到 0，但 3 个写根在 `clint_store` 里耗到约 7000 秒仍未完成，已定不合入：准入只是表层，写根内部的代价才是 STORE 的瓶颈。 [LOAD 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md) · [STORE 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md) · [PM 2 小时](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-2h-1126.md) · [旧正文归档](agents/status-history-20261128.md)

Carbon 的 CR、CF 两份报告（11-25）已用掉的部分：P1 → OV／OV2 已合入；CF 第一、二层 → FR 已合入；P3 → FM 实测只命中 14 次，不合入；UW 已合入。剩下 P2（只读函数参数化摘要）、P4（继续守卫下推剪死分支）、P5（依赖锥切片的有限域重写）、P6（实参常量特化区域准入），分别并入下面第 1、2 项作候选方向。 [CR](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-repeat-rounds-1.md) · [CF](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-first-read-simplify-1.md)

### 主题 A：分段访存循环让 STORE 写根、LOAD 读根跑不完（T1 的主瓶颈）

- **问题**：`vmem_write_addr`／`vmem_read_addr` 把非对齐访存拆成 n∈{1,2,4,8} 段，用 `repeat` 循环逐段做译址、PMP 和读写。之前段数 n 作为合并值进循环、各段成败条件逐段累积，SD (4,2) 写侧 PMP 4.0→16.6→30.1→45.5 秒；STORE 写根与 LOAD 3 个长根 2 小时跑不完。
- **验收**：真实 SD／LD 拆片后每片后续段写侧 PMP ≤ 首段 × 1.5；后一片首段译址与写侧 PMP ≤ `n=1`／`n=2` 首段 × 1.5；四片在区域出口汇合；最终见主题 C。
- **措施与状态**：

| 措施 | 状态 | 证据 |
| --- | --- | --- |
| 循环能力定义 R1–R15 与 Sail 回归 L1–L17 | 已合入；L 组全 PASS。L7（分段写最小复现）改为逐轮写死精确守卫并已修（isarch `6f3df128`）：原因是顺序 RAM 读回确定值时仍发新符号，下一轮地址带符号使 `check` 展开；现对具体地址交付具体字节，守卫节点 1／13／53／91 → 1／4／7／10，与 `true`／`cfg[0]`／…逐轮等价。**进行中** `pin-exact12`（sol）：把 C17、I1、I2、I5、I6、L6 的宽松判据同样写死 | [L7](agents/path_merge_calibration_20261128/result-l7-exact.md) · [简报](agents/path_merge_calibration_20261128/brief-pin-exact12.md) |
| 出口义务依赖锥切片（重放 119.6→5.9 秒） | 已合入 `6926a0e0` | [结果](agents/path_merge_calibration_20261128/result-obligation-replay.md) |
| 入口按控制量拆片（L2、L4、L5、L10、L12、L13 转 PASS） | 已合入 `5a800d56` | [结果](agents/path_merge_calibration_20261128/result-loop-split-impl.md) |
| 段数经有符号整除的定域（真实 SD 在 `@49` 拆出 n=1/2/4/8） | 已合入 `5a800d56` | [结果](agents/path_merge_calibration_20261128/result-loop-split-domain.md) |
| 选边收回 R6（后续段用首段实际写版本，L6 转 PASS） | 已合入 `5a800d56` | [结果](agents/path_merge_calibration_20261128/result-merge-select-impl.md) |
| L14 延后区域有限递归收敛（原长跑信号 11） | 已合入 `5a800d56` | [结果](agents/path_merge_calibration_20261128/result-loop-tests-integrate.md) |
| 修片在循环内 `@106` 被提前汇合（误删 `$42`、段数合回） | 已合入 isarch `9287f43d`（L15 12 格 PASS） | [修复](agents/path_merge_calibration_20261128/result-loop-split-pending.md) |
| L14 修复让真实译址慢 10 倍以上 | 已合入 isarch `9287f43d`：递归按有限控制值拆片、拆不了才查询；SD 首段前两笔 PTE 约 80／282 → 15.7／22.0 秒，查询 0；SD `n=2` 片已跨回边进入第二段，第二段 PTE 读用首段写后版本 | [结果](agents/path_merge_calibration_20261128/result-l14-query-regression.md) |
| 单片首段 365 秒（旧快版约 77 秒） | 带守卫具体值集合的递归保持合并已合入 isarch `06ca0d47`（全矩阵、库测试通过）：PTE 读 10→5 笔，`n=1` 首段 365→204 秒，LOAD 首段 363→211 秒，L14 仍拆片通过 | [结果](agents/path_merge_calibration_20261128/result-recursion-guarded-keep.md) |
| `pt_walk` 递归返回阶段慢 6 倍以上 | 已合入 isarch `63df97b2`：延后布尔证明里把残余断言合成一份再化简（Z3 共享 PTE／PMP 子图）。SD 首片写侧 PMP 结束 202→79 秒，与旧快版持平；LOAD 首段 211→114 秒；`n=2` 已跨回边完成两段，`n=1`、`n=2` 到达单片 `@298` | [结果](agents/path_merge_calibration_20261128/result-ptwalk-return.md) |
| **后续段、后续片越跑越慢**：后续段每次 Z3 化简的代价约为首段 6 倍（调用次数相同） | ① `2d082383` 活动臂前提化简守卫（第二段 664→558 秒）。② `d995a40c` 互斥片断言在联合投影略过、段边界成功守卫缩写（第二段 585→530 秒）。③ `4fc6865b` **跨片已修**：前片断言曾占 `n=4` 首段化简 83%（义务前缀扫描 111 秒），改为片内前缀与分支投影略过互斥断言，`n=4` 首段译址 234→127 秒；读宽沿缩写取段数前提（LOAD 第二段 29 候选的成因，单测确认）。**同片段间仍约 3 倍**：分账显示几乎全是经定义绑定带进来的“其它”历史定义。④ `734a5699` **单次代价已达标**：“其它”主要是 PMP 匹配／区间比较，经首段写入的 TLB 条目与中断状态带入旧定义；回边缩写历史读条件与已写寄存器值后，SD 后续段单次化简为首段 1.05–1.23 倍、LOAD 0.91–1.04 倍，LOAD 第二段读宽唯一 4 字节。**后续段译址墙钟仍 2.8–8 倍**（SD 34.7→97.8／153／187／277 秒），PMP 之外的增长待定位。⑤ 译址增长已定位：三窗做的事一样（Z3 check 0、化简次数 +2–7%），单次化简涨 2.45／4.07 倍；最大增量是 `pmaCheck@9` 登记出口义务时逐步化简越来越长的前缀（+12.5／+37.7 秒）和 PMP 回边的详细进度诊断全量扫描（+12.5／+26.2 秒）。⑥ `465f3313` 已合入：义务前缀共享未化简合取、进度诊断按事件增量计数；SD 译址 46.8／134.9／204.9 → 37.7／81.4／89.4 秒（后续段 2.16／2.37 倍），LOAD 2.30／2.55 倍，单次化简 1.26–1.34 倍。剩余增长主要在求解准备的表达式遍历（3.9→27.7／28.9 秒）。⑦ 剩余增长已定位：有限域联合投影把前面段的定义与断言也逐个代入（纳入断言 1.6 万→4.8 万条、定义遍历根 400 万→1,169 万），热点 `pt_walk@411` 的 `level > 0`、`level != 0`、`sv_width == 32`。⑧ **进行中** `coi-prune11`（sol）：按当组赋值依赖剪掉无关定义／断言、无替换不重建 [prefix-share8](agents/path_merge_calibration_20261128/result-prefix-share8.md) · [遍历诊断](agents/path_merge_calibration_20261128/result-setup-walk9.md) · [简报](agents/path_merge_calibration_20261128/brief-coi-prune11.md) | [seg-defs5](agents/path_merge_calibration_20261128/result-seg-defs5.md) · [译址分账](agents/path_merge_calibration_20261128/result-translate-growth7.md) · [简报](agents/path_merge_calibration_20261128/brief-prefix-share8.md) |
| **LOAD `n=2` 首段卡在一次原生 SMT 查询**（`checked_mem_read@6` 前缀交付组认证，275 秒以上不返回；`63df97b2` 已存在，非回退） | 已合入 isarch `7cc8ae47`：读宽投影复用组合中已求出的移位值，`n=2` 读宽候选 29→唯一；LOAD `n=2` 首段 347 秒读出 RAM，原生查询 0，SD 无回退。第二段 29 候选的成因（段数前提藏在缩写 `s` 后）已由 `4fc6865b` 修复，真实 LOAD 第二段读宽待 `seg-defs5` 复验实测 | [结果](agents/path_merge_calibration_20261128/result-load-native3.md) |
| 首段公共前缀共享（拆片点推迟到首次依赖段宽处，四片的首段译址只做一次，也绕开后片前缀大的问题；估 615→约 404–447 秒） | **已合入** isarch `f8838649`：SD 在 `@95`、LOAD 在 `@138` 拆片，公共首段译址只做一次（约 46 秒）；本机 SD `n=4` 首段 282 秒写入、前三段完成，第四段 PMP 到限；`n=8`、`@298`、LOAD 长档与 4090 同节点对照待测。[结果](agents/path_merge_calibration_20261128/result-shared-prefix5.md) | [方案](agents/path_merge_calibration_20261128/plan-loop-split-parallel-astra.md) |
| 整组汇合出口复验（SD `@298`、LOAD `@277` 至今未观测） | **进行中** `join-check10`（sol，只读）：`a491b13c` 冻结 SD 1800 秒、LOAD 1200 秒 | [简报](agents/path_merge_calibration_20261128/brief-join-check10.md) |
| 片间并行（四片交给多 worker；估约 2.6 倍） | **暂缓**：现有跨线程接口只能交付单个逻辑臂，需先扩展区域事务的回滚与交付协议（方案已交）。待后续段／后续片增长修好、单片耗时稳定后再定（单片本身仍随段数增长，现在并行收益不清）。探针顺带发现两处现有保存点回滚不完整（逻辑臂 `sources`、远端出口标记／阻塞记录不随回滚恢复），已修并合入 isarch `715c8496`（[结果](agents/path_merge_calibration_20261128/result-savepoint-rollback.md)） | [结果与方案](agents/path_merge_calibration_20261128/result-slice-parallel.md) · [回滚简报](agents/path_merge_calibration_20261128/brief-savepoint-rollback.md) |

### 主题 B：path merge 能力校准（合得对、合得全）

- **问题**：路径合并在若干形状上合不起来或合错，需要能力回归兜底。[方案](agents/path_merge_calibration_20261128/plan.md)
- **措施与状态**：S1、S2、Force、H5／E5、配置单份定义已合入（11-28）；I8 延迟发布、B15 透明异常转发、S3（新场景 H6）、C17 跨种类事件顺序（合并曾把寄存器读移到 RAM 访问前，已修）已合入 `5a800d56`；3.3 全量扫描计数完成，四处合计占进程 CPU <0.04%，**关闭不优化**。剩余：4.3–4.4（具体化交付共用、`try_region` 拆分）等主题 A 的拆片改动合入后做；**PM 合并完备化**的不合入决定待主题 A 完成后按新判据复核。 [I8](agents/path_merge_calibration_20261128/result-calib-i8.md) · [B15/S3](agents/path_merge_calibration_20261128/result-calib-b15-s3.md) · [C17/3.3](agents/path_merge_calibration_20261128/result-c17-order-fix.md)

### 主题 C：最终验收——STORE、LOAD 各 2 小时出完整 DAG

- 现状（`isarch@e80727c4`，11-27）：两场跑满 7200 秒未出完整 DAG（见上表）。
- **并行先行（11-29）**：
  - `c-2h-now` 已完成（`d995a40c`，各 7200 秒）：两场仍 `partial / program-timeout`，无错误、panic、OOM。LOAD 新增 task 275 的成功与访存异常返回；STORE 只交付 SB、SH（基线还有 SD、SW）。RSS LOAD 17.7 GiB、STORE 13.9 GiB。[结果](agents/path_merge_calibration_20261128/result-c-2h-now.md)
    - 新卡点①已修（isarch `811d3cff`）：访存返回后 `Ok` 分支的区域外可行性查询（单次 5,071／2,470 秒，sat）。区外判定把合并标签改写为带选择守卫的析取，见证池按析取项试值；小复现原生检查 1→0，矩阵含检查计数逐格一致。长跑中该查询是否归零待实测。[结果](agents/path_merge_calibration_20261128/result-result-branch6.md)
    - 新卡点②已修（isarch `a491b13c`）：STORE SD、SW 卡在 `clint_store` MSIP 真臂取 `data[0]`（段宽仍为符号，取位前证整段位宽唯一，单次 974 秒）。拆片恢复时具体化唯一段宽（SD 四片 8／4／2／1 字节），定下标取位复用范围事实；短测 `@454` 标量重试 3→0，`@38` 独占 5.8→0.09 秒。[诊断](agents/path_merge_calibration_20261128/result-clint-admit6.md) · [结果](agents/path_merge_calibration_20261128/result-seg-width7.md)
  - 其余 clause 120 秒短档筛查：第一批只跑到 40／345 项（scheduler 被长跑占满），28 完成、3 到限、4 出错、5 当前配置无编码。[结果](agents/path_merge_calibration_20261128/result-clause-screen.md)
    - 配置缺口两处已修（isarch `edc514af`）：缺 `sys_enable_experimental_extensions`（BITYPE 启动报错）；符号 PC 最低位未约束，`jump_to` 对齐断言出错（BTYPE、C_BEQZ、C_BNEZ）。复测 BTYPE、C_BEQZ 完整，BITYPE 归为无编码。
    - CSRImm、CSRReg 到限已修（isarch `cbceeaab`）：CSR 回调对符号 CSR 号做 4096 项字符串映射后交给空回调；`const_primops` 现可替换 Sail 定义的函数，全符号配置跳过五个 CSR 回调，两项 82 秒完整出 DAG。[结果](agents/path_merge_calibration_20261128/result-csr-callback6.md)
    - AMO 到限在 `phys_access_check`，待续筛数据再定。
    - `clause-screen2`（sol，只读）：用修好的配置续跑剩余 305 项。[简报](agents/path_merge_calibration_20261128/brief-clause-screen2.md)
- 主题 A 达标后再正式各跑一场 7200 秒；之后探针升至 3600 秒，推进其余 345 个 clause。

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| `make solve-MRET` 冒烟“失败” | **已查清，非缺陷**：默认 `make solve-MRET` 在 `5a800d56` 通过（2 用例、0 错误）。上次失败是把删了前态域的定向 STORE TOML 用于自由前态 MRET：特权级取到 VS/VU 时 Zicfilp 译码守卫抛 internal_error，`mstatus.MPP=2` 在 MRET 映射处出错。复用该 TOML 跑 MRET 时需补 `cur_privilege` 白名单与 MPP≠2 约束。[报告](agents/path_merge_calibration_20261128/result-mret-hypervisor.md)；findings／RESULTS 的条目在父仓分支 `perf/mret-hyp-20261129`。已与本主题记录一并提交并合入 master（`723bf378`） |
| release 下诊断名错、守卫读取测试单跑失败 | 已修，合入 `e162aaf9` |
| 随机填值从 `isla-randfill-20261112` 拆出 | 已合入 `5a800d56`（共用 `--witness-randomization`）；变异、反馈、路径身份改动留在原树待定 |
| 工作树清理 | 规则：`/data1` 可用低于 200 GB 即清，只删 `target` 与源码、保留证据，不删 scheduler 队列引用的文件；11-29 已清今日合入工作树 `target` 约 22 GB（余 340 GB）；盘点见 [清单](agents/worktree-inventory-20261128.md)（A 组 27 个只含生成物，B 组 102 个有源码改动）。`/tmp` 旧文件直接清（11-25 的已清 613 MB） |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite` 6.3 GB，11-28 夜三次任务启动报 `database is locked` | 用户同意归档清理；须在无 Codex 任务运行时做（库被常驻 app-server 使用） |
| 11-29 磁盘故障：本机约 11-28 23:00–11-29 01:00 磁盘写阻塞，本机该时段计时不可信 | 该时段性能测量均在 4090；本机只跑了正确性测试。若后续结论依赖本机该时段计时需重测 |
| T2 对接：整场限时已合入，长测会留 partial 缓存；T2 读回 LOAD 缓存需同次构建的 `isarch`、`rv64d.ir`、原样 `scenario-B-retry.toml` | 用户与 T2 直接沟通，不向主 agent 汇报 |

### 已决定不做

- **单指令内旁路 `tlb`、非对齐访存“至多双页分解”等改 Sail 模型或平台配置的方案：不做。** 理由：`tlb` 是模型的职责，Isla 不应揽走；改 Sail-RISC-V 要保证建模语义与原来一致；这类专用改写会降低 Isla 的通用性。
- **PM 合并完备化：不合入（2026-11-26）。** 依据：2 小时里 3 个写根仍卡 `clint_store`、完成性没有提升，峰值 RSS 21→31 GiB。（原记录还写了“成功根 81→32”，该数量不是判据，已删；按“能合并就合并”待循环能力修好后复核此决定。）
- **`concrete_length` 负缓存：不做（2026-11-27）。** 同世代重复 0 次。
- **锚点“首个上界即停” v2+v3：不合入（2026-11-28，用户定“无代价才启用”）。** Astra 评审：实现正确，未见误删或误收值；但有代价——认证失败时白做（普通模式最多每候选一次 Z3，延后模式 LOAD 600 秒 36 次尝试 35 次未命中），值域变精确会改变下游拆分顺序与义务登记。[评审](agents/path_merge_calibration_20261128/result-anchor-review-astra.md)；分支 `perf/anchor-first-bound-20261128` 留档。
- **逐点优化表达式化简：不再作为主线（2026-11-28）。** 消掉全部重复化简最多快 1.26 倍；用户要求从宏观结构入手。

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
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
