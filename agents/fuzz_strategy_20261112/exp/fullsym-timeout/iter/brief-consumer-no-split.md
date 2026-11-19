# 简报：带守卫的值被"需要具体值"的消费者使用时，在当前指令内完成候选执行并合回（不拆路径）

## 用户原则
所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并。改动面大没有问题，目标是通用化的符号求解引擎。

## 问题（已有证据）
`agents/path_merge_scenarios_20261119/review-satp.md`（SATP 场景 E1–E6，已在 isla `isarch` 的 `isla/test/path-merge/scenarios/E*.sail`）：把符号 2 位枚举经 `match`/`mapping` 映射成 {32,39,48,57} 后继续使用，期望 1 条完成路径，实测都是 4 条（E5 缺省开启具体值合并后从 2 条变成 5 条，比关闭更差）。原因：`merge_concrete_values` 现已缺省开启，映射内部可把不同 I64 合成 `Val::Guarded`；但紧接着编译器插入的取值范围检查（`prop@6`；E4 是 `prop@8`，在 `w == 32` 前的 `isla_type_assume`）等**需要具体整数的消费者**调用 `resolve_value`（`isla-lib/src/executor/concrete_values.rs:31` 附近）→ `retry` 把区域**外**的该指令按每个候选值各重试一次，路径从此拆成 4 条，不再合回。E5 的 `translate@72` 的 `subrange_bits` 还报 `RetryOperand`，使区域推演整体退出。

设计依据：`total-merge-design.md` 第 3 节（消费者）与第 8 节阶段 2（最小生产切片：整数、字符串和纯消费者）；`merge-principle-audit.md` 第 6 节 Top 1（"在同一条指令内完成候选重试"：复用 concrete_consumer 的参数快照和臂事务，让 Known 多值及一般的"候选/补集"走同一通道，参数读取恰一次，公共尾部执行一次）。均在 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/`。

## 目标
让带守卫整数在消费者处不再把路径拆出区域：消费者需要具体值时，**在当前指令内**按候选分别执行该指令的效应，再在该指令结束处用现有区域合并机制合回一个继续帧；结果能合并（同 sort 的 ITE、同类型值）就合成 1 条。验收：E1、E2、E6 达到 1 条（recursive 与 flat、B64 与 B129、具体值合并开与关都要看数据；关闭时不要求）；E5 在缺省配置下不得比关闭时更差（≤2 条），并尽量降到 1；E3、E4 若还需要"不同位宽位向量的带守卫值"（阶段 3）才能合回，写明差距并保持 XFAIL，不要硬凑；其余已有场景（A–D、S1–S6）不得退化，现有 XPASS 保持。

## 技术路径（先读代码，再定细节；有分歧写进报告）
1. 读：`executor/concrete_values.rs`（resolve/retry、`concrete_kind`、`concrete_consumer` 参数快照）、`executor/symbolic_length.rs`（`eval_operands`、`fork_retry_operand`、`fork_symbolic_value`）、`executor.rs` 的 `eval_exp_with_accessor`/`run_special_primop`/`run_loop_inner`、`executor/region_engine.rs`（`merge_states`、`finish_region`、臂事务与 `region_arrivals`）、`executor/region_merge.rs`（`execute_region`、`advance_region_arm`、`take_loop_continuation`）。弄清：现在 retry 是怎样把指令放回任务队列、带什么"重试进度"；区域内的 retry 如何经"共用汇合入口"交回；区域外为何拆路径。
2. 设计"指令内候选区域"：消费者遇到 `Val::Guarded`（或有限域 Known 多值）且需要具体值时，不退出到区域外，而是对该指令开一个**局部区域**，每个候选作为一臂，臂条件为该候选的守卫，执行完该指令（含对参数读取只做一次、对寄存器/变量的写入和事件）后，在**指令结束处**作为该区域的出口汇合：用 `finish_arrivals`/`finish_region`（同一套代码，递归与平铺共用，不要为本任务另写一套合并）合成一个继续帧。其结果值若同类型可合并则 ITE（已有 `merge_val_inner_mode` 的规则）。
3. 复用已有机制：参数快照、臂事务、`retry` 的进度记录；不要新增环境变量；开关用现有 `merge_concrete_values`（缺省开）。不得特判 RISC-V、函数名、PC 或类型名；不加探索限额；SMT 与无 SMT 共用同一逻辑；回滚与保存点（含 `transaction.rs` 中新近的增量撤销、有限域前缀索引、读事件按组投影）必须保持正确。
4. 不变量：(a) 每个输入恰落入一个候选守卫，候选守卫两两互斥且并集覆盖有效域；(b) 参数求值产生的寄存器读/事件只发生一次，不因候选数重复（注意最近刚修复的"区域分组保留读事件"，commit `24ab6001`，合并后的事件投影按组实际读取选择事件，别破坏它）；(c) 某候选在该指令内失败（断言、Poison、模型异常）时，该候选作为独立错误叶/出口保留，不得吞掉，也不得拖垮其他候选；(d) 若候选执行后的结果不能合并（例如位宽不同的位向量，属阶段 3 范围），按现有拒绝策略把该指令的这批继续帧作为**局部汇合拒绝**交回，保持原语义，不要 panic；(e) 严格读写次序模式照旧。
5. 测试（TDD，先红后绿）：Rust 层 `isla-lib/src/executor/tests/` 新增文件（不要把测试堆进已有大文件）覆盖：带守卫整数 {32,39,48,57} 的取值范围检查后 1 个继续帧；带守卫整数与符号 I64 混合；参数读取恰一次；某候选失败的错误叶保留；递归与平铺一致；Known 多值（有限域）同一通道；候选后结果位宽不同时的局部拒绝路径。Sail 层用 `isla/test/path-merge/run_scenarios.py --bitvector both --path-merge-filter '^E'` 与全量 A–E，更新场景元数据：达到目标的由 `xfail` 改为 ready（XPASS 要整体非零，需移除标记）。
6. Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设；先在改动前的二进制记失败基线，只报新增失败）。区域串行测试、有限域测试、`nested_merge_` property（B64/B129）通过。
7. 语义签收：PMP=2 judge（逐路径 450 秒以上，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
8. 观察性数据（不作为合入依据）：本机 T32 原 IR 全符号 LOAD 120 秒、5 分钟：区域根成功、`translateAddr@13` 结束数、在途区域、RSS、拒绝分布（重点看 `retry_operand`、`incompatible_state`、`union_payload`）。

## 范围与规矩
- 工作树 `.worktree/isla-consumer-no-split-20261119`，分支 `perf/consumer-no-split-20261119`，基于 isla 当前 `isarch` 头；每个逻辑步骤单独提交；git 写操作只在此工作树。
- 中文；`cargo fmt`；遵循 `isla/CLAUDE.md`（防御性编程、不要 fallback，内部不变量违反直接 panic；不要过度封装；新增代码放到合适的文件；复用已有抽象）。
- 本机运行，不用 scheduler，不用 flock（本机另有多个长跑任务，不要碰其进程与文件）；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写入 result.md 新章节并给链接；列出需要用户拍板的取舍。
