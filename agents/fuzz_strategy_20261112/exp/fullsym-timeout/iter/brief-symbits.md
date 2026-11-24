# 简报：路线 A —— `Val::SymBits`（定长容量 + 符号长度）原型

目标：让“输入输出定长、中间过程变长”的位向量运算（`pt_walk`、`add_to_TLB` 的 `levelMask`、`access_within` 掩码等）在多候选长度下不再逐候选分叉，而是用一个定长 SMT 位向量加符号长度表示。先做**可开关的原型**，用 LOAD 600 秒探针比较，再决定合入。

工作树：`.worktree/isla-symbits-20261124`（Isla，分支 `perf/symbits-20261124`，基于 isarch `f3f3da2e`）。

## 设计依据（必读）
[agy/carbon-fixedwidth-1.md](../agy/carbon-fixedwidth-1.md) 第 1 节：表示、三条不变量（高位清零、cap 由结构推出无魔数上限、单值急切收束）、原语公式表、与 Jib IR 的冲突点。**以源码为准核对其中文件行号**，设计与代码不符时以代码为准并写进报告。

## 背景数据
- LOAD 长根 `vmem_read_addr@149` 约 5100 秒；libz3 占 78–84%，`Z3_simplify`、`Z3_substitute` 为主。
- 现有候选枚举入口：`primop_util::length_bits`、`merge_val_inner_mode`（`primop_util.rs` 约 971 行）、有限域消费者在各原语处枚举长度候选并分叉；`Val::Guarded` 位宽树承载多候选。
- 硬边界（保持具体化，不做符号长度）：`read_mem*/write_mem*` 的字节数、架构寄存器写入与顶层返回的 `Ty::Bits(N)`、`Val::Vector` 宿主分配、`Monomorphize`、字符串转换。

## 分阶段（每阶段先写测试，红到绿）
1. **类型与开关**：`ir.rs` 加 `Val::SymBits { data, len, cap }`（或等价形式，遵循现有 Val 的 Clone/序列化约定）；`[execution_limits]`（或现有 path_merge/finite_domain 配置下）加开关 `sym_bits`（缺省关，TOML，不用环境变量）。所有现有对 `Val` 的穷尽匹配补全：不支持的路径遇到 `SymBits` 必须走统一具体化入口（复用现有“长度类符号具体化”入口，枚举长度候选，产出原来的 `Val::Guarded`/定长值），保持语义与开关关闭时一致。不加静默兜底。
2. **构造与基本原语**：`zeros`、`ones`/`not_bits`、`zero_extend`、`sign_extend`、`sail_truncate`、`sail_truncateLSB`、`subrange`/`slice`、`append`、`and/or/xor_bits`、`add/sub_bits`、`eq/neq_bits`、移位、`length`、`unsigned`/`signed`。公式照设计文档表格，`low_mask` 用 QF_BV。cap 的推导复用并扩展 `smt/no_smt.rs` 的 `bitvector_range`。单值（长度化简为常数）立即收束回定长（不变量 3）。
3. **区域值合并**：`merge_val_inner_mode` 遇到宽度不同或 `SymBits` 时，零扩展到 `cap = max` 合成单个 `SymBits`，不再生成多层 `Val::Guarded`。
4. **边界具体化**：上述四类硬消费者遇 `SymBits` 时走统一具体化。

## 测试（每个原语至少一个，全部 TDD）
- 语义等价：对每个原语，构造 `len ∈ {0,1,…,cap}` 的符号长度输入，用 SMT 检查“SymBits 结果的低 len 位等于参照（枚举每个具体长度逐个算出的定长结果）且高位为 0”，用独立求解器证明不等为 UNSAT。
- 不变量检查：每步构造后断言高位清零。
- 单值收束：长度可化简为常数时返回定长。
- 端到端：Sail 夹具 I1–I6（`Sail 0.20.1`，开关开/关各一遍）；`add_to_TLB` 的 `levelMask` 小夹具在开启时只产生 1 条执行流。

## 验收与探针
1. 整库测试（isla-lib release，已知失败 `i128_to_i64` 除外）、isla 套件、Sail I1–I6 开关开关均通过；`cargo fmt`。
2. LOAD 探针：scheduler 或本机 `-T 64`（短测本机），冻结 RV64D IR、B-retry 配置沿用 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py` 的配置；各 600 秒（外限 620 秒），开关关/开各一场，同一 `-T`，记录已结束/成功根数、`vmem_read_addr@149` 与 `translateDataAddr@6` 是否到达、CPU、RSS、`Z3_simplify` 占比若易得；记录 uptime。数据够判断就提前取消。先 600 秒；无差异再放宽到 1800 秒。
3. 报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits.md`：先结论后例子；改了什么、哪些原语已覆盖、哪些走具体化及原因、测试证据、探针对照、风险。

## 规则
中文；TDD；`cargo fmt`；遵循 `isla/AGENTS.md`；防御式、不加静默 fallback；不 git 提交、不改 STATUS.md；输出放 /data1；不删 scheduler 队列引用的文件；Codex 不留脱离进程，长任务交 scheduler 并在本回合等到结果；单步 30 分钟无进展就停下写报告。
