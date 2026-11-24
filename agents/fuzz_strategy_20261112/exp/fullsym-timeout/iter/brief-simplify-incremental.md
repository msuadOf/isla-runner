# 简报（只读调查）：`Z3_simplify`／`Z3_substitute` 能不能增量，我们现在是不是用法不对

## 问题（用户提出，必须给出确定答案，不能停在“不知道”）
LOAD 长根里 libz3 占 CPU 78–84%，其中 `Z3_simplify`、`Z3_substitute` 为主（调用方 `Rewrites::narrow`、`excludes_branch_candidate`、`Rewrites::simplified`、`AnchorProjection::project_assertion`、`structural_bool`；见 `result-z3-simplify-callers.md`）。用户怀疑它们每次都在“重新做一遍”，而推进一步时输入大部分与上次相同。要回答：
1. **Z3 侧**：`Z3_simplify`／`Z3_substitute`（以及 `Z3_simplify_ex`、`Z3_substitute_vars`、`Z3_substitute_funs` 如适用）在 Z3 5.4.0 源码里到底怎么实现？有无跨调用缓存（`th_rewriter` 的 cache 是否每次调用清空？`expr_substitution`／`replace_proc` 的缓存生命周期？）、有无增量接口或参数（如 `rewriter` 的 cache 复用、`simplifier` 的 `solver` 级增量、`params` 里能否控制）？同一个结构相等的 AST 重复 simplify 是否命中缓存？是否有更廉价的等价 API（例如 `Z3_substitute` 一次替换多个、`Z3_get_numeral_*` 的快速路径、`Z3_mk_*` 创建时的自动折叠）？
2. **Isla 侧**：上述各调用点现在是怎么调的：对同一个 AST 是否被反复 simplify（结果有没有保存/复用）？是否对整份定义链“全部重做”而不是只处理新增？是不是调用方式让 Z3 的缓存失效（例如每次新建 Context、新建 rewriter、把 AST 先转字符串、或每次传不同 params）？
3. **量化**：在 LOAD 里量一量：每个调用点的调用次数、**同一 AST（以结构指针或 Z3 AST id 判断）重复被处理的比例**、输入规模随推进的变化、一次调用中“新增部分”占比。短实验即可（见下）。
4. **结论**：指出（a）现在确实没有增量／缓存的位置（文件:行号）及可做的增量方案（保存哪些中间结果、失效条件、正确性不变量）；（b）Z3 已提供但我们没用对的机制；（c）不能增量的位置及原因。每条标明依据是源码还是实验。

## 做法
- Z3 源码：本机无源码时，从官方仓库获取与 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib` 对应的版本（`d6c9b4fbb` 为提交前缀；从 `https://github.com/Z3Prover/z3` 克隆并检出该提交，放到 `/data1/baiyifan/z3-src-d6c9b4fbb`）。只需读源码，不需要编译 Z3。读的重点：`src/api/api_ast.cpp`（`Z3_substitute`）、`src/api/api_ast.cpp`/`api_model.cpp` 的 `Z3_simplify`、`src/ast/rewriter/th_rewriter.cpp`、`src/ast/rewriter/rewriter.cpp`（cache 与 `reset`）、`src/ast/expr_substitution.cpp`、`src/ast/rewriter/bv_rewriter.cpp`。
- Isla 侧：`isla/isla-lib/src/smt/rewrite.rs`、`smt/finite_domain/*`、`smt/no_smt.rs`、`smt/dependencies.rs`、`smt.rs`（`Ast::simplify`、`substitute` 封装）。
- 短实验：在新工作树 `.worktree/isla-simplify-incr-20261124`（`git -C isla worktree add ../.worktree/isla-simplify-incr-20261124 -b perf/simplify-incr-20261124 isarch`）里加临时计数（可编辑、可构建，`CARGO_TARGET_DIR` 放 /data1），用冻结 RV64D IR 与 `scenario-B-retry.toml`（命令见 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`），`-T 32`，先 30–60 秒、必要时放宽到 5 分钟，外限比程序限时多 20 秒；本机有其他任务，不占满核。必须同时看长根开始之前的一段，和（若能用已有的缓存或快照）长根进入后的阶段；长根进入需要约 1000 秒，如果短实验到不了，就在 `-T 32` 跑 20 分钟一场（独占、记录 uptime），在长根进入后继续采集。
- 不修改产品逻辑，不 git 提交，不改 STATUS.md；临时计数代码留在该工作树，不合入。
- 报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-simplify-incremental.md`（中文，先结论后例子；每个结论注明依据）。

## 规矩
Codex 不留脱离进程；30 分钟无进展停下写报告；实验数据够判断就提前结束。
