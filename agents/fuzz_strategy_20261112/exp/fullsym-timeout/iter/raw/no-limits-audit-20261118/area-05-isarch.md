# Area 05 · isarch 主程序探索限制审计

**审计已完成，指定文件未能创建。** `/data1` 在本会话中以只读方式挂载，无法写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-05-isarch.md`。以下为完整报告。全程只读，未运行 Cargo、isarch 或实验。

## 结论

共核对 **31 项探索或产物覆盖限制**。其中 **30 项仍有对应机制，4 项在各自的常规入口上直接生效**：全局 path merge 缺省关闭、合并枚举缺省关闭、旧输出使用单个见证、指定浮点指令优先固定 `FS/VS` 见证。另有 **5 项在选择相应功能后使用隐含默认限制**：合并启用后使用 `Adaptive`、`class_cap=1024`、`path_cap=65536`、单 binary 输出自动加 25 GB 限额、有界输出一小时无新增组合时停止。

**两项历史硬编码默认已去除**：区域步数 8192、嵌套深度 16。两者仍可显式配置。片段数缺省也已不限。`finite_domain_max=64` 位于未合入的候选，当前主线没有该键。另有 **10 项时间、内存或诊断边界**，以及 **3 项遍历或批处理边界**，详见下表。

**随 `make solve-<clause>` 加载的 workaround 仍会限制探索。** 78 份当前 TOML 中，75 份声明 `max_forks_per_branch=1`，78 份声明 `on_limit_reached="concretize"`，共 129 个 `fork_limit` 区域，其中 7 个上限为 0、122 个为 1。`vvtype.toml` 和 `vxsg.toml` 还会按组把 `Illegal_Instruction` 的旧 JSON 用例限为 2 条。区域 fork 预算是否命中取决于当前 IR 的源码位置。`strict=false` 在哈希不符时继续加载配置。见 `isla/scripts/run.mk:111–195,233`、`isla/src/isarch_main.rs:380–398,662–669`、`sail-riscv/configs/isla/workarounds/vvtype.toml:22–33`、`sail-riscv/configs/isla/workarounds/vxsg.toml:3–28`。

依据为 Isla `f983744c0ceee3803eb01c956ddb29e408873f22` 和 Sail-RISC-V `d877550e7d39f2beb2fda06f6815b1a05127ad33`，与父仓 gitlink 一致。`f983744c` 只更新指南。表中 `src/` 和 `isla-lib/` 路径相对于 `isla/`。缺省指参数、环境变量或 TOML 键均未显式给出，条件性缺省单独注明。共享库和 Makefile 只用于核对本区域调用的有效值和影响。

## 探索与产物覆盖

| 文件:行号 | 名称或键 | 现在的值及生效条件 | 影响 | 去除方案 |
| --- | --- | --- | --- | --- |
| `src/isarch_main.rs:507–511,666–669`、`src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:153` | 01 `--path-merging` / `path_merge.enabled` | **缺省生效**，全局 `false`，可用 flag 或 TOML 启用 | 普通入口走 fork，缺少可由区域合并保留的守卫和合并记录。已有 fork 预算时，未展开的臂还会丢失 | 在 isarch 完整 DAG 入口缺省启用合并，显式关闭留作对照。全局状态和循环分析沿用 `solve_execution_limits` 的现有接线 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:373–402`、`isla-lib/src/executor/region_merge.rs:192–202,338–356` | 02 `merge_policy` 的 `Off` / `Adaptive` / `Force` | **条件性缺省**，无局部规则时随全局开关选择 `Off` 或 `Adaptive`。回放期间 Adaptive 会转为 Off。workaround 未声明这类策略规则 | `Off` 跳过合并。Adaptive 区域失败后可回到普通 fork，回放保护避免反复尝试同一失败。启用 fork、回跳等预算还会禁用迭代折叠。显式 Force 失败可以终止运行 | 完整 DAG 缺省尝试合并，失败时保留两臂守卫和后续执行；保留回放防重复。不要用 `Force` 实现默认合并。`--merge-strategy` 缺省 `recursive`，是组织方式选择 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:139–163,252–259` | 03 `max_forks_per_branch` | 源码 `None`，75 份 workaround 加载后为 1 | 同一路径重复到达同一分支时触发截断或单臂具体化，DAG 缺其他可行臂 | 保留 `None`，清除 workaround 的赋值 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:143,260–262` | 04 `max_forks_per_path` | `None`，缺省不触发 | 达到累计 fork 上限后停止完整分叉 | 保留缺省不限 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:144,263–265` | 05 `max_backjumps_per_loop` | `None`，缺省不触发 | 回跳次数到限后，后续迭代的结果可能缺失 | 保留缺省不限 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:145,266–268` | 06 `max_path_depth` | `None`，缺省不触发 | 深路径到限后停止，影响相应后缀和终态 | 保留缺省不限 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/config.rs:1916–1919`、`isla-lib/src/executor/execution_limits.rs:744–759` | 07 `max_fork_pct_per_branch` / `max_fork_pct_check_delay` | 都是 `None`。显式打开百分比限制时，delay 缺省按 0，百分比合法范围为 `0..=1` | 达到比例条件后限制高频分支，delay 只决定何时开始检查 | 缺省保持百分比检查关闭；比例范围校验保留 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:300–344` | 08 `limit_filter` / `branch_limit` / `fork_limit` | 源码缺省无规则；129 处 workaround `fork_limit` 仍有效 | `limit_filter` 确定全局分支和循环限制适用位置；另两种规则在匹配区域施加 fork 上限，影响区域内分支覆盖和循环折叠 | 清除执行限额相关规则。用例若需要显式限额，继续由独立配置表达 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/executor/execution_limits.rs:163,294–298` | 09 `on_limit_reached` | 运行时缺省为 `Truncate`，有预算才触发；78 份 workaround 加载后改为 `Concretize` | `Truncate` 截断路径，`Concretize` 留一个具体化方向 | 缺省不安装预算。需要保留显式预算时，要求显式选择处置策略，完整 DAG 缺省不截断、不采样 |
| `src/isarch_main.rs:434,605–619,700–706`、`isla-lib/src/executor/region_merge.rs:15,237–239` | 10 `--region-step-budget` | **历史默认已移除**。缺省 `None`，`-1` 无限，正整数生效 | 有限配置耗尽会使区域推演拒绝，后续走回退或产生分开的路径 | 保留缺省不限。`0c985a9f` 已移除 `8192` 默认 |
| `src/isarch/region_options.rs:35,67–69`、`isla-lib/src/config/region_options.rs:59–64,98–103`、`isla-lib/src/executor/region_merge.rs:508–515` | 11 `--region-max-merge-depth` | **历史默认已移除**。缺省 `None`，`-1` 无限 | 超过显式深度时拒绝嵌套合并，影响内层合并记录 | 保留缺省不限。`0c985a9f` 已移除 `16` 默认 |
| `src/isarch/exec.rs:1296–1302`、`isla-lib/src/config/path_merge.rs:54–55,85–92`、`isla-lib/src/executor/region_engine.rs:218–224` | 12 `path_merge.max_fragments` | 缺省 `None`，`-1` 无限，无专用 isarch CLI | 显式上限会在局部汇合失败后拒绝继续保留更多片段 | 保留缺省不限 |
| 候选 `bb0f4448` 的 `src/isarch_main.rs:687–690`、`isla-lib/src/config/path_merge.rs:61` | 13 `finite_domain_max` | **当前 HEAD 不存在**。候选开启 `finite_domain_enumeration` 后，省略此键才取 64 | 候选对有限域的结构枚举施加数值上限；当前路径不受这个键影响 | 当前无需删除。迁入候选时去掉 `map_or(64, …)`，省略键即无限，并核对所有消费点 |
| `src/isarch/region_options.rs:36,70–73`、`isla-lib/src/config/path_merge.rs:15–25`、`isla-lib/src/smt/query.rs:211` | 14 `--region-bool-proof-rlimit` / `bool_proof_rlimit` | `0`，缺省不限。显式正值可启用。通用 CLI `rlimit` 未发现 | 给可选布尔证明设置 Z3 工作量预算，可能把证明变成 Unknown，影响剪枝和合并判定；终态必需查询有独立路径 | 保留 `0` 默认，完整 DAG 配方不设正资源额度 |
| `src/isarch/region_options.rs:21–30,93–123`、`src/isarch_main.rs:682–695` | 15 无 SMT 及跳过判定开关 | 四个开关均缺省 `false` | 显式启用可跳过分支或布尔证明。全局 `no_smt` 只允许运行未认证的 `solve-state --path-cache-only --path-cache-write`，且无法完成某些必需查询 | 保留为显式实验开关。完整 DAG 缺省运行必需判定，未认证候选继续单独标记 |
| `src/isarch_main.rs:849–857`、`src/isarch/exec.rs:1933–1945`、`src/isarch/path_cache.rs:625–643` | 16 `--filter-model-exception` / `filter_model_exceptions` | 缺省空，CLI 可整体覆盖 TOML。workaround 未找到该键 | 匹配构造子的异常终态在录入 DAG 或样本前被丢弃；读缓存也会删除匹配路径。摘要单列过滤计数 | 完整 DAG 保存带类型的异常终态；展示或样本导出可进行显式过滤 |
| `src/isarch/exec.rs:1237–1287,1352,2920–2935` | 17 `case_quota` | 源码 `None`。`vvtype`、`vxsg` 加载后 `Illegal_Instruction=2` | 按助记符、完整汇编和返回类别分桶，按签名等距取样；0 丢整桶。丢的是旧用例 JSON。`omitted_cases` 又会经 `solve_summary.rs:27–37` 影响缓存完整性标记 | 清除两份配置。若保留显式输出配额，独立汇报用例遗漏，缓存完整性按保留的路径判定 |
| `src/isarch/encoding_slices.rs:449–455`、`src/isarch/exec.rs:2920–2935`、`isla-lib/src/config.rs:552–562` | 18 `encoding_slices[].case_limit` | `None`。显式值须为 `1..=u32::MAX` | 分片的旧用例 JSON 在排序后只留前 N 条 | 保留缺省不限。若继续保留显式配额，与 `case_quota` 走同一输出统计口径 |
| `src/isarch/exec.rs:2030–2037,2154–2223`、`src/isarch/samples.rs:215–250`、`isla-lib/src/config.rs:1635–1648` | 19 `path_merge.enumeration.enabled` | **缺省生效**，`false`。只配置输出文件也不会自动开启枚举 | 样本写出退到每完成路径一个见证，合并路径内其他守卫组合可能没有样本。缓存可保留原守卫公式 | 请求完整样本导出时缺省启用守卫及被测片段投影枚举；只写 DAG 时继续直接保存符号表示 |
| `src/isarch/exec.rs:2154–2186`、`isla-lib/src/config.rs:1640,2018–2029`、`isla-lib/src/executor/merge_enumeration.rs:690–691,801–813` | 20 `class_cap` | **条件性缺省**，启用枚举后每类 1024 | 守卫类内多余的可行被测位组合不再计入或输出 | 缺省显式表示无限。保留 `class_cap=1` 供每个守卫类一个 corpus entry 的专用输出 |
| `src/isarch/samples.rs:209–234`、`isla-lib/src/config.rs:1641,2018–2029`、`isla-lib/src/executor/merge_parallel.rs:76–87,317–341` | 21 `path_cap` | **条件性缺省**，启用枚举后每路径 65536 | 每条完成路径到达总投影解上限时，中断类或解的遍历，遗漏后续守卫类也有可能 | 缺省显式表示无限；串行、并行和流式枚举一起跟进 |
| `src/isarch/exec.rs:2154–2186`、`isla-lib/src/config.rs:1642,2018–2039`、`isla-lib/src/executor/merge_enumeration.rs:690–691` | 22 `sample_stride` | `1`，缺省输出每个枚举到的解。大于 1 才跳过见证；有界流式要求为 1 | 枚举解按序号取模抽样，样本集合变小，原路径公式仍保留 | 保留 `1`；跳步仅供显式抽样 |
| `src/isarch/samples.rs:143–148,220–228`、`src/isarch/exec.rs:2160–2178`、`isla-lib/src/config.rs:2009–2039` | 23 `max_output_bytes` | **条件性缺省**。一般为 `None`；单 `binary` 后端且未设键会补 `25_000_000_000` 字节。显式预算最少 1024 字节且要求单 binary | 共用写入器达到字节阈值后拒写并通知枚举停止，后续组合无样本；磁盘产物受限 | 删除自动补 25 GB 的分支，缺省使用现有 `SampleOutputs::open`。保留显式预算和文件格式最小容量校验 |
| `src/isarch_main.rs:463,861–868`、`src/isarch/samples.rs:61–68,132–141`、`isla-lib/src/executor/samples.rs:752–769` | 24 `--check-samples-limit` | 缺省 `None`，读取到 EOF。显式只读前 N 行，正整数 | 缩小 judge 输入集，未读取的样本没有检查结果。resident 输入读取采用独立入口，无这项前缀限制 | 保留缺省不限；显式限定时报告检查范围 |
| `src/isarch/exec.rs:1090–1196,2187–2208,2361–2397`、`src/isarch/samples.rs:235–251` | 25 旧输出单见证、非法终态代表值 | **缺省生效**。旧 JSON 对每条编码结果分支选一个模型；未启用枚举的样本每路径写一个。非法终态另按签名为有限域字段尝试代表值 | 一个合并路径可以代表多种可行状态，单模型仅能见证其中一种。代表值是在原路径 SAT 下选取，缓存先保存公式和守卫 | 完整产物以 DAG 和投影枚举为入口。旧单见证模式显式启用，产物标为代表性输出 |
| `src/isarch/exec.rs:2310–2352` | 26 `official_float77.txt` 的 `FS/VS` 见证偏好 | **缺省生效**，名单内旧 JSON 路径能满足时断言 `FS=VS=3`，其他可满足路径沿用原约束 | 已保存 DAG 仍带原守卫。对可同时满足多组 `FS/VS` 的编码分支，旧 JSON 只见证优选组 | 将偏好留在显式代表模式。完整样本从原约束枚举 |
| `src/isarch/exec.rs:149–159,174–215,1849–1859` | 27 固定指令译码使用具体前态和 `allowed.first()` | 自由执行缺省不走这条路线。`--instruction-bits` 入口使用具体初始化表和固定值；枚举 CSR 取允许集合首项 | 若译码守卫依赖该寄存器，首项可能拒绝其他允许初态能译码的输入。多个不同译码结果也会报错。主求解器的允许集合仍完整 | 固定指令入口在所有允许初态上建立译码守卫，保留并传递可行候选。显式固定的前态继续作为输入约束 |
| `src/isarch/encoding_slices.rs:76–95,175–200,245–288,387–458`、`src/isarch/exec.rs:1451–1465` | 28 编码分片支持范围、操作数定值及规划失败 | 分片缺省空；显式启用后只支持 4 个内置布局。`vm=1,rs1=6,vs2=7,vs3=8`，寄存器号不支持 `enumerate`，可显式列值。**未发现分片数量上限** | 定向分片只覆盖配置或默认固定值的组合。规划成功时保留自由批；任一分片规划失败会让当前 clause 连自由批一起跳过 | 完整 DAG 优先执行自由批。把定向规划错误单列。需要全分片时支持 5 位寄存器全域 `0..=31`，保留 IR 类型及编码合法性检查 |
| `src/isarch/value_hints.rs:101–163,201–214,290–332`、`src/isarch/exec.rs:1447–1450,1489–1519` | 29 `value_hints` 候选与分片优先级 | 无 hint 默认只调度自由批。显式 hint 使用固定代表集合，例如错位 4 项、`vl` 界值 5 项。匹配分片时整批 hints 被跳过 | 影响追加定向批的覆盖。自由批不受代表列表影响，但配置导致整个 hint 规划失败会跳过 clause | 保持自由批独立运行。显式分片与 hints 可各自追加，不必取笛卡尔积；相同有效前态才去重 |
| `src/isarch/exec.rs:1423–1425,1523–1524` | 30 缓存单 clause、单批次 | 缓存缺省未开启；开启后硬性要求 `1` 个 clause、`1` 个批次 | 多 clause 或任何附加分片、hint 批与缓存组合会在探索前断言失败 | 单文件格式继续按 clause 和批次保存；入口为各批分配独立缓存子目录并索引，或先完整保存自由批并单列定向产物 |
| `isla-lib/src/executor/sample_outputs.rs:114–135`、`isla-lib/src/executor/sample_budget.rs:58–80`、`src/isarch/samples.rs:220–228` | 31 有界样本输出停写监控 | **条件性缺省**，有界 writer 每 60 秒检查，3600 秒组合数不变或存在 `<输出名>.stop` 就设置 `no_progress` | 正在求解但暂无新组合时也会停止接受样本；检查结果不能证明探索已经结束 | 把进度监控默认改为只记录。保留显式停止文件，独立标记人工停止；整项运行交给外层时间限制 |

## 时间、内存、诊断与批处理

| 文件:行号 | 名称或键 | 现在的值及生效条件 | 影响 | 处理 |
| --- | --- | --- | --- | --- |
| `src/isarch_main.rs:277–302,538–545`、`isla-lib/src/executor/path_timing.rs:103–125` | H1 `--timeout` | 直接 CLI 缺省 `None`；`make solve-%` 通常传 `55m` | 单条路径累计活跃墙钟到限，队列等待不计入 | 保留时间限制 |
| `src/isarch_main.rs:449,546–555,621`、`isla-lib/src/smt/z3_timeout.rs:223–254` | H2 `--smt-timeout` | 直接 CLI 缺省 `None`，默认的 `thread_interrupt` Make 配方传 `1m` | 单次 Z3 operation 的中断时间。能否中断取决于构建及调用路径 | 保留显式时间限制和超时记录 |
| `src/isarch/exec.rs:917–940,2394–2410` | H3 `ISLA_RISCV_MODEL_TIMEOUT_MS` | 缺省 `30_000` ms。已有暂存模型时不重查，有中断功能时期限才生效 | 旧 JSON 终值查询到限会丢这个见证；已捕获的路径仍在，批次摘要记录部分完成 | 将该内部 30 秒默认改为仅显式设置才生效，缺省沿用 H1/H2 和外限 |
| `src/isarch/encoding_slices.rs:453–454`、`src/isarch/exec.rs:1558–1562` | H4 `encoding_slices[].timebox_s` | 缺省 `None`。显式设置时与 `--timeout` 取较小值 | 给该分片的路径设置时间；其他批按各自配置运行 | 保留显式时间限制 |
| `scripts/run.mk:209–212,232–233`、`scheduler/native/worker.py:147–151,180–201` | H5 命令外限、RSS / scope | Make 常规外限 `60m`，有目标覆盖；scheduler 每任务默认 32 GiB，可按任务覆盖 | 整项命令到期或达到内存阈值才由外层终止 | 保留外层硬限制 |
| `src/isarch_main.rs:446–448,622–641` | D1 慢查询导出 | 无目录时关闭；启用后默认 `20s` 和 `5` 份 | 只控制慢查询诊断文件 | 诊断，不动 |
| `src/isarch/region_options.rs:14–18,38`、`isla-lib/src/smt/z3_timeout.rs:83–112`、`isla-lib/src/executor/stats/call_census.rs:7–16` | D2 查询探针和调用统计 | 缺省关闭。查询计时按事件类型 `200_000 / 8192 / 250_000`，调用统计 `100_000` | 到限后只减少日志。这里的 8192 是逐轮日志条数 | 诊断，不动 |
| `src/isarch/exec.rs:1900–1929`、`isla-lib/src/executor/stats.rs:300,321` | D3 热点列表 | 路径 profile 仅显式开启，输出前 12 项；统计摘要取前 30 项 | 只缩短诊断列表 | 诊断，不动 |
| `src/isarch/region_options.rs:37–40,74–91`、`isla-lib/src/config/region_options.rs:107–120`、`src/isarch/timeout_report.rs:44–97` | D4 同 Context 配对及超时 SMT2 | 配对最多 2 个位置。超时 SMT2 默认写文件，开启 itrace 时也写轨迹；该 reporter 生产代码未发现份数上限 | 超时记录和诊断位置设置 | 诊断，不动 |
| `src/isarch/samples.rs:96–106`、`isla-lib/src/config.rs:1646–1648,1994–2007`、`isla-lib/src/executor/merge_predict.rs:248–258,299–325` | D5 `mode=predict`、`predict_probes`、`predict_domain_cap` | 显式预测模式；探测和精确域计数默认各 256，探测最少 200。`mode=count` 也显式选择且不写实际样本 | 影响预测统计的精度和完整性。守卫目录内部使用 `class_cap=1`、不限路径总数；这是内部分类步骤 | 诊断，不动。预测报告保留未知和下界标记 |
| `src/isarch_main.rs:503,874–882`、`src/isarch/resident.rs:50–115,135–193` | P1 `judge_resident_batch_size` | 普通 resident 缺省等于 `-T`；正整数可覆盖 | 每个路径批处理全部输入，结束释放该批求解器。限制同时驻留量，遍历总路径数不变 | 保留 |
| `src/isarch/resident_fast.rs:32–76,96–105`、`src/opts.rs:251–263`、`isla-lib/src/config.rs:1643` | P2 worker 和队列大小 | `-T` 缺省可用并行度；枚举线程缺省最多 16；fast resident 队列容量为 `workers × 2` | 按批或排队处理全部工作。fast 模式单独恢复路径，普通 resident 批大小对它不适用 | 保留并行度控制 |
| `isla-lib/src/executor/sample_budget.rs:128–143`、`src/isarch/path_cache.rs:898–911,943–952` | P3 二进制分块与缓存遍历 | 样本块到 256 行或 256 KiB 就刷新；缓存写出遍历整个路径、记录和片段集合 | 只决定落盘分组。检查点批号、schema、位宽验证及缓存跨格式核对用于确保可读性 | 保留 |

### 编码与模型边界

- `encoding.rs:19–110,138–163` 与 `exec.rs:1875–1886,2858–2869` 会遍历所有可行编码根；普通编码拒绝域再尝试压缩编码。没有固定根数上限。入口只接受真实模型编码域。`exec.rs:338–351,2525–2546` 缺省还会从**旧 JSON**拒绝具体化后未通过译码回环的编码。若完整 DAG 需要覆盖保留编码的 trap 行为，应从译码入口保存 `ILLEGAL` 或 trap 的守卫和终态，保留合法编码校验。
- `isarch_main.rs:721` 固定 `AssertionMode::Optimistic`。`isla-lib/src/primop.rs:299–321` 在断言能为真时约束真侧，`exec.rs:1989` 对已报告的断言失败记数。若验收目标包括模型断言失败，需明确为失败侧生成带守卫的终态；断言成功侧的语义应保持。
- `memory_builder.rs:25–54,200–227,300–350,453–491` 的 CLINT、页表模板和显式排除区域是平台或前态配置。模板中的 512 个页表项属于页表结构。`ISLA_RISCV_DEFAULT_SYM_RAM` 缺省关闭，显式开启才补 `0x8000_0000` 起 256 MiB 的映射。`ISLA_RISCV_MEMORY_MODEL` 缺省 `array`。这些选项会改变被测模型或前态，应按平台逐项核对。
- `path_cache.rs:749–769` 对未认证缓存、错误 schema 和 clause 不一致的拒绝用于维护认证和格式边界。`--path-cache-only` 先保存原公式、全部守卫和记录，随后跳过见证枚举。选择该模式仍可读回已认证缓存再枚举。见 `exec.rs:2080–2120`、`path_cache.rs:472–480`。
- `solve_summary.rs:27–54` 的 `finished` 反映现有摘要统计，`model-coverage` 明确为 `not-measured`。即使 `finished`，出现样本 `path_truncated`、类内截断或异常过滤时，仍需分别查看对应计数和状态。

## 建议的改动清单

1. **先清理实际加载的 workaround。** 在 `sail-riscv/configs/isla/workarounds/*.toml` 删除或注释 `max_forks_per_branch`、`on_limit_reached` 和完整的 `kind="fork_limit"` 区域块；移除 `vvtype.toml:32–33`、`vxsg.toml:22–23` 的 `case_quota`。保留来源元数据和模型配置。避免直接往现有表加 `enabled=false`，因为 `isla-lib/src/config.rs:1908–1910` 会拒绝它与其他键同表。
2. **让完整 DAG 入口默认尝试合并。** 修改 `src/isarch_main.rs:662–706` 和 `src/isarch/exec.rs:1296–1302`，完整 DAG 缺省开启 path merge，保留显式关闭入口。沿用 `region_merge.rs:192–202` 的回放保护；失败时保存各臂完整守卫和后续执行。继续保持步数、深度、片段数、fork、回跳和证明资源缺省不限。
3. **去掉样本导出的隐含上限。** 在 `isla-lib/src/config.rs:1635–1648,2009–2039` 将 `class_cap`、`path_cap` 缺省改为可表达不限的值，删除自动补 25 GB。同步修改 `merge_enumeration.rs:690–691,801–813` 和 `merge_parallel.rs:76–87,317–341`。`sample_stride=1` 继续输出每个已枚举解。
4. **移除写入停滞导致的隐式截断。** `sample_outputs.rs:114–135` 缺省只记录进度，区分显式 `.stop` 和资源超时原因。`exec.rs:917–940,2394–2397` 的终值查询只有显式配置才加独立期限，继续沿用请求级和路径级时间限制。
5. **把符号路径与代表性用例的完整性分别记录。** 修改 `exec.rs:1933–1945,2154–2223,2310–2397,2920–2939`、`samples.rs:215–255`、`path_cache.rs:625–643`。完整 DAG 保留带类型的异常、原路径公式和守卫。显式旧用例配额或见证偏好只影响相应输出。样本 `stop_reason`、类截断和路径截断在样本摘要中可见。
6. **让自由探索免受定向批配置牵连。** 修改 `exec.rs:1447–1524`，先提交自由批，分别处理分片和 hint 规划结果。补齐 `encoding_slices.rs:175–200` 的寄存器全域选择；在 `exec.rs:174–215` 保留固定译码的可行初态守卫。多批缓存采用独立归档单元，保留当前格式的一致性检查。
7. **有限域候选单独处理。** 将来合入 `bb0f4448` 相关代码时，从其 `src/isarch_main.rs:687–690` 去掉隐含 64，并核对执行侧消费点。当前 HEAD 无此项可删。

## 检索方法

- 对 `isla/src/isarch/*.rs` 和 `isla/src/isarch_main.rs` 用 `rg -n` 搜索 `max_`、`limit`、`budget`、`quota`、`stride`、`rlimit`、`timeout`、`batch`、`truncat`、`sampl`、`enumerat`、`filter`、`skip`、`disable`、`default` 和 `const`，排除 `fuzz/` 及测试夹具的命中。
- 复查 `.take(`、`.truncate(`、`.step_by(`、`.chunks(`、`.first(`、`.min(`、`.retain(`、`break`、提前返回和写入停止原因。沿 CLI → TOML → 运行时配置 → 执行收集器、缓存和样本写出器核对生效条件。
- 对 workaround 的未注释键和表逐项计数，对照 `run.mk` 实际加载入口。用 `git ls-tree`、`git rev-parse`、`git diff` 核对版本和审核范围，用 `git log -S`、`git show` 核对历史默认，用 `git grep` 和 `git merge-base --is-ancestor bb0f4448 HEAD` 确认有限域候选未合入。未进行动态验证。
