# 简报（Astra，独立复审，只读）：复审 Path Merge 补完候选 `perf/merge-complete-20261125`

分支 HEAD `2b4fa7ad`（9 个提交，基点 isarch `e900dacf`）。工作树 `.worktree/isla-merge-complete-20261125`；报告见 [result-merge-complete.md](result-merge-complete.md)、清单见 [result-merge-complete-list.md](result-merge-complete-list.md)，需求见 [brief-merge-complete.md](brief-merge-complete.md)（用户原话要点：判定不看预算限制；内外层相对嵌套时内层失败不传播到外层，Limit/SemanticPolicy 等各类别都不外传；出口与合并按组合分类生成最小叶数）。

## 任务（本次改动范围，不审历史提交，不钻牛角尖）
1. 逐条核对：清单里标“已完成”的项，代码是否真的做到了（给文件:行号）；有没有仍留着预算／深度／片段数／嵌套数／fork 数闸门而影响“能不能合”的判定；有没有失败类别（尤其 Limit、SemanticPolicy、StateEffect）向外层传播的路径。
2. 正确性：准入分析（形参经入参引用间接写入、事务、`PrimopReset(Uninit)`）、写屏障合并（“地址翻译 2→1、5 条普通路径合成 2 组”）会不会丢路径、改变外部可观察的路径集合、事件顺序、错误叶或缓存内容；退回普通分叉是否仍不丢路径。
3. 收尾口径：STORE 成功根 29→27、收尾退出 137 是否由本分支改动引起（读日志判断，必要时短实验）；“独立 property 套件两个既有用例在两种位宽失败”是否确为既有。
4. 一次收集尽可能多的问题，按严重度排序，每条给：位置、失败场景（具体输入→错误输出）、建议修法。不改源码、不提交。
## 规则
中文；先结论后例子；不跑超过 30 分钟无进展的任务；报告写到 result-merge-complete-review.md。
