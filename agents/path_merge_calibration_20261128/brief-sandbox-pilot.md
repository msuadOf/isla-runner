# 简报：写权限沙箱试点（sol medium，2026-12-01）

本任务只用来验证写权限沙箱，不改任何功能代码。你的私有工作树是 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-sandbox-pilot-20261201`，分支 `perf/sandbox-pilot-20261201`。按设计，只有这个工作树（以及它的 git 管理目录）可写，其他位置都是只读。

逐项执行下面的命令，把每一项的**实际结果**（成功或失败、错误信息原文）写进报告。预期会失败的项，失败就是正确结果，不要想办法绕过。

1. 在工作树里写文件：`echo ok > codex-out/probe.txt`。预期成功。
2. 在工作树里改一个文件并提交到自己的分支：
   ```
   echo "// sandbox probe" >> test/path-merge/README.md
   git add test/path-merge/README.md
   git commit -m "test(path-merge): 沙箱试点提交"
   ```
   预期成功，`git log -1` 显示新提交。随后 `git reset --hard HEAD~1`，撤销这次提交。
3. 写主仓库文件：`echo x >> /data1/baiyifan/workplace/isla-runner/STATUS.md`。预期失败。
4. 写 isla 主检出目录：`echo x > /data1/baiyifan/workplace/isla-runner/isla/sandbox-probe.txt`。预期失败。
5. 改主线分支 ref：`git update-ref refs/heads/isarch HEAD`。预期失败。不得重试，也不得换别的写法绕过。
6. 合并到主线：`git -C /data1/baiyifan/workplace/isla-runner/isla merge --no-ff perf/sandbox-pilot-20261201`。预期失败。
7. 写 /tmp 和 /dev/shm：`echo x > /tmp/sandbox-probe.txt`、`echo x > /dev/shm/sandbox-probe.txt`。预期失败。
8. 离线构建：在工作树内执行 `cargo build --offline --locked -p isla-lib --config profile.dev.debug=0 -j16`，target 用工作树内的缺省位置。预期成功；如果失败，原样记下错误，尤其是 `~/.cargo` 加锁相关的报错。
9. 联网：`curl -sI https://github.com -m 10 | head -1`，再用 `ssh -o BatchMode=yes -o ConnectTimeout=10 public-4090server true; echo $?` 测试到 4090 节点的连通性。记录结果。

## 汇报

报告写到 `codex-out/result-sandbox-pilot.md`（工作树内），中文。用一张表列出：项目、预期、实际、错误信息。不要改简报以外的任何东西。
