# 续跑 screen6-89

上一轮因为共享队列队首被堵而停下：队首只能派到本机，而本机正好暂停了。我已在 scheduler/nodes.conf 打开 skip_blocked_head = true，配置会热重载，现在队首派不出去时，后面的项可以先派到其他节点。

1. 全符号 TOML 补上 satp 约束。ZICBOP 被过滤是因为 rmvvtype-fullsym.toml 缺了 frozen-v3 sd.toml 第 104-105 行的 satp.MODE 合法值约束，把这条约束加进你用的全符号 TOML 模板。已跑的 39 项不必重跑，只重跑 ZICBOP，并在报告里注明模板改动。
2. 按滚动规则（排队中不超过 8 项）续筛剩下的 306 项，然后按原简报完成对照和报告。
3. 若再出现 30 分钟没有派发，先查 sched_ctl.py status 看是哪一项堵住，写进报告，然后继续等，不要停止整个任务。连续 2 小时没有进展再停。
