# 简报：isarch crate 库测试的 7 项旧失败（sol high，2026-12-02）

- **工作树**：自己在 isla 仓库新建：`git worktree add -b fix/isarch-tests87-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-isarch-tests87-20261202 isarch`，isarch 当前为 `7e47230e`。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 背景

isarch crate（根 `isla` 包）的完整库测试，在多个任务的基线上都稳定失败同一组用例：

- 7 项依赖工作目录下的 `rv64d.ir`，缺文件时失败；
- 6 项期望读到符号值，实际得到具体值；
- 1 项 panic 文本与断言不符。

证据见 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-filtered-arms-20261202/codex-out/sync/isarch-tests.log` 和同目录的 `baseline-failures.log`。

## 要做的

1. **复现**：在本工作树跑 `cargo test -p isla --lib`，按实际命令确认，列出失败项。重任务交共享 scheduler。
2. **逐项判断原因**：是测试过时（期望没跟上已合入的语义变化，例如寄存器读具体化、合并改动），还是实现回退。
   - **测试过时**：把期望改成当前正确的语义，提交说明里写清是哪个提交改变了语义。
   - **实现回退**：修实现。
   - **依赖 `rv64d.ir` 的用例**：让测试从仓库内的固定位置取 IR，或者使用测试夹具，使它们在干净工作树上可以运行。不允许跳过这些用例，也不允许把它们改成 ignore。
3. **验收**：`cargo test -p isla --lib` 和 isla-lib 库单测全部通过。若改动了实现，还要跑全矩阵。
4. **报告**：写到 `codex-out/result-isarch-tests87.md`，中文，先写结论；一类问题一个提交。
