# path merge 架构审查：Claude 的结论（2026-11-28）

依据：3 份 haiku 索引（区域核心、配置与拒绝点、测试套件）、我对源码的抽读（`region_merge.rs`、`frame.rs`、`memory.rs`、`smt.rs`、`smt/finite_domain.rs`、`smt/witness_shadow.rs`），以及 LOAD／STORE 两小时长跑和本日几轮探针的数据。基点 `isarch@e80727c4`（已加 `9a5576c9`）。Astra 的独立审查另交 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-arch-review-astra.md`，两边合并后出方案。

## 一、规模与形状

- 区域合并核心约 1.3 万行：`region_merge.rs` 2,574 行、`region_engine.rs` 1,315 行，另有 `region_engine/`、`region_merge/`、`region_summary*`、`merge_*.rs` 等。单个函数里，`try_region`（`region_merge.rs:667`，约 470 行）和 `execute_loop_region`（`:1873`，约 540 行）最大，准入、执行、汇合、认证、交付的判定交织在一起。
- `SpeculativeRejectReason` 有 53 种；非测试代码里构造拒绝的位置约 90 处（`executor.rs`、`region_merge.rs`、`region_engine.rs`、`symbolic_length.rs` 等）。
- `PathMergeConfig` 有约 30 个布尔开关，`RegionOptions` 约 30 个（其中一半是诊断）。两张表字段大量重复，各有对方没有的字段，靠 `RegionOptions::from_config` 逐项拷贝。

## 二、发现（按对“合并能力 + 速度”的影响排序）

1. **测试配置不等于生产配置。** 生产场景显式打开 14 个开关（十项 `partial_commit_*`，加 `arm_error_leaf`、`defer_exit_check`、`lazy_z3_scope`、`witness_eval`），代码缺省全关。Sail 回归和 Rust 单测大多跑代码缺省，测的不是实际路径；开关组合越多，越没人测得全。
   - **方向：** 生产配置就是代码缺省（A 组已在合入），其余四项同样处理；“关掉某能力”的测试显式写明。

2. **Sail 场景回归没有接进任何测试入口。** `run_scenarios.py` 只能照 README 手跑，所以每次改动有没有让合并能力退步，没人知道。
   - **方向：** 加 `make test-path-merge`，并写进合入验收清单。

3. **`StateEffect` 一个原因，8 处产生点，含义各不相同。** 8 处分别是：`Custom` 区、远程臂不可转移指令、无 RAM 版本、与不透明区可能重叠、循环写内存不能折叠、出口前缀、`Loc::Addr` 写不在入口调用深度、静态摘要缓存。STORE 的 30 次拒绝只能靠日志倒推是哪一处（S2 任务正在专门定位）。
   - **方向：** 拆成带子原因的拒绝，诊断直接给出产生点。代价小，能大幅缩短定位时间。

4. **符号写宽在区域内触发拆分。** 子访问宽是有限域符号值时，`write_mem#` 先 `RetryOperand` 局部具体化，随后同一条指令 `StateEffect`，外层区域部分提交或回退，连锁产生重复叶（SD／SW／SH 各多出 1–2 对行为相同的叶）和三倍的后续译址。SB（宽恒为 1）在同一处合并成功，说明带守卫的写事件本身是支持的。
   - **方向：** 局部具体化出的各候选臂内，写操作照 SB 的方式留在区域内汇合（S2，进行中）。

5. **静态效应摘要不看具体实参。** `vmem_utils.sail:246` 的 `res & not(match_reservation(...))` 中，普通 STORE 的 `res` 恒为 `false`，可摘要仍把 `match_reservation`（配置成 `undefined : %bool`，即可回滚的新鲜声明）当成写状态，13 次整区域拒绝。
   - **方向：** 新鲜未定义值不算状态写；准入扫描用具体实参剪掉死臂（Carbon P6）。

6. **有限域取值逐锚点扫描。** `compute_finite_domain` 把目标定义链上每个带范围的上游符号都当锚点投影一次；LOAD 最慢入口试了 1,267 个锚点，只得到上界。成本是“锚点数 × 定义链”，同一符号换一个世代（新增断言）又从头来。
   - **方向：** 一遍自底向上的值集传播；或只取前沿锚点；或用见证数判定上界已精确。

7. **区域外的普通检查不查见证池。** `witness_fast_sat` 在 `transaction_depth() == 0` 时直接返回，所以区域被拒、退回逐路径推演之后，每次分支检查都送 Z3（STORE 397 次、41,472 线程秒，单次最长 2,182 秒）。
   - **方向：** 区域外同样先试见证池，只用于判 Sat（进行中，诊断会顺带给出这些检查的 Sat／Unsat 分布）。

8. **开关债。** 按“内部优化不加开关”的规矩，`symbolic_scalar_resolver`、`defer_range_proofs`、`defer_ctor_checks`、`merge_poison_slots`、`prune_constant_branches`、`merge_concrete_values`、`defer_call_effect_checks`、`finite_domain_enumeration`、`finite_domain_ground_eval`、`prefix_compact`、`loop_fold_shapes` 都已缺省开，应原生化并删掉字段。`incremental_choice_dag`、`coi_query_slicing` 实测无收益，要么证明收益，要么删掉实现。两张配置表应合成一张。
   - **收益：** 组合爆炸消失，测试才测得全；代码分支少了，也更好读。

9. **大函数里判定交织。** `try_region`、`execute_loop_region` 各约 500 行，准入／执行／汇合／认证／交付交替出现，同一类判定（例如“写操作能否留在区域内”）散在多处。这本身不慢，但让第 3、4、5 条这类问题很难看清。
   - **方向：** 先做第 3 条（拒绝带产生点），再按阶段拆函数；不为拆而拆，优先拆出“写效应准入”一处统一判定。

## 三、对合并能力的期望（写进回归测试的口径）

- 同一出口、后续行为相同的片段必须汇合为一条路径，包括：提前返回与正常返回、不同来源的同一异常、循环不同迭代处的提前返回、迭代次数不同的循环出口。
- 外部效应差异（写内存与否、写宽不同、写不同设备寄存器）用带守卫的事件表示，不拆路径。
- 有限域符号宽度在需要具体值的原语处局部展开、之后汇合，不在顶层分叉。
- 不可达代码里的效应不影响准入。

对应的 Sail 场景草稿见 [test-drafts.md](test-drafts.md)。
