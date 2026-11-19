# 状态合并拒绝的两个真实原因：联合体未激活载荷槽（Poison/未初始化）与 `register_sequence`

## 背景（整 clause 合并第二轮实测，result.md「合并限制全关后的整 clause 合并 → 第二轮」）
最终还原 IR 上，访存调用内的区域根拒绝里，有相当一部分首发于**后代的状态合并阶段**（用户担心的"内层合并失败拖垮外层"已在真实模型上出现）：LOAD 28/84、STORE 27/104。首发位置：
1. `translateDataAddr` pc 53 → `sys/vmem_utils.sail:138:10`，类别 `union_payload`：LOAD 28/84（33%）、STORE 16/104。报告原话："一个臂已初始化 `Ok` 载荷，另一个臂的对应槽位未初始化，合并在符号 BV64 与 `Poison` 之间拒绝。"
2. `clint_store` pc 92 → `sys/platform.sail:162:9`，类别 `register_sequence`：STORE 11/104。
若这些全部合得上（或局部化），调用内上界 LOAD 85.8%、STORE 73.5%。局部化由 `exp/flat-merge-20261118` 的共享核心做（失败只局部，祖先照常合并），本任务要做的是**让这两类合并本身能成功**，减少不得不退回普通分叉的汇合点。

## 工作树
`.worktree/isla-poison-slots-20261118`，分支 `perf/merge-poison-slots-20261118`（基于 isarch@ddddefc8）。只改此树。

## 任务 A：未激活的联合体载荷槽（Poison）可与已初始化值合并
1. **只读定位（先写一页）**：`isla-lib/src/executor/region_merge.rs` 的值合并（`merge_val`/`merge_states`/`merge_value_summary`，搜索 `IncompatibleUnionPayload`、`Poison`、`union_payload` 的来源，约 :1092 附近的 `union_payload` 标签和 `ExecError::IncompatibleUnionPayload` 的产生处）；Isla 里联合体值的表示（`Val::Ctor(ctor, payload)` 与 `UVal::Uninit`/`Val::Poison`、`Val::Struct`、联合体展开成"标签＋各构造子载荷槽"的方式，见 `isla-lib/src/ir.rs`、`executor.rs` 里 `Ty::Union` 处理，约 :721–750 附近）。回答：在 `translateDataAddr`（Sail `sys/vmem_utils.sail:138`）这个例子里，两个臂分别是什么值（哪个构造子、各槽位内容），为什么一边是已初始化的符号 BV64、另一边是 `Poison`，当前拒绝的判据代码在哪一行。
2. **设计通用合并规则（不含模型/函数/位置特判）**：联合体的"未激活构造子的载荷槽"在一个臂里是 `Poison`/未初始化、在另一个臂里是具体或符号值时，合并结果取**已初始化一侧的值**（Poison 视为"任意值"，用已初始化值细化是保持语义的：只有标签匹配该构造子时才会读这个槽，且标签本身已按守卫 ite 合并）。要写清**何时不可用**：该槽位在合并之后会被**无条件读取**（不经标签检查）的情形——此时 Poison 读应报错，合并后读到别的值会掩盖错误；用现有的活跃性/读取分析判定，拿不准就拒绝并计数。同一规则也用于普通局部变量的 `Uninit` 槽：只有"合并后该变量被读取之前必先赋值"（即死变量）才可忽略，其余仍按现有行为。有/无 Z3 共用同一逻辑（见 isla/agents/guides.md）。
3. 开关 `[execution_limits.path_merge] merge_poison_slots`（bool，CLI `--merge-poison-slots=true/false`），**先默认关闭**；不用环境变量；旧位置不兼容。
4. **TDD（先写失败测试）**：参照 `region_merge_tests.rs`/`union_vector_tests.rs`/`nested_enum_tests.rs` 的小 IR 写法：(a) 两臂分别构造 `Ok(x)` 与 `Err(e)`（载荷槽互为 Poison）后合并，再按标签读取各自载荷，断言合并成功且与不合并的普通执行等价（返回值关系与覆盖相同）；(b) 合并后无条件读取未激活槽 → 必须拒绝（不得掩盖 Poison 读错误）；(c) 嵌套联合体；(d) 普通局部变量 `Uninit` 与已初始化值：死变量可合、活变量拒绝；(e) 默认关闭时行为与现状一致。先红后绿；`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1` 及 `nested_merge_failure`、去重/共享历史/配置测试通过（并行 `--test-threads=8` 也跑一次）。

## 任务 B：`register_sequence` 拒绝（`clint_store` pc 92）
1. 只读定位：`register_sequence` 拒绝产生处（搜索该标签，约在 `region_merge.rs` 访问偏序校验），说明该拒绝的含义（两臂对寄存器的读写顺序/访问偏序不一致？）、在 `clint_store`（Sail `sys/platform.sail:162`）里两臂各做了什么访问、为什么顺序不兼容；估计放宽它的风险。
2. 给出**方案但不实现**（需要用户决策）：例如按 `ordered_events=false` 的语义（平铺里已实现"按臂守卫分组的足迹集合"）在递归里也提供该宽松模式，或让校验按寄存器分别比较而非全局顺序；列出会改变的输出/下游消费者（路径缓存、DAG、judge、`--check-samples`，见 flat-merge3 报告对消费者的清单）。

## 验证与对照
任务 A 实现后，用**还原 IR**（`/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/sail-revert-20261118/final/rv64d.ir`）和整合分支同口径探针（本机无 SMT、T32、PMP=64、`step_budget=-1`、`max_merge_depth=-1`、逐路径 1200 秒；程序 30 秒→120 秒；开关关/开）：统计访存调用内区域根的成功率、首发失败阶段与原因、`union_payload` 在 `translateDataAddr` 的次数是否降为 0、新的首发阻塞是什么（整合分支二进制与任务写法见 `raw/merge-all-20261118/round2/`）。若开启后合并成功的结果有疑，PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法，开关开）逐字段比对。预算由小到大，不超过 5 分钟。

## 规则
- 只改本工作树；Isla 保持模型通用（不得含 RISC-V/模型名/函数名/位置特判）；防御性编程不写 fallback；中文；不用环境变量；先检索复用已有抽象，不新创平行写法。
- 实验走 scheduler（本机优先、4090 辅助且注意 62.46 GiB；不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T；不过度测试。
- **报告用绝对路径**写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「联合体未激活槽合并与 register_sequence」，写前重读、局部编辑），原始数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/merge-poison-slots-20261118/`；不要写进 isla 工作树的 `agents/` 里的 result.md。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 下一步（用户 2026-11-18）：并入最新 isarch，使其可合入
你的候选 `37f56282` 基于 `ddddefc8`；isarch 现为 `0bc1af75`（共享区域核心＋内层合并失败局部化已合入，`region_merge.rs`、`execution_limits.rs`、`region_merge_tests.rs` 等大幅变动，且另一个任务 `exp/flat-merge-20261118` 的工作树正在继续改这些文件）。请在你的工作树里 `git merge isarch`（我试合并时 `execution_limits.rs`、`region_merge.rs`、`region_merge_tests.rs` 冲突，已 abort，没有留下痕迹），**保留两边功能**解决冲突：`merge_poison_slots` 的判定要接到共享区域核心的汇合点（`finish_arrivals`/`region_engine.rs`）里，使递归与平铺两种组织者都经过同一个判定点；测试夹具适配新接口（`Option<SmtResult>`、`strategies()`）；把你的新测试加入两种组织者的矩阵。合并后：`cargo fmt`；串行与 8 线程 `region_merge`、`nested_merge_failure`（13 项应继续通过）、有限域/去重/共享历史/配置测试通过；release 构建；PMP=2 两输入 judge 在合并后的最终提交上再做一次（沿用你已做的写法，`merge_poison_slots` 开）；默认关闭小样本逐字节一致。完成后给出"可合入 isarch（开关缺省关闭）"的明确结论；仍不合入，由我合。报告追加到你的章节末尾新小节「并入最新 isarch」（绝对路径、写前重读、局部编辑）。
另：用户的新决定——**忽略读写次序，只考虑赋值关系**（`register_sequence` 这类仅因前态读取次序而拒绝的情形不应存在）正由 `exp/flat-merge-20261118` 的统一任务实现，你**不要**自己实现任务 B 的放宽；保持只分析。
