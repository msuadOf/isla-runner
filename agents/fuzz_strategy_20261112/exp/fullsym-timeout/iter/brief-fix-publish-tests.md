# 简报：修复流式发布合入后编译失败的集成测试与 unused_unsafe 警告

背景：Isla `isarch@5a008335` 把 `isla-lib/src/executor/path_cache/validate.rs` 里原来的 `validate_paths(&segments,&paths,&names,pre_state,pma)` 换成了流式校验器（`validate.rs:614` 的 `new`、`:680` 的 `segment`、`:708` 的 `path`，见 `result.md`“缓存发布流式化”一节）。当时只跑了 `--lib` 测试，没跑集成测试，导致下面三个文件编译失败：
- `isla-lib/tests/path_cache_structure.rs:137,161,199`
- `isla-lib/tests/path_cache.rs:171,202`
- `isla-lib/tests/path_cache_golden.rs:257,349`
均报 `validate_paths` 找不到。另外 `isla-lib/src/smt.rs` 在 1597、1598、4112 行有 `unused_unsafe` 警告（嵌套在外层 `unsafe` 内，若是本次改动引入则一并去掉多余的 `unsafe`）。

任务：
1. 在新工作树 `.worktree/isla-fix-publish-tests-20261121`（分支 `fix/publish-tests-20261121`，基于 Isla 当前 `isarch`）把这三个集成测试改成用新的流式校验器。**测试语义不变**：原来断言“合法输入通过、各类非法结构 panic”的用例，必须保持同样的断言强度（非法输入仍要被拒绝）；不要删用例、不要放宽断言。如果新校验器因此丢了某类检查，说明并补上。必要时在 `validate.rs` 提供一个测试用的便捷入口（把 segments／paths 依次喂给校验器），放在合适位置，不要新建过度封装。
2. 去掉 `smt.rs` 的多余 `unsafe`。
3. 验证：`cargo test -p isla-lib --tests`（至少 `path_cache`、`path_cache_structure`、`path_cache_golden` 三个）全部通过；`cargo test -p isla --lib path_cache` 通过；`cargo build --tests` 无这些警告；`cargo fmt --all`。**本机正在跑 long10（占大量内存）**：不要跑 isarch 大任务；cargo 编译用 `-j8` 以内。
4. 约束：中文；TDD 精神——先让这三个文件编译失败的现状复现，再修；git 写操作只在你的分支上（`git add` 指定文件，不 `commit -a`，不 push），合并由 Claude 做；不留脱离进程。

汇报：先结论后例子；在 `result.md` “缓存发布流式化”一节末尾补一段“集成测试修复”。
