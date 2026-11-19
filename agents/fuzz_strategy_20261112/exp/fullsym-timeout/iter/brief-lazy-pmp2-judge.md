# 补语义门：延迟 Z3 作用域候选的 PMP=2 judge（先查为什么没进 judge）

## 背景
上一轮（result.md「延迟 Z3 作用域」，`## PMP=2 judge短档`）：同一最终二进制 `raw/lazy-z3-scope-20261117/inputs/isarch-lazy-scope`、冻结的两份 PMP=2 具体输入、defer 开、新开关 `ISLA_REGION_LAZY_Z3_SCOPE` off/on，程序 30 秒/包装 45 秒/外限 1 分钟，两侧都没进入 resident judge，`judged.jsonl` 0 行。因此以下两个语义门都未验证：
- 输入 1：第 0 项 A=NA4 应被过滤（断言失败臂丢弃）。
- 输入 2：第 0 项匹配、第 1 项 A=NA4 应被接受，且后态与模型一致。
没有这两个门，延迟作用域的提速结论没有语义保证。注意：输入 2 里"第 0 项已匹配并提前返回，第 1 项 NA4 的前态必须保留"正是死臂带完整守卫、而不是无条件 A≠NA4 的关键区别。

## 目标
1. 查清为什么两侧都没进 resident judge（给日志证据：是预算不够、输入/缓存问题、PMP=2 的区域在 judge 前就要跑完整展开、还是别的）。以往 judge 踩过的坑：缺 `mtime`、远端输入缓存过期、`mip` 编码；先对照这些。
2. 修好后让开关 off/on 两侧都完成这两份输入的 judge，开/关结果必须一致；输入 1 应被过滤，输入 2 应被接受且后态一致。不改输入语义，不具体化前态，不关 PMP/非对齐，不减条目，不用 workaround。
3. 若原因是预算，按 30 秒→1–2 分钟→5 分钟→10 分钟逐级放宽（只在没数据时升档）；T32；`nodes:["public-4090server"]`；不指定 preston；不加 --smt-timeout；每次提交前写明程序限时与外限。

## 范围与规则
- 工作树：`.worktree/isla-lazy-z3-scope-20261117`（分支 fix/fullsym-lazy-z3-scope-20261117，已提交 96549e16）。优先只改输入/任务配置，不改 Isla 源码；确需改源码时 TDD、`cargo fmt`、不留 workaround，且只改默认关闭路径，不提交、不 push（git 写操作由 Claude 做）。
- 不动 scheduler、基础配置、Sail 模型、其它工作树。
- 长任务走 scheduler，在本回合内轮询到出结果并写入报告后才结束回合；不得 nohup/setsid/& 或自写排队脚本。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「延迟 Z3 作用域 PMP=2 judge」，原始数据放 raw/lazy-pmp2-judge-20261117/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展、RSS 撑爆、或发现开/关结果不一致（写反例并停）。
- 术语：fuzzing 语境写 corpus / corpus entry。
