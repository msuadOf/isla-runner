# 简报：程序限时到达时布尔条件求值 panic（RMVVTYPE，sol high，2026-12-02）

- **工作树**：由你在 isla 仓库新建：`git worktree add -b fix/program-stop-panic-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-program-stop-panic-20261202 isarch`（isarch 当前为 `9749c271`）。监督器已放开这个路径的写权限。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。构建目录用 `/var/tmp/codex-scratch/isla-program-stop-panic-20261202/target`。

## 问题

screen5 用 `1fcdba53` 短档 120 秒运行 RMVVTYPE 时出现 panic：

```
thread '<unnamed>' panicked at isla-lib/src/smt.rs:4376:31: 布尔条件模型求值失败: SpeculativeRejectReason::ProgramStopped
```

程序限时到达是正常的停止原因，应按程序停止交付部分结果，跟其他到限项一样，不能 panic。证据见 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen5-20261202/codex-out/` 中 RMVVTYPE 的记录。复现命令写在该目录报告的“回退和新增出错”表里，但要改用本工作树的二进制。

## 要做的

1. 在 `smt.rs:4376` 附近（以当前 isarch 行号为准）找出这次求值失败的来源：哪个调用方在模型求值时收到 `ProgramStopped`，又把它当成内部错误 `expect` 掉了。
2. 修复原则：
   - `ProgramStopped` 和其他停止类原因沿现有的停止通道向上传，最终按程序限时交付；
   - 真正的内部错误仍然 panic，不要加通用兜底。
3. 先写红测，用能稳定触发停止的单测（例如预先置位停止标志）复现这次 panic，再修。
4. 搜一下同类写法：模型求值或推测执行时对 `SpeculativeRejectReason` 做 `expect`/`unwrap` 的地方。会在停止时触发同样问题的，一并修掉。
5. **验收**：
   - isla-lib 库单测通过；
   - 改动涉及执行器，跑 `make test-path-merge` 全矩阵，0 FAIL；
   - RMVVTYPE 用新冻结输入 `output/frozen-v3-atomic-20261202/rv64d.ir`，配上对应的全符号 TOML，交 scheduler 跑 120 秒，确认到限时不再 panic、按到限交付。全符号 TOML 的生成方式参照 screen5 的批次；若需改动，在报告里说明。
6. 一个修复一个提交，说明写 `fix(smt): 中文描述`。报告写到工作树的 `codex-out/result-program-stop-panic82.md`。
