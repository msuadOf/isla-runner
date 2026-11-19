# 简报：接着完成"区域合并后寄存器读事件缺失"的修复

## 状态
上一个 Codex 回合已在 `.worktree/isla-readevent-20261119`（分支 `fix/region-read-event-20261119`）**复现了问题**：四个叶子各读一次同一寄存器 R，普通分叉时四条完成路径各有一次 `ReadReg`；Recursive 与 Flat 分组后只有一组保留了读事件，其余三组缺失。工作树里有未提交的半成品（`git status`：executor.rs、region_engine.rs、region_merge.rs、smt/logical_arm.rs、smt/transaction.rs 及两个测试文件），回合中途中断。思路：让事件投影按每组实际读取选择事件，并保留真实的重复读取次数。

## 任务
1. 在该工作树里先读 `git diff`，评估半成品是否合理；红灯测试（四叶读同一寄存器 R，flat 与 recursive 都断言每组含 `ReadReg(R)` 且与不合并基线一致）若缺失先补齐。
2. 完成最小的通用修复（不特判寄存器名或 RISC-V；SMT 与无 SMT 共用同一逻辑；"合并必须保留重复读取次数"等既有测试不退化）。
3. 跑区域串行测试和相关测试。Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设）。先在改动前的基线上记失败清单，只报新增失败。
4. 语义签收只跑 PMP=2 judge（逐路径 450 秒以上，T32），与既有签收一致。
5. 提交到该分支（git 写操作只在此工作树），结果写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节。

## 规矩
中文；本机运行，不用 scheduler，不用 flock；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
