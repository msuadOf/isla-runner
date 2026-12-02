# 简报：把 scheduler 的 panic 判定补丁移植到当前 master（sol high，2026-12-02）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/runner-panic-port-20261202`，这是根仓库的工作树，分支 `fix/scheduler-panic-port-20261202`，基于 master。
- **可写范围**：只能写这个工作树、它的分支和 `scheduler/runtime/`。
- **产物位置**：报告和产物写在 `codex-out/`。
- **禁止**：使用 `/dev/shm`；使用 here-document；rebase；合并到 master；修改子模块指针。

## 背景

根仓库分支 `fix/limit-panic-20261121`（11-21）有一个提交 `a7d4036f7`，标题是"调度器保留路径 panic 诊断并记录验收结果"，一直没有合入。补丁里有关 scheduler 的部分包括：

- **`scheduler/native/stop_policy.py`**：新增 `PATH_FAILURE_EXIT_CODES`，包括退出码 66（求解超时丢路径）、101（Rust panic）和 SIGABRT，把这些退出码判为任务错误。
- **`scheduler/native/worker.py`、`scheduler/scripts/run_remote.py`**：把以 `[PATH_LIMIT_PANIC]` 开头的日志行识别为错误，并在 worker 结果里按退出码标记失败。
- **相关测试**：`scheduler/tests/test_direct.py` 等。

master 上的 scheduler 此后改动很多。这些文件里，有的与分支内容相同，有的不同。补丁中 README、STATUS、findings、RESULTS 等文档的改动已经过时，**不要移植**。

## 要做的

1. 对照 master 上 scheduler 的现状，逐项判断补丁的每个行为在 master 是否已有等价实现：
   - 已有的，写明位置（文件:行号）；
   - 没有的，判断现在是否仍然需要。例如：Rust panic 退出码 101 会不会被当成正常结束？未完成路径会不会被漏报？
2. 仍然需要的，按 master 现有结构移植：先写红测，再实现，测试转绿。
3. 验证：跑 `scheduler/tests` 全部单测。
4. 一个提交，说明写成 `fix(scheduler): 中文描述`。
5. 如果全部已有等价实现，就不提交，只写报告说明。

## 规则

- 单步 30 分钟没有进展就停下汇报。
- 报告写到 `codex-out/result-panic-port68.md`，中文，先写结论，再逐项写判断和证据。
