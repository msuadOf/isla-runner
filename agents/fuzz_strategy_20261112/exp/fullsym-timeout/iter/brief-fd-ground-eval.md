# 简报：有限域候选检查改为 Isla 侧直接求值，少走 `Z3_substitute` + `Z3_simplify`

工作树：从 Isla `isarch`（当前 `92dc1577` 父仓所指的 Isla 提交，含缺省开启）新建 `.worktree/isla-fd-eval-20261124`，分支 `perf/fd-ground-eval-20261124`。

## 为什么（数据）
`result-z3-simplify-callers.md`（LOAD 长根四个 CPU 采样窗，19,606 条栈）：90.95% 的栈在 `Z3_simplify`／`Z3_substitute`，原生分支查询为 0。调用方集中在有限域的候选循环：
- `Rewrites::narrow`（`isla-lib/src/smt/finite_domain/rewrites.rs:119,122`）：联合候选，把赋值代入断言（19.98% 代入 + 14.12% 化简）。上层是 `Solver::combined_values` 的组合遍历（`arithmetic.rs:501`）。
- `PathConditions::excludes_branch_candidate`（`smt/finite_domain/prefix_index.rs:464,465`）：逐候选找一条代入后恒假的相关断言（14.91% 代入 + 11.51% 化简；末窗 3238 秒单处占 83.45%）。上层是 `Solver::finite_domain_bool` 的候选循环（`smt/finite_domain.rs:417`）。
- `Rewrites::simplified`（`rewrites.rs:150`，16.16%）、`AnchorProjection::project_assertion`（`projection.rs:86`，11.07%）、`Ast::structural_bool`（`smt/no_smt.rs:154`，54.23% 的栈经过它的化简）。
这些位置都是“把候选值代进整条断言，再让 Z3 化简求布尔值”。同一条断言对不同候选重复整式代入，没有跨候选的残余缓存。

## 目标
候选值已全部具体（每个自由变量要么是已具体的锚点值，要么能由已知定义链推出）时，不再构造 Z3 代入后的 AST 再 `Z3_simplify`，而是在 Isla 侧对 `Exp<Sym>` 直接做具体求值，得到布尔值。求值器无法判定（含未赋值变量、不支持的算子）时，退回现有 Z3 路径，结果必须与现有路径一致。

## 做法
1. 先检索仓库里已有的具体求值设施并复用，不要新写一套：优先看 `isla-lib/src/smt/smtlib.rs` 的 `Exp` 上有没有 `eval`/常量折叠（含 `bvadd/bvshl/extract/concat/ite` 等），`isla-lib/src/smt/no_smt.rs` 里 `structural_bool` 的 Isla 侧结构比较，`isla-lib/src/bitvector/` 的 `BV` 算术，`ConstBinding`（`smt/const_binding.rs`）。报告里写清复用了什么、哪里缺。
2. 新增一个“候选赋值下求布尔值”的函数：入参是断言 `Exp<Sym>`、`Sym → 具体 BV 值` 的赋值表（用现有锚点与已知定义代入），出参 `Option<bool>`。遍历断言用显式栈或有界递归，避免再引入深递归（线程栈只有 2 MiB）。变量遇到未赋值符号返回 `None`。
3. 把上面列出的几处调用点按优先级逐个改成“先 Isla 侧求值，`None` 时走原 Z3 路径”：先改 `excludes_branch_candidate`（`prefix_index.rs:464,465`）和 `Rewrites::narrow`（`rewrites.rs:119,122`），再改 `AnchorProjection::project_assertion` 与 `Rewrites::simplified`。每改一处独立可测。
4. 不改语义：任何一处的返回值，在所有测试输入上必须与原 Z3 路径逐项相同；不引入新的缓存失效问题（沿用现有缓存键，求值结果与原路径结果写入同一缓存）。
5. 不加新的探索限制，不用环境变量做开关。新求值路径缺省开启；加一个配置项（`[execution_limits.path_merge]` 下，缺省 true）可显式关掉，便于对照。

## 先写测试（TDD）
- 差分测试：随机生成一批布尔断言（位向量算术、比较、extract/concat、ite、零/符号扩展、逻辑运算），随机赋值，对比新求值器与“Z3 代入再化简”（调用现有 `structural_bool` 的 Z3 路径）的结果，数千个样本全部一致；包含溢出、位宽 1、129 位边界。
- 无法求值的断言（含未赋值变量、不支持算子）必须返回 `None` 并让调用点走回退。
- 针对三个调用点各一个单测：候选循环结果与关闭新路径时逐项相同。

## 验收
1. `cargo fmt`；整库测试全绿（已知失败 `primop i128_to_i64` 除外）；Sail I1–I5 不退步。
2. 本机 `-T 64`，LOAD 600 秒各一次：关闭新路径（基线）与开启（候选），其余缺省配置相同，二进制与配置用 `.worktree/isla-load2h-20261124/artifacts/load2h-defchain/` 的 `rv64d.ir`、`scenario-B-retry.toml` 与 `argv.json`。比 `translateAddrWithPBMT@13` 逐根耗时、`vmem_read_addr@149` 是否更早启动／完成、600 秒内完成的根数。再 STORE 400 秒各一次。节点忙时注意两次顺序执行、不同时跑。
3. 若有明显收益，再各跑一次 LOAD 1800 秒，用 `perf record`（沿用 `.worktree/isla-load2h-20261124/artifacts/load-profile/` 的采样做法）在 1800 秒前后取一个 60 秒窗，对比 `Z3_simplify`／`Z3_substitute` 的栈占比是否下降。

## 规则
中文；遵循 `isla/AGENTS.md`；TDD；不 git 提交；不编辑 `STATUS.md`；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告；长任务走本机前台，在回合内等到结果。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-ground-eval.md`，先结论后例子，含各调用点改前改后的耗时对照。
