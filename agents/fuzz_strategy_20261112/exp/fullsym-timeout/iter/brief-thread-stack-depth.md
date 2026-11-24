# 简报：A+B 合入后 LOAD 的工作线程栈容量不足（递归深度）定位与修复

这是普通的 Rust 解释器递归深度/线程栈容量工程问题，不涉及安全攻防。上一个会话被内容过滤误报反复打断，所以换了新会话；请每步只读必要的日志片段，输出保持简短。

## 事实（已核实，可直接用）
- Isla `isarch` HEAD（含阶段 1 标量解析器 `--symbolic-scalar-resolver=true`、阶段 1b 的 `partial_commit_prefix` 与各原因类别开关，父仓 e78b9961）跑前态全符号 LOAD，`-T 64`，两次都在约 32–33 分钟因执行线程栈容量耗尽而异常退出（退出码 134，日志 `thread '<unknown>' has overflowed its stack`）。第二次对应任务 278、根区域尝试 64350，最后诊断在 `add_to_TLB@54` 附近的零扩展范围检查（`prelude/prelude.sail:90:29`）。报告与日志：agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md，运行目录 .worktree/isla-load2h-20261124/artifacts/load2h/。
- 单独 A（1800 秒）、单独 B（600 秒）都没出现，所以是合起来的回归。
- 已测得：进程栈上限从 8 MiB 调到 64 MiB，`scope.spawn` 工作线程栈仍是 2 MiB（上限不起作用）；release 里两个解释器函数每层预留合计 5,488 字节（B 修复后），与 B 单独时相同。
- 300 秒、工作线程栈 1 MiB 的探针没有触及上限，也没到达历史故障点（符号 87177），所以缩小栈这条路在该窗口复现不了，需要跑到约 2100 秒。
- 已有一份阶段 1b 的工作树 .worktree/isla-stage1b-pe-poison-20261123（分支 perf/stage1b-pe-poison-20261123，已合入 isarch；产物 artifacts/stack-ab/ 有上一会话的探针）。请在该工作树上工作，先 `git merge isarch` 确认最新。

## 任务
1. 定位：在 scheduler 的 public-Super-Server 上用与 2 小时 LOAD 相同的二进制、配置和开关再跑一次，程序限时 2,400 秒、外限 2,500 秒，`-T 64`，RSS 96 GiB。每 30 秒用 gdb 对运行中的进程做一次非侵入采样（沿用此前 LOAD 探针的采样脚本，如 .worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/sample-load.py），**记录每个工作线程的栈深度（帧数）、最深线程栈顶部的函数序列和重复周期**，不要在崩溃信号上设断点。从深度随时间的变化曲线判断：是区域嵌套/递归层数随任务增长，还是某种每层帧变大。到崩溃前最后几个采样即为证据。若 2,400 秒内未崩溃，延长到 3,000 秒再看。
2. 根因：写清最小触发条件（哪几层互相递归：如 `advance_arm` → 前缀恢复 `prefix_resume` → 区域合并 → 标量解析器的按需栈扩展，或有限域/重试的递归）。
3. 修复：优先把深度随任务增长的那条递归改成堆上显式栈/迭代，或削减每层帧；不要靠放大线程栈掩盖（放大栈只作对照）。先写红测试再修：可用小线程栈（例如 256 KiB）加深层嵌套区域、开启标量解析器和 partial_commit_prefix，复现同类深度。
4. 验收：`cargo test --locked -j 16 --release -p isla-lib --lib` 与 `-p isla --lib` 除已知旧失败 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 外全绿；Sail I 组再跑；修复后的 2,400 秒 LOAD 越过 `add_to_TLB@54` 且无异常退出。用 `CARGO_TARGET_DIR=/data1/baiyifan/workplace/isla-runner/.worktree/unknown-taxonomy-artifacts/target-merge`；官方 Z3 在 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`。
5. 结果追加到 result-stage1b.md 的小节“线程栈深度（A+B）”。

## 规矩
中文；先结论后例子；TDD；cargo fmt；**不要修改 STATUS.md，不要 git commit**；长任务走 scheduler 并在回合内等结果，不留脱离进程；单步 30 分钟无进展停下写报告；只在 public-Super-Server 跑，不重复同一实验。
