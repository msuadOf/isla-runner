# 任务：补 PMP 开启的 judge 样本（与另一路"求解器变慢定位"并行，互不依赖）

工作树：.worktree/isla-pmp-judge（分支 fix/pmp-judge-samples-20261117，基于 fef41037，已建好）。只在这里改；不 push；不动基础配置、模型、生产 isla/；另一路 Codex 在 .worktree/isla-timeout-iter-segment-dedup 做求解器分析，不要碰它的工作树。

背景：LOAD/STORE 全符号路径合并（滚动前沿＋分段＋去重）折叠了 pmpCheck 的 64 轮循环，但现有 judge 样本全是 PMP 关闭输入（Machine，pmpcfg 全 0，还钉了 x1/x2，见 iter/raw 与 iter/result.md 的 judge 汇总），折叠后的 64 轮语义没有任何真实样本验证。

要做：
1. 弄清当前 judge / `--check-samples` 如何接受前态与样本格式（读 iter/raw 里六份 `*-sample.jsonl` 及对应 judge 命令）。
2. 构造至少 4 份 PMP 开启样本：TOR、NAPOT、部分匹配（访问跨越区域边界）、锁定位（L=1 对 M 模式也生效）各一份；覆盖 U/S 特权级；不钉 x1/x2。具体前态里让 PMP 部分具体化即可（这是 judge 的输入，不是配置，不违反全符号原则）。
3. 在现有二进制上用短时限跑 judge（-T 32，30 秒/1–2 分钟起步，一般 judge 单份应很快）。若某份在短时限内跑不出完整结果，写明阻塞点（是 judge 需要完整 DAG？还是路径合并不收敛？）与所需前提，不要硬凑、不放宽到长跑。
4. 结果写到 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmp-judge-result.md（新文件，避免与另一路同写 result.md），先结论后例子；明确写覆盖了什么、没覆盖什么、有无不一致（不一致要给出最小复现与是哪一侧的问题）。样本文件放数据盘稳定目录，不放 worktree 的 output（被 scheduler 队列引用的文件不能删）。

规则：中文；30 秒/1–2 分钟起步；本机优先，满了再 4090，少用 preston；长任务交 scheduler（scheduler/scripts/append_queue.py），回合内等结果；不留脱离进程；不取消/重启 daemon 或其他会话的任务；不算哈希；git 提交只提交到自己的分支；单步 30 分钟无进展停下汇报。
