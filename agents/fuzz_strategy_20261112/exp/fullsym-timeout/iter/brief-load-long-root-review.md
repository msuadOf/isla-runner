# 简报：审查 LOAD 长根优化的三个提交（`perf/load-long-root-20261126`）

## 背景与目标

主线 LOAD 的三个 `vmem_read_addr@149` 长根到限仍在途。Codex Astra 已在新分支 `perf/load-long-root-20261126`（基点 `isarch@f0d13cf2`，工作树 `.worktree/isla-load-long-20261126`）做了三个提交，实测把两个根到 100 万 IR 步的根内耗时从约 57/51 分钟降到约 34/27 分钟（约 1.7–1.9 倍），三个目标根一小时内都越过 100 万步；各窗保住相同 33 个成功根，486 格 Sail 场景、484 份路径 JSON、MRET 与基点一致。报告见仓库 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md`（先读）。

**你的任务是审查这三个提交的正确性与可靠性，发现致命问题就在同一轮修好，修完如实汇报；没有致命问题就明确说"可以合入"。** 合入由 Claude 做，你不要 merge、不要 push、不改 `isarch`、不改 `STATUS.md`、不改子模块指针。审查只针对这三个提交（`f0d13cf2..35e64943`），不审历史代码。

三个提交（按顺序）：
- `0de37342` 整数窄化先用选择图证明候选上界均可表示
- `50b10cac` 按独立析取项的见证跳过整组不可能判假的投影
- `35e64943` 在主线延迟事务的出口检查未决整数窄化

三个提交都只在 `isla-lib/src/smt/finite_domain/` 下，合计约 185 行。用 `git -C .worktree/isla-load-long-20261126 show <hash>` 看每一笔的完整 diff，用 `git log f0d13cf2..35e64943` 看序列。

## 为什么这三处可能出错（审查重点，逐条给结论）

这三处都是"用更便宜的充分条件跳过一次完整的 Z3 投影/枚举"。**每一处的风险都是同一个方向：充分条件其实不充分，于是把一个本应继续推导（或本应判为溢出）的窄化误判为"可安全跳过/可表示"，最终在正常路径上留下错误的窄化结果。** 这类错误不会让测试变红（现有断言覆盖不到），只会让缓存里的路径语义悄悄改变。所以每条都要从"反例"角度审，不要只看"测试过没过"。

### 1. `choice_values_within`（`0de37342`，`arithmetic.rs` 新增、`scalar.rs` 调用）

新增 `Solver::choice_values_within(prefix, sym, fits)`：在选择图上遍历 `sym` 的取值，若全部满足 `fits`（能表示成 i64）就返回 true，让 `scalar_domain_within_i64` 提前返回 true、跳过后续 `resolve_scalar` 的逐组投影。

必须核实：
- **选择图是否是 `sym` 可取值的可靠超集。** `with_choice_graph` / `ChoiceGraph::visit` 遍历出来的是"忽略断言相关性时 `sym` 可能取到的所有值"，还是可能漏值的子集？只要存在"某个真实可达值越界但选择图没枚举到"的情况，`all(fits)=true` 就是不可靠的，会把越界值漏掉。读 `ChoiceGraph` 的构造与 `visit`，确认它对自由输入是完备枚举（每个候选值都是一个有限域常量），不会因缓存/预算/剪枝丢掉候选值。这是三处里最关键的一条。
- **预算语义。** `SCALAR_PROOF_BUDGET=512`，`remaining==0` 时回调返回 false。确认 `visit` 在回调返回 false 时整体返回 false（表示"没证成"，回退原路径），而不是返回 true 或被误读成"遍历完成且都满足"。预算用尽必须是保守回退。
- `root = graph.build(&Exp::Var(sym))` 返回 `None` 时的 `return false` 是保守回退，确认即可。
- `fits` 用 `signed(value)` 取有符号解释，和原 `Known/Bounded` 分支一致；确认没有引入位宽/符号性变化。

### 2. `has_independent_witness`（`50b10cac`，`projection.rs` 新增、`prefix_index.rs` 调用、`ground.rs` 辅助）

在 `prefix_index.rs` 收集"与锚点相关的断言"时，新增过滤：若某条断言 `has_independent_witness(...)` 为真，就不把它加入待投影列表。论点是：该断言有一个与锚点无关的析取项能被具体赋值取真，因此代入锚点任何值都不能把这条断言变假，也就不能靠它排除任何候选。

必须核实：
- **极性遍历只在该传播的节点上传播。** 代码只在 `desired==true` 时过 OR、`desired==false` 时过 AND、遇 NOT 翻转 `desired`，其余节点一律当叶子用 `has_witness` 判。确认这条规则没有多传播：特别地，`desired==true` 遇到 AND 时**不能**往下传播（一个合取项为真推不出整句为真），`desired==false` 遇到 OR 时**不能**往下传播——核对代码确实只在匹配的连接词上进栈。
- **`!self.affected.contains(&node)` 是否真正保证"该节点与锚点无关"。** `affected` 集合怎么构造、是否覆盖锚点出现的一切上层节点？只要有一个"其实受锚点影响但不在 `affected` 里"的节点被当成独立叶子并用 `has_witness` 判真，结论就错。读 `affected` 的来源。
- **`has_witness`（`ground.rs`）的语义。** 它用 `project_value(root, Some(fill), &mut 64)` 取一个具体赋值判真假。确认：这是把该节点**单独**求值（不叠加周围路径断言），那么"单独可为真"对"不能排除候选"就是充分的（排除需要 断言∧(锚点=候选) 不可满足；无关析取项可满足 ⇒ 恒可满足）。同时确认 `&mut 64` 这个预算耗尽/过宽时返回 `None`（保守，不当成有见证），不会误判为有见证。
- **只用于单条断言的候选排除，绝不合取。** `excludes_branch_candidate` 是逐条断言判定，`has_independent_witness` 过滤后其余断言仍各自投影。确认没有被拿去认证"多条断言的合取可满足"（那会错：N 条各自有独立见证，合取可能冲突）。代码注释也强调这点，核对调用点确实如此。
- `stopping()` 时返回 false（保守回退），确认无害。

### 3. 延迟出口检查（`35e64943`，`scalar.rs`）

`scalar_domain_within_i64` 在快速路径失败后，若 `definition(sym).is_some() && region_queries_deferred() && !no_smt() && RegionOptions::current().defer_range_proofs`，直接 `return false`，把范围证明推迟到区域出口。

必须核实：
- **返回 false 在这里是"延迟"而不是"静默接受错误值"。** 读调用方：`scalar_domain_within_i64` 返回 false 后发生了什么——是生成带守卫的重试、把窄化条件挂到区域出口？确认区域出口的延迟断言检查（`assert_region_exit` / `check_deferred_assertions`）**一定**会在窄化值用于正常路径之前跑，并能对越界给出 Sat/Unsat。测试 `uncertain_narrowing_checks_the_original_domain_at_region_exit` 覆盖了 Sat/Unsat 两路，确认它真的走到了出口检查、而不是只测了窄化本身。
- **三个前提同时缺一不可。** 若没有活动延迟事务、或 `no_smt`、或 `defer_range_proofs` 关、或符号无定义，必须落到原 `resolve_scalar` 路径。逐个确认没有哪条会被旁路。
- 确认 `region_queries_deferred()`（运行时状态）与 `defer_range_proofs`（配置）不会出现"一个说延迟、一个说没配"导致漏检查的组合；两个都查是否是必要且一致。

### 4. 通用约束（三处都要守）

- 这是库内部的证明优化，**不加**任何开关（合入后原生开）、**不用**环境变量配置、**不新增**探索数量上限/域大小上限。`SCALAR_PROOF_BUDGET` 只是可选证明的预算、预算用尽保守回退，不算限制域规模——确认它确实只是"证不出就退回完整推导"，没有把本可完成的枚举截断成错误结论。
- 不特化 LOAD 或某个 PC/源码位置；对任意位宽、任意模型通用。
- 不改 `STATUS.md`、不 push、不合入 `isarch`、不动子模块。

## 可改 / 不可改

- **可改**：`.worktree/isla-load-long-20261126` 工作树内、分支 `perf/load-long-root-20261126` 上的源码与测试。发现致命问题就在本工作树修复，按功能拆中文提交追加到该分支（不要改写已有的三个提交）。修哪个文件、复用哪些现有函数，按上面定位的来。
- **不可改**：`isarch` 及主线、`STATUS.md`、子模块指针、别人的工作树；不 merge、不 push。
- 只读分析也可以，但务必带 `--write`（报告要能落盘）。

## 验收（不要过度测试，够判断即可）

修复后按需跑，不必全跑：
- `cargo test --release --offline --locked -j16 -p isla-lib --lib -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`（已知失败项跳过）。
- 若改到投影/窄化相关，补或改用例覆盖你修的反例；`cargo fmt --all -- --check`。
- 报告里已有的 486 格 Sail、484 路径、MRET、33 成功根等结论如无改动不必重跑；你若改了会改变语义的代码，需重跑对应的 Sail 场景子集确认不退步。

## 资源与停止

- 单步 30 分钟无进展就停下汇报。总时长上限 2 小时。
- 本机跑即可，不占 4090、不用 preston。

## 汇报格式（先结论后例子，中文）

写到 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root-review.md`（相对主仓库根）。结构：
1. **一句话结论**：可以合入 / 需先修（列出致命问题）。
2. 上面 4 节每条的核实结论：可靠 / 有风险（给出具体反例或构造思路）/ 存疑（说明为什么不确信）。
3. 若修复：改了什么、为什么、对应哪个反例、提交 hash。
4. 未覆盖或仍存疑的点（如有），如实写，不要为凑结论掩盖。
