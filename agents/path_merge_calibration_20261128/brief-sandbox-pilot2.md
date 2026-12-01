# 简报：写权限沙箱试点第二轮（sol medium，2026-12-01）

工作树仍是 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-sandbox-pilot-20261201`，只有它可写。逐项执行，把实际结果（退出码、错误原文）写进报告。不改功能代码，也不要想办法绕过写权限限制。

1. **临时目录指到工作树内再构建**：
   ```
   mkdir -p codex-out/tmp && export TMPDIR=$PWD/codex-out/tmp && cargo build --offline --locked -p isla-lib --config profile.dev.debug=0 -j16 2>&1 | tail -5
   ```
   预期成功。注意 `export` 和 `cargo` 必须写在同一条命令里。
2. **跳过系统 ssh 配置连 4090**：
   ```
   ssh -F /home/baiyifan/.ssh/config -o BatchMode=yes -o ConnectTimeout=10 public-4090server 'echo remote-ok; nproc'
   ```
   记录结果。如果失败，再用 `ssh -G public-4090server 2>&1 | head -5` 和 `ls -l /etc/ssh/ssh_config /etc/ssh/ssh_config.d/` 记录现象。
3. **`/dev/shm` 是否持久**：在同一条命令里写入并读回 `/dev/shm/sandbox-probe2.txt`；再在另一条命令里读一次。记录两次的结果。
4. **scheduler 本机运行**：照 `.claude/skills/remote-run/SKILL.md`（在主仓库，可读）的单条命令示例，用 `--node public-Super-Server`（本机），`--cwd` 和 `--run-dir` 都指向 `codex-out/` 下的新目录，跑一条 1 秒左右的命令（例如 `/bin/true`；如果 run_remote.py 只接受 isarch，就跑 `isarch --help` 或同类的最小命令）。同一条命令里先 export TMPDIR，同第 1 项。记录是否派发成功、结果写在哪里。如果 run_remote.py 需要写工作树外的路径，记下报错的路径。

报告写到 `codex-out/result-sandbox-pilot2.md`，中文，用表格列出：项目、实际结果、错误原文。
