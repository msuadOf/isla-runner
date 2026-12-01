# 简报：深层嵌套表达式的遍历改为迭代实现（astra high，总时长上限 4 小时，不得产生二级子代理，2026-12-01）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-stack-overflow-20261201`，分支 `fix/stack-overflow-20261201`。上一个会话已在这里做过一部分工作，先用 `git status`、`git log` 和 `codex-out/` 下的记录了解现状，再接着做。
- **可写范围**：只能写这个工作树、它的分支，以及 `scheduler/runtime/`。
- **产物位置**：报告和产物写进 `codex-out/`。
- **运行前准备**：构建或运行前，在同一条命令里先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止事项**：不用 `/dev/shm`；不用 shell 的 here-document；不建工作树、不 rebase、不合并。

## 背景

最新主线上，有 13 条向量密码类 clause 在执行中途异常退出，原因是表达式遍历的递归层数太深，超出了线程默认栈的容量。这 13 条是：VAESDF、VAESDM、VAESEF、VAESEM、VAESKF1_VI、VAESKF2_VI、VAESZ_VS、VGHSH_VV、VGMUL_VV、VSHA2MS_VV、VSM4K_VI、ZVKSHA2TYPE、ZVKSM4RTYPE。

上一个会话已经查明：

- `Exp::map_var` 会递归遍历表达式。VSHA2MS_VV 的循环入口把 528 个守卫串成了 527 层嵌套的 `Or`，`map_var` 在这条链上递归过深。
- 另外，向量寄存器的读写在合并后会形成上千层嵌套的 ITE，其他递归遍历也可能遇到同样的问题。

复现命令：`python3 /data1/baiyifan/workplace/isla-runner/output/clause-screen4-20261201/scripts/repro.py <clause> 120`，输出写到 `codex-out/`。

## 要做的

1. **找全所有递归点**：列出会被深层嵌套表达式触发的递归遍历函数，给出文件:行号。候选包括 `Exp` 的 `map_var`、`modify`、`collect_*`、`Clone`、`Drop`、`Hash`、`PartialEq`，SMT 翻译、化简、有限域构图、依赖收集、`merge_terms` 等。在这 13 条 clause 上逐一确认实际触发了哪些。
2. **改为显式工作栈的迭代实现**，保证语义不变。
   - 连续的 `And`／`Or` 链，在构造时可以考虑改成平衡的结构，或者用 n 元形式表示；但这一改动必须保持语义，并通过已有测试。
   - 不允许用加大线程栈、限制深度、拒绝合并来规避。
3. **测试**：
   - Rust 单测构造深度不少于 10,000 的 `Or` 链和 ITE 链，覆盖每个改过的遍历，要求先红后绿；
   - 13 条 clause 跑 120 秒档，不再异常退出，与 isarch 同机同时对照，按多指标比较：同工作量下的耗时、完成性、RSS、原生查询。
4. **回归**：
   - 全矩阵（6–8 片并行，只构建一次），不新增 FAIL；
   - 库测试通过；
   - 冻结 SD／LOAD 跑 600 秒，不变慢。

## 规则

- 一个功能一个提交，实现和测试放在同一个提交里，说明用 `fix(<英文模块>): 中文描述`；交付前整理好中间提交。
- 不加开关、环境变量；不改 Sail 模型。
- 长任务交给 scheduler，节点优先 4090，`-T 32`。不留脱离会话的进程，结束前确认 controller 都已退出。单步 30 分钟没有进展就停下汇报。
- 报告写到 `codex-out/result-deep-expr-iterative64.md`，中文。先写结论，再写递归点清单（文件:行号）、修法、测试、证据和提交号。
