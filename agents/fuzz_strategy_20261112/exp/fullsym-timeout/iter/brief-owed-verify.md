# 欠的验证：用当前 isarch 基线补做（只跑实验，不改源码）

## 目标
把此前记录"仍欠"的验证做完，用当前 isarch@fe2c9e08 的构建：
1. **PMP=2 judge 复验分段去重 flag 迁移**：此前 310 秒窗口没走到 judge；现在 judge 有分批恢复，同写法（raw/shared-merge-history-20261118 与 raw/segdedup 相关任务）跑 PMP=2 两输入探索+judge，窗口放到能走到 judge（先 15 分钟，不够再放宽）；判定字段与已签收结果比对（语义，不是哈希）。
2. **4090 上 62 GiB 内 judge**：同一任务钉 `nodes:["public-4090server"]`，scope 内存上限按 4090 物理内存（62.46 GiB）以内设；确认分批恢复下 judge 峰值与是否完成。
3. 结论：两项各自是否通过有限语义签收，注明受限范围（窗口内探索、partial 不等于全域）。

## 工作树
`.worktree/isla-verify-20261118`（detached，isarch@fe2c9e08）。只读：release 构建（独立 target、RUST_MIN_STACK=67108864、官方 Z3 5.4.0）后跑实验，**不改源码/配置/模型，不提交 git**。

## 规则
- 实验走 scheduler，本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；不指定 preston；不过度测试。
- 另两个 Codex 任务也在本机/4090 跑实验，由 scheduler 调度，不自行改 -T。
- 报告追加到 iter/result.md 新章节「欠账验证（isarch@fe2c9e08）」（写前重读、局部编辑），原始数据放 raw/owed-verify-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展、RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。
