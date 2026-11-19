# 共享合并历史的语义签收：PMP=2 两份输入 judge（大内存）

## 背景
`perf/shared-merge-history-20261118`（工作树 `.worktree/isla-shared-merge-history-20261118`，已提交）把合并历史改为不可变共享，LOAD 100 秒对照 RSS 11.08→7.85 GiB、末约 30 秒斜率 11.2→0.04 GiB/min，完整 64 轮提交 32 次都有，但提前到 35.6–52.0 秒（基线 73.3–89.9），已结束根区域 `range_subset` 成功 2→24（见 result.md「合并历史共享」）。**语义门未过**：PMP=2 两份输入 judge 在本机 96 GiB scope 下，探索 407.6 秒保存 3683 条路径、31.3 秒完成全部求解器恢复，之后判定阶段迅速增长触 96 GiB OOM（约 484.8 秒，退出 143），`judged.jsonl` 0 行。此前签收（result.md「延迟作用域语义签收（第二次，15 分钟窗口）」）：探索 332.6 秒保存 2810 条路径，judge 峰值 68.8 GiB。内存随保存的路径数增长（resident judge 恢复全部路径的求解器常驻），所以更多路径＝更多内存；共享历史让探索更快、保存的路径更多，反而在 judge 阶段撞线。

## 本任务（只做语义签收这一件事）
用同一最终二进制（`raw/shared-merge-history-20261118/` 的冻结 release）重跑 PMP=2 两输入 judge，**内存上限放大到 190 GiB**：本机 `public-Super-Server`（物理 247 GiB；先查当前其它任务占用，若可用不足 190 GiB 就等 scheduler 排队/降为 170 GiB 并写明）；`MemoryMax` 与 RSS 轮询上限都设 190 GiB，`MemorySwapMax=0`，不设 `MemoryOOMGroup`（写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh` 与 `raw/lazy-judge-signoff-20261118/attempt2-15m/` 的任务 JSON）。其余与上次最终 judge 任务完全相同：逐路径 `--timeout=30s`、整进程窗口 15 分钟（包装 900 秒、scheduler 外限 1000 秒；提交前写明）、T32、defer/lazy/witness 用 TOML/CLI（同上次，无环境变量）、两份实际 r4 输入。只跑一次。

通过判据（与此前签收一致）：sample0 未接纳；sample1 接纳一次，guard_unique/post_unique 为真，148 前态/147 后态寄存器、前后内存、终态、返回结果与关闭侧及历史模型逐字段一致（对照 `raw/lazy-judge-signoff-20261118/attempt2-15m/field-comparison.json` 的做法）。范围写明：限本窗口完成探索的路径，不签全域等价/完整 DAG。若 190 GiB 仍 OOM：记录峰值与阶段，停止，不再加内存。

## 规则
- 只读运行：不改源码、配置、模型，不提交 git，不 push；只新建/追加报告与原始数据；不用 workaround。
- 走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；共享 daemon 须带 `--continue-on-timeout --continue-on-error`，若已退出沿用 `scheduler/scripts/run_remote.py` 前台批次，不重启 daemon。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「共享合并历史语义签收」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/shared-history-judge-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：190 GiB 仍 OOM、节点失联、单步 30 分钟无进展。术语：fuzzing 语境写 corpus / corpus entry。
