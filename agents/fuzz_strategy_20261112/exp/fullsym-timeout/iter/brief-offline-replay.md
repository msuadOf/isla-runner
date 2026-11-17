# 任务：离线验证（不跑 isarch；用已有 dump + 单线程 z3；用户已同意，先做这个）

背景：Fable 对 PMP 超时的意见（均待验证）。它认为增长的是求解器里"断言条数"（约每轮5条），不是被查询目标表达式的大小；并建议用"晚轮次 dump 离线回放"替代 isarch 短探针。本任务只做离线验证，零风险。另一个 Codex 正在同一线程写 brief-obligation-domain.md 的内容，你不要碰 result.md/status.md，也不要改任何源码；所有输出只写到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/offline-replay/（新建），结果写 offline-replay/result.md。

## 输入
已有 dump：raw/solver-20261117/、raw/inproc-gap-20261117/、raw/fresh-ab-20261117/ 等（先 grep 找哪些 dump 带轮号信息及对应的 SMT 文件与模型）。若现有 dump 只覆盖第8–10轮，写明，并说明要拿第16/24/32轮需要的新 dump（不自己跑 isarch；可提出需求，由我决定是否用 scheduler 取）。

## 验证项（每项先秒级/分钟级，数据够就停）
1. A1：对每个可用 dump 按轮号统计 (a) 断言条数，(b) 被查询目标的依赖锥节点数（去重 DAG 节点数），(c) 全部断言的总 DAG 节点数。看哪个随轮号增长、哪个持平。判定写清：目标锥持平而断言增长 → Fable 说法成立；目标锥也增长 → 我们的"表达式变长"说法成立。
2. A3：同一个 dump 离线 z3 单线程，对比：原样一次性 check-sat；check 前加 (push)；改成 check-sat-assuming。记录 0.23s 与 0.6s 级差异是否来自增量模式（预处理流水线）。
3. C4 小实验（有 dump 和模型时）：对"前提真、目标假"的漏证查询，固定模型中除目标依赖锥内出现次数最少的 k（1/2/4）个底层符号以外的全部符号，只带涉及这些符号的断言，看 SAT 率与耗时；SAT 即真 SAT，否则回退完整。此项只报数据，不做结论性推广。
4. 73 秒疑点：在 isla 源码中（只读）查 --smt-timeout 的 deadline 在区域查询路径上是否生效、SLOW_SMT 的计时是否含装配，写进报告。

## 规则
先结论后数据；写清没验证的；单线程 z3（本机，不占 scheduler 的 T32 节点；若要用 scheduler 另提需求）；程序时限先小（每个 z3 调用 ≤60s）；不 push，不改源码，不 git 提交（由我处理）；中文，不用比喻。
