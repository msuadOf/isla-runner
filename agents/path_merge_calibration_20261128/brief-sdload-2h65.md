# 简报：最新主线上的 SD／LOAD 两小时正式验收（sol high，只读运行，2026-12-01）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-sdload-2h-20261201`，分支 `check/sdload-2h-20261201`，检出 isarch `e91f33ee`，由 Claude 建好。
- **可写范围**：只能写这个工作树和 `scheduler/runtime/`。主仓库可读不可写。
- **报告和产物**：全部写进工作树的 `codex-out/`。
- **构建或运行前**：在同一条命令里先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 shell 的 here-document；改源码、提交、合并。

## 目标

T1 的验收要求是：冻结 SD（`STORE / 0x0020b023`）和冻结 LOAD（`LOAD / 0x0000b103`）各在 2 小时内写出 `completeness=complete` 的 DAG，并且错误、panic、未完成路径都为 0。

- 此前在 `d77c384c` 上已经通过：SD 3,628 秒，LOAD 1,967 秒。
- 在 `281b06ac` 上同机复跑：SD 1,853 秒，LOAD 2,163 秒。
- 之后又合入了全部能合并第一批（`7a2b79ab`）、内层汇合提前（`960d5d7a`）、删除两个开关（`44d18864`）、循环有限域（`e91f33ee`），只做过 600 秒窗口对照。

本任务要确认：在最新主线 `e91f33ee` 上，SD 和 LOAD 仍然通过两小时验收。

## 做法

1. **构建**：在工作树内 release 构建 `isarch`，命令为 `cargo build --release --locked --offline --config profile.release.debug=false --bin isarch`。
2. **输入**：复用上一次正式验收的输入，不改任何内容：
   - 冻结 IR 和两份 `scenario.toml`，与 `output/formal-2h35-20261201/` 所用的完全相同；
   - 运行与证据提取脚本 `output/formal-2h35-20261201/run-formal.py`、`extract-evidence.py`；
   - 批次写法参照 `formal-batch.json`。

   只把 isarch 换成本次构建的二进制。批次文件和输出目录都放在 `codex-out/` 下。
3. **参数**：`-T 32 --path-merging --path-cache-only`；程序限时 7,200 秒，调度外限 7,260 秒。SD 优先派到 4090，LOAD 派到本机，两项同时运行，不指定 preston。
4. **进度判定**：沿用 `output/ok-branch34-20261130/run-completed-checks.py` 的规则，连续 1,800 秒无进展才停。不另加计时探针。
5. **记录**：
   - 各阶段时刻：四片到齐、出口义务认证、首片 Sat、整组交付、DAG 清单写出、进程结束；
   - `completeness`；
   - 错误、panic、未完成路径数；
   - 峰值 RSS。

   和 `d77c384c` 那次、`281b06ac` 那次放在一起对照。
6. **到限时**：给出仍在执行的 Sail 函数和源码行，以及已经停留的时间。

## 规则

- 长任务交给 scheduler，不留脱离会话的进程；在本回合内等到结果，结束前确认 controller 都已退出。
- 报告写到 `codex-out/result-sdload-2h65.md`，中文，专业词汇保留英文。先写结论（SD、LOAD 是否各在 2 小时内写出完整 DAG），再写阶段时刻对照表和证据位置。
