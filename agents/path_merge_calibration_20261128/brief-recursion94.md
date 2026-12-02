# 简报：剩余递归改为迭代（sol high，2026-12-03）

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-recursion94-20261203`，分支 `fix/recursion94-20261203`，基于 isarch `dff5b8c7`（已建好）。
- **公共规则**：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。尤其：构建产物、临时文件、日志一律放本工作树内（`CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`），不用 `/tmp`、`/var/tmp`；需要跑 isarch 或长时间 cargo test 时交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `rec94-` 开头）；32 GiB 上限。
- **总时长上限**：4 小时。

## 背景

screen4 的 13 项向量密码栈溢出已由深层表达式迭代化（`d3b1ea71`）修掉。当时的报告列出仍保留递归、目前没有负载触发的位置（只读）：`/data1/baiyifan/workplace/isla-runner/output/worktree-archive-20261202/isla-stack-overflow-20261201/codex-out/result-deep-expr-iterative64.md` 第 28–54 行。行号以那时的分支为准，先在 `dff5b8c7` 上重新定位：

1. **路径缓存读回**：`isla-lib/src/executor/path_cache/expr.rs` 里 `impl From<Exp> for smtlib::Exp<Sym>`（约第 478 行）和 `impl From<AssumeExp> for smtlib::Exp<Loc<String>>`（约第 899 行）递归重建核心表达式。正向转换（约第 318、739 行）已经用后序归并，照它的写法改反向转换。
2. **缓存镜像的派生遍历**：同文件 `Exp`、`AssumeExp` 的派生 `Clone`、`Debug`、`PartialEq`、Serde（序列化/反序列化）以及默认 `Drop`，深层时会沿子节点递归。
3. **核心 `Exp` 的派生 `Debug`**：`isla-lib/src/smt/smtlib.rs` 约第 160 行。
4. **带守卫的 `Val`**：`isla-lib/src/primop_util.rs` 的 `concrete_kind`、`guarded_integer_expr`、`list_choice`（约第 930–945 行），`isla-lib/src/ir.rs` 的 `remap_symbols`（约第 368 行）。

## 要做的

1. **先写红测**：对每一类构造 10,001 层的深表达式或深层带守卫值（沿用 iterative64 里深层回归测试的构造方式），确认现在会栈溢出。测试线程栈用默认大小，不要靠加大栈来通过。
2. **改为迭代**：用显式工作栈，复用仓库里已有的迭代遍历写法（正向转换的后序归并、`d3b1ea71` 引入的显式工作栈）。派生实现要改的，手写等价的迭代版本：
   - `Debug` 输出必须与派生版逐字一致（写测试对比浅层表达式的输出）；
   - Serde 的线上格式不能变，已有缓存文件要能照常读回（用现有 golden 测试或补一个小的 golden 文件）；
   - `Drop` 用迭代拆解子节点，避免深层释放时栈溢出。
   能证明某一类在当前代码里不可能出现深层输入的，写明依据（文件:行号）后可以不改，但要在报告里列出。
3. **验收**：红测转绿；isla-lib 全库、isla 库单测通过；`make -C <工作树> test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD（`output/frozen-v3-atomic-20261202/`）600 秒与 isarch 同机同时对照，不得变慢（缓存读回在 SD/LOAD 的收尾阶段会用到）。

## 报告

写到 `codex-out/result-recursion94.md`，中文，先写结论（改了哪些、留了哪些及理由），再写依据、测试、证据和提交号。一类改动一个提交，`类型(英文模块): 中文描述`。单步 30 分钟没有进展就停下汇报；结束前确认队列项全部终结。
