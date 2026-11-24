# 简报：`vmem_read_addr@149` 第 2 轮起读长符号标量域丢失 → 跨内层合并保留

## 背景（Carbon 分析，需对照源码核对后再做）
[agy/carbon-bottleneck-1.md](../agy/carbon-bottleneck-1.md) 第 1 节第 3 点与「优化 4」：
- `split_misaligned`（`sail-riscv/model/sys/vmem_utils.sail:82-92`）在允许非对齐访存时，把 `bytes = 2 ^ ctz(vaddr)` 汇合成含 65 个语法候选（其中 36 个越界）的 96 层 `ITE` 符号（报告里叫 `Sym(661)`），驱动 `vmem_read_addr` 的 `repeat` 循环最多 8 轮。
- 第 1 轮 RAM 分支在 `defer_scalar_range`（`isla-lib/src/smt/finite_domain/scalar.rs:439`）里把它收窄成 `{1,2,4,8}`；但内层分支合并提交时 `guard_transaction_events`（`isla-lib/src/smt/transaction.rs:813`）把该断言包成析取式 `¬g_ram1 ∨ (Sym ∈ {1,2,4,8})`，且局部保存点弹栈丢弃了 `OperandBound`。第 2 轮进入 `sail_mem_read@78` 时 `PathConditions::bounds` 对析取式返回 `None`，同一符号在翻倍的前缀上重跑 `combined_values`（约 100 组合），历史 2 小时日志里这一处约 2800 秒（占 5100 秒长根的 55%），第 2 轮耗时比第 1 轮高 13.6 倍。证据文件：`result-vmem-read-roots-analysis.md`、`result-load-read-length-profile.md`。

## 要做
1. **先核实**：对照源码和上面两份报告，确认“第 2 轮丢失已证的标量域”这条因果；用最小夹具复现（模拟循环两轮：第 1 轮子臂合并登记 `sym ∈ {1,2,4,8}`，第 2 轮再次消费同一 `sym`，统计第 2 轮 `combined_values`／原生 Z3 调用次数）。夹具作为红测。核实不成立就停下写报告，说明哪里与 Carbon 不符。
2. **持久化标量候选上界**：为符号维护“按定义点与活动守卫深度绑定”的候选上界（`PrefixIndex` 里增 `symbol_upper_bounds` 或等价结构）。规则：
   - 只存推导所依赖的断言与锚点都早于内层保存点（或仅依赖已发布前缀）时得到的超集；推导若用到了当前活动守卫，则条目绑定该 `guard_depth`，退出该层即失效，**不得把仅在子臂 A 成立的收窄集泄漏到兄弟子臂 B**。
   - `rewind`／`guarded_suffix` 把普通前缀缩到记录位置之前，条目失效；`invalidate_candidates`（改绑）清空。
   - 后续轮次直接取缓存超集，只用增量 `excludes_branch_candidate` 过滤本轮新增相关断言，跳过联合枚举。
3. **（独立小项，同样先核实）位掩码剪枝**：`Extract(k-1,0,x) != 0` 已成立且 `0..k-1` 位全为 0 的组合直接判死，使 `2^ctz(vaddr)` 链在 `split_misaligned` 出口精确收束为 `{1,2,4,8}`（见 Carbon「优化 4」第 2 点）。必须是严格重言式蕴含，零过近似；若核对发现与 Sail 实际生成的 IR 形状不符，只做第 2 点并说明。
4. 缺省开，提供关闭开关（TOML/CLI，沿用现有位置和命名风格，不用环境变量）。

## 测试（TDD，红到绿）
- 上述夹具（第 2 轮 `combined_values` 次数 = 0 或与第 1 轮持平，结果与关闭时逐项一致）。
- 守卫泄漏回归：兄弟子臂 B 不得继承子臂 A 的收窄集；回退（rewind）后候选恢复可行，不误判 Unsat。
- 整库 isla-lib release（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6（开关开/关）、区域臂测试组、`cargo fmt`、MRET 冒烟。

## LOAD 验收
长根约 400–1000 秒后才进入，且第 2 轮在 1300–1500 秒附近：基线与候选各一场，同一 `-T 32`、本机 `taskset` 限 32 核、冻结 RV64D IR 与 `scenario-B-retry.toml`（命令见 `.worktree/isla-simplify-incr-20261124/artifacts/run-probe.py`），程序限时 **2400 秒**、外限 2460 秒，顺序跑，记录 uptime；若本机繁忙可改交 scheduler 的 4090 节点（不用 preston）。记录：每个 `vmem_read_addr@149` 根第 1、2 轮的进入／结束时刻、`sail_mem_read@78` 停留、已结束根数、CPU、RSS。数据已足够判断（第 2 轮明显变快或明显未变）可提前取消。

## 规矩
工作树：`git -C isla worktree add ../.worktree/isla-scalar-persist-20261124 -b perf/scalar-persist-20261124 isarch`（基于 `ee7db87e`）。注意另一任务 `isla-incr-rewrite-20261124` 也在改 `prefix_index.rs`／`rewrites.rs`，你的改动尽量集中在 `scalar.rs`、`transaction.rs` 和 `PrefixIndex` 新增字段，减少冲突；报告里写明与它的交叉点。中文；TDD；`cargo fmt`；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。报告：`result-scalar-domain-persist.md`（先结论后例子）。
