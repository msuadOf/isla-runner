# Codex 任务书 5：用修复版 emu 跑大规模 campaign，找新分歧（可把 emu 分发到其他机器）

中文汇报，先结论再数字（见仓库根 `GPT_SAY.md`）。**必须跑完并写出报告才能结束回合；不要以提醒或计划结束回合**（XiangShan 仓库的 AI 使用提醒用户已知晓）。遇到错误先自己排查。你经常会因为流断开中途失败：**每完成一个阶段就把进展追加写到 `agents/rust_testcase_20261112/campaign-progress.md`（在工作树内）**，下一个会话可以接着做。你有完整权限和网络。

## 背景与目标

fuzz 闭环：Isla 的 `isarch` 导出 corpus entry → 求解器变异（形态 A/B）→ 判定 → 上 XiangShan emu 与 NEMU 做三方差分（Isla/Sail 为裁决）。之前约 16000 个 mutant 只撞出同一个已知问题 R-XS-001（叶页表项 PPN 超宽时访问错误抢占页错误）。现在 XiangShan 已更新到 511ca530d 并打上上游修复 #6903 的移植（提交 3f20ac89e），**R-XS-001 应不再触发**。目标：用这个修复版 emu 跑一轮 campaign，看有没有新的分歧，并如实分组报告。

## 材料

- **isarch 与 Python worker**：用 `.worktree/isla-randfill-20261112` 的 release 版 `isarch`（`target/release/isarch`，Z3 5.3.4 的 rpath 见该工作树 `agents/rust_testcase_20261112/report-codex-randfill.md`），它带 `--samples-random-seed N`（让导出的 corpus 取值随机，不再全 0）；Python worker 是该工作树的 `tools/fuzz/paging_worker.py`（Rust 经 `--difftest-worker` 默认调用它）。**这个工作树有未提交改动，只读使用，不要改源码**。运行输出放你自己的新目录 `agents/rust_testcase_20261112/campaign-20261112/`（工作树内或仓库内均可，不要写 `/home`）。
- **完整命令参考**：`isla/agents/path_merge_call_support/fuzz-step7.md`、`fuzz-step8.md`、`fuzz-architecture.md`（场景、选项、profile/lock/files 配置、`--difftest-*` 选项，历史 campaign 的命令在里面）。profile/lock/files 的历史样例在备份 `/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/fuzz-step7/` 附近；Python 侧默认路径（`DIFFTEST_XIANGSHAN_DIR`、`PT_DECODE_DIR` 环境变量）可能指向已不存在的工作树，请改用 `/data1/baiyifan/workplace/isla-runner/difftest-xiangshan` 和 `.../isla/agents/path_merge_call_support/pt_decode`（或等价路径）。
- **修复版 emu**：`/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/emu`，NEMU 动态库 `.../xiangshan/ready-to-run/riscv64-nemu-interpreter-so`，观察器（`--observer`）沿用历史配置。
- **远程 emu 运行包**（已部署并验证 `HIT GOOD TRAP`）：本机 `/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/emu-baseline-bundle-3f20ac89e-20261112/`（emu、NEMU so、自带的 glibc 在 `lib/`，用 `run-emu.sh <emu 参数>` 运行，因为本机 emu 要求 GLIBC 2.38 而远端是 2.35）；已拷到 `public-4090server`（用 `ssh public-4090server`，48 核，负载约 16）和 `baiyifan@192.168.103.89`（preston，32 核，负载 50+，很忙）上的 `~/isla-runner/emu-bundle-3f20ac89e/`。远端没有 riscv 交叉编译器，**ELF 在本机构建，只把 emu 运行放远端**。

## 步骤

1. **先本机跑通**：Sv39 LOAD 和 Sv39 STORE 各 1 个小批次（每批 50 个 mutant、8 路以内），确认流水线在修复版 emu 上工作，报告 R-XS-001 命中数（应为 0）。
2. **做 emu 远程分发（用户要求：很多高负载实验放到其他机器上跑）**：写一个包装脚本（放 `difftest-xiangshan/remote-emu/`，Python 或 bash 均可），它冒充 emu：接收与 emu 相同的命令行（`-i program.elf --diff <so> ...`）和环境变量（Python worker 会设置 `PAYLOAD_PC`、`EXIT_LOW`、`EXIT_HIGH`、`XIANGSHAN_DIFF_SO` 等；先弄清 worker 与观察器（`native-nemu-trace.jsonl`、commit trace、`difftest.log`）到底怎么调用 emu 和产生哪些文件），自动选节点（`public-4090server` 并发 ≤ 16、preston ≤ 6、本机 ≤ 4；用 `flock` 文件或类似做槽位，不依赖常驻服务），把 ELF 和需要的输入同步过去，用远端 `run-emu.sh` 运行，把 stdout/stderr 和产生的文件取回原位置，保持返回码一致。然后把 `files.json` 里的 `emu` 指向这个包装脚本。**等价性验证**：同 20 个样本本机直跑与经包装脚本（强制走远端）各一次，分类桶、cause、trace 必须一致；不一致就修，修不好就报告并退回本机并发 ≤ 4 的方案。
3. **正式 campaign**：随机填值打开（`--samples-random-seed 42`），初始 corpus（`class_cap=1`）+ 形态 A/B 变异。先 Sv39 LOAD 1000 个 mutant、Sv39 STORE 1000 个 mutant；顺利再各加 Sv48 1000 个。每个场景独立目录、独立日志，后台运行，每 10 分钟在进度文件里记一次进度。
4. **报告**（`campaign-20261112/report.md`）：每个场景的 agree 数、分歧数；R-XS-001 命中数（应为 0，若不为 0 请分析为什么）；**新分歧按三方 cause 组合（Isla/XS/NEMU）与 PTE 特征分组**，每组给数量和 1–2 个可复现的输入目录；超时、取消、基础设施错误如实列出；总耗时、各节点分担、每千例耗时。

## 资源与规则

- 本机负载很高，其他用户也在用：本机 emu ≤ 4、求解线程 ≤ 8；远端遵守上面的并发上限；不杀别人的进程；不碰 `.worktree/` 里 T1 的运行目录和 `scheduler/`。磁盘 `/data1` 只剩约 140GB，本任务新增 ≤ 20GB（ELF 与日志用完要压缩或清理）。
- 不改 isla 源码、不做 git 写操作。停止条件：同一步 30 分钟无进展，或总用时超过 6 小时，停下写报告说明卡在哪。
