# 续跑 screen4-panics63（r6/r7）

之前几个会话被平台过滤误拦，无法继续，这里开新会话接手。

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen4-panics-20261201`，分支 `fix/screen4-panics-20261201`。
- **原要求**：`agents/path_merge_calibration_20261128/brief-screen4-panics63.md`；公共规则 `brief-common-20261202.md` 必须遵守。
- **构建目录**：`/var/tmp/codex-scratch/isla-screen4-panics-20261201/target`。

先看 `git log` 和 `codex-out/`，了解已经做到哪一步，然后接着做：

- 成对复测中，8 项都没有再出现原错误。
- 矩阵中剩下的 8 个失败组合都在前缀计数场景的结果探针上。先查清楚它们是否由本分支的改动引起：
  - 用 isarch 主线二进制跑同一场景。主线也失败的，算既有失败，在报告里注明，不在本任务里修。
  - 只有本分支新出现的失败才要修，修完重跑这几个组合。
- 输出命令结果时只看必要的几行，不要整段打印大量源码。
- 整理提交，把报告写到 `codex-out/result-screen4-panics63.md`，然后结束回合。
