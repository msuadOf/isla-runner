# 简报：Path Merge 补完候选第二次独立复审（只读，不改代码）

对象：私有分支 `perf/merge-complete-20261125`（工作树 `.worktree/isla-merge-complete-20261125`，最终提交 `53618b88`，相对 `isarch@0cf0ad42`）。上一次复审见 [result-merge-complete-review.md](result-merge-complete-review.md)，修复报告见 [result-merge-complete.md](result-merge-complete.md) 与 [result-merge-complete-list.md](result-merge-complete-list.md)。

只复审本次修复，不审历史提交，不钻牛角尖。逐项判断：

1. 上次的 P1（顶层续行把字符串槽合并后，符号布尔 `flag` 被后续悲观断言终结整个任务，正常路径丢失）是否真正修好：用报告里的最小 IR，三种策略（关合并、递归、平铺）都应有 1 条正常终态，守卫一致。再各构造两个变体（flag 经 AND/ITE 传递后才被断言；槽为非字符串类型），看是否仍丢路径。
2. 其余四项：有序写迹多记、普通侧出口恢复后丢访存守卫、普通限额仍参与合并判断、循环出口最少分两组。每项对照修复提交和测试，确认修复到位、没有引入新的丢路径或多回调（尤其 `53618b88` 的“保留原成员回调”与中断/零指令侧出口）。
3. 去掉限额后是否仍有任何预算/限额类条件决定“合不合并”（grep 并判断）；Limit/SemanticPolicy 类失败是否仍会向外传播。
4. STORE 600 秒对照：基线成功根 30、候选 27，少的三个全是 `translateDataAddr@6`；同时一个写根通过了 `@135` 准入。判断这三个根是被丢掉、被推迟（本窗内没跑完）还是被别的根合并吸收；给出能区分的最小检查（例如同根在更长限时下是否完成），并实际跑一个你认为能区分的短检查（本机 -T 64，限时不超过 20 分钟，交 scheduler）。

规则：只读代码；可以建测试和临时 IR 放在 `/data1` 的自己目录里，不要改分支、不提交、不改 STATUS.md；中文；先结论后例子。报告写到 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete-review-2.md`，结论只能是：可合入 / 需修后合入（列清单）/ 暂缓。
