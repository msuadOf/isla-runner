# 简报：path merge 校准第 0 阶段收尾

工作树 `.worktree/isla-pm-phase0-20261128`，私有分支 `perf/pm-phase0-20261128`。前两个会话的进度在 WIP 提交 `84c69216`、`014dfb7d` 中。先 `git log -3 --stat` 和 `git show` 看已做的部分。

对照 [brief-phase0.md](brief-phase0.md) 的第 1、2、3、5 项，只补还没做完的部分。**第 4 项（H5）不用做**，Claude 已查清原因并另派修复。H5 场景保持现状：长跑配置下记 FAIL，`reason` 改写为“长跑配置下延后义务前缀逐条重拼全部断言，debug 构建中途退出；修复见 perf/deferred-prefix-20261128”。

完成后：
1. 把两个 WIP 提交按功能拆成清晰的中文提交，例如 make 入口、长跑配置档、运行器的诊断输出、各新场景、Rust 准入夹具，可以 `git reset --soft c21020be` 后重新分组提交；
2. 跑 `make -C isla test-path-merge`（两套配置、两种位宽）和 `python3 -m unittest discover -s test/path-merge`，现有 79 个场景不得退步；
3. 报告写 `agents/path_merge_calibration_20261128/result-phase0.md`：先给场景结果总表（每场景 × 两套配置 × 两种位宽 × 三种模式），列出新增 xfail 和 FAIL 及其原因，再列各入口的有效配置差异表，以数据为主。

规则：中文；遵循 `isla/AGENTS.md`；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；不要留脱离会话的进程；单步 30 分钟无进展就停下写进报告；总时长上限 3 小时。
