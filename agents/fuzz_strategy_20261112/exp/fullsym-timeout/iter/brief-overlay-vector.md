# 简报（Astra）：符号下标向量的写日志表示 `Val::OverlayVector`（通用，不专为 TLB）

## 依据（先核实，再做）
[agy/carbon-repeat-rounds-1.md](../agy/carbon-repeat-rounds-1.md) Insight 1 与「点子 1（P1）」（第 26–37、79–181 行）；用户的约束：Isla 是通用符号执行器，**不得为 TLB 做专用旁路**，不改 Sail 模型语义；Carbon 已确认“Isla 里没有替模型旁路状态的先例”，该方向放弃。

事实（需你核实）：`isla-lib/src/primop.rs` 的 `vector_access`（约 2692–2723 行）无条件为 N−1 个槽 `define_const(Eq(n, i))` 再 `build_vector_ite`；`vector_update`（约 3097–3131 行）把一次符号下标写广播到全部 N 个槽；区域汇合 `primop_util.rs` 约 421–432 行 `build_ite_with_inner` 对 N 个槽逐槽构造 `ite`（含构造子标签与全部结构体字段）。Carbon 的探针（Sv39／PMP 缩小）：全均匀 64 槽向量上，读白造 63 个、写 128 个 `DefineConst`；第 2 轮因 64 槽变成 `SymbolicCtor(Some/None)`，单次写 576 个、区域汇合 512 个；`lookup_TLB` 处原生查询第 1 轮 1.74 秒→第 2 轮 10.92 秒。每个 `DefineConst` 在 LOAD 里均摊约 1.2 次 `Z3_simplify`，所以这是 LOAD 里 `Z3_simplify` 调用总量的上游放大器之一。

## 做什么
1. 先用 `#[track_caller]` 计数／探针（沿用既有探针做法，探针放临时分支）在 LOAD 与 STORE 的短窗（`-T 64`，120 秒内；可钉 Sv39、缩小 PMP，缩小项写明）核实上面的数字，并统计全部符号下标向量的来源（哪些寄存器／局部向量）与均匀度。
2. 实现通用的**带守卫写日志向量**：`Val::Vector` 保持不变；新增惰性表示（`OverlayVector { base, writes: [(idx_sym_or_const, guard, value)] }` 或你认为更好的设计），语义必须与逐槽 `ite` 完全一致：
   - 具体下标与全均匀向量零开销（不得多造 `DefineConst`）；
   - 符号下标写入只追加日志项，读取时按日志从新到旧构造 `ite`（只含日志项，不含 N 个槽）；日志长度超过某阈值时按语义等价的方式折叠（不得丢信息）；
   - 区域汇合：两臂的 `OverlayVector` 日志按公共前缀共享，只对差异项做 `ite`；
   - 出口（缓存、迹、样本、寄存器写、抽象事件）前必须收束回普通 `Val::Vector`（沿用 SymBits 的“发事件前收束”做法，不改外部契约）；
   - 可选（先评估再做）：元素是简单位向量／布尔时映射到 SMT 数组理论 `Array(BV(index), elem)`；SeqMemory 已有 `Array(BV64, BV8)` 的先例。元素是结构体时要说明表示。
3. 不加开关；不改外部契约；不加探索限制。TDD：红测（调用 `vector_access`／`vector_update`／区域汇合夹具，断言 `DefineConst` 数量与旧逐槽版相比显著下降，且结果与旧版逐输入等价——用独立 Z3 证明）；Sail 夹具里加一个带符号下标向量的小模型（含读写、区域汇合、出口收束）。
4. 验收（数量级）：同一 LOAD 窗口里符号向量产生的 `DefineConst` 数降 10 倍以上；`Z3_simplify` 总数、`lookup_TLB` 第 2 轮原生查询耗时、`DefineConst` 总数记录前后对比；isla-lib release 全库（除已知 `i128_to_i64`）、isla 套件、Sail I1–I6、区域臂、MRET、`cargo fmt`；LOAD／STORE 本机 `-T 64` 600 秒各一场，根数与错误无退步（约 2 倍内波动照实记录）。

## 规矩
工作树 `.worktree/isla-overlay-vector-20261125`（分支 `perf/overlay-vector-20261125`，基于 isarch `4a98d3ce`）。FR（首次读化简）、PM（Path Merge）、ES（入口）在改别处，你的改动集中在 `primop.rs` 的向量原语、`primop_util.rs` 的汇合、`ir.rs` 的 `Val`。中文；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。被内容过滤误报打断时原样续跑，用尽就新开会话，不降级。报告 `result-overlay-vector.md`（先结论后例子）。
