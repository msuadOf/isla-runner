# 简报：错误叶分类统计与"纯前态断言"调查（只读）

## 目标

回答两个问题，写成报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-census.md`（中文，先结论后例子）：

1. 全符号 LOAD 探索里的"错误叶"（`arm_error_leaf`：assert 失败的那一臂保留为独立路径）按原因怎么分类，各有多少。
2. 其中有多少条的失败条件只依赖前态符号（不含指令编码、访存地址、页表内容里由指令派生的值），也就是 NA4 那一类：`assert(sys_pmp_grain < 1)` 的失败条件 `grain>=1 ∧ A=NA4` 只由前态决定，取反即可当作前态约束。

## 分类要求（用户 2026-11-22 确认）

把"路径不存在"和"真正的失败"分开，不得混为一个"错误页":

- 可接受：符号执行经 assert 发现路径不存在（条件在当前前态约束下不可满足，或只是模型内部不变量），归为"断言排除"，可以舍弃。进一步细分：(a) 失败条件只依赖前态（可转成前态约束）；(b) 依赖指令/地址等非前态量。
- 不可接受，必须单独归类、不得并入上面：执行错误（ExecError 各类）、SMT 超时、solver_unknown、逐路径到限、IncompatibleState 等。

## 技术路径

只读调查，**不修改任何文件（除了写报告）、不跑 cargo、不跑 isarch、不提交 scheduler**。

1. 读代码找错误叶的产生与记录位置：`isla/isla-lib/src/executor/region_engine.rs`（`close_arm`、`Instr::Exit(ExitCause::AssertionFailure..)`、`optimistic_assert`/`pessimistic_assert`）、`region_merge.rs`、`isla/src/isarch/path_cache/`（错误叶如何写入缓存、schema 7 的共享错误叶前缀）。弄清错误叶携带哪些信息（条件、来源函数与 pc、Sail 源行）。
2. 找现存数据。long10 的缓存已被清理，不要找缓存；用 `.worktree/isla-long10-20261121/artifacts/` 下的 `A/raw.log`、`A/summary.json`、退出统计，以及 long8／long9／long7 的同类文件，统计错误叶按"来源站点（函数＋Sail 源行）"的分布，对照上面的分类。数据不足以分类的部分要如实写"无法从现存数据判定"，不要猜。
3. 对出现次数最多的站点（前 20 个），读对应 Sail 源码（`sail-riscv/model/`，冻结版本 `2edce019`）判断：断言条件是否只涉及前态量（配置寄存器、`sys_*` 初始化后的 let 绑定、CSR 位域等）。给出每个站点的结论和依据（文件:行号）。
4. 给出可行性意见：若在探索前（或第一轮之后）自动收集"纯前态断言的取反"作为前态约束，能覆盖多大比例的错误叶；需要的实现要点（在哪里识别"条件只含前态符号"、约束怎样回灌 `apply_constraints`、怎样把自动加入的约束列进报告供人工确认）。只写意见，不实现。

## 不可改范围

不改任何源码、配置、文档；仅新建上面那一个报告文件。

## 硬性规则

- 中文；输出只放仓库内指定报告文件；git 写操作由 Claude 做。
- 不要为"核对"去算哈希、不要过度测试。
- 单步 30 分钟无进展就停下，在报告里写明卡点。
- 不得留下脱离会话的进程（不用 nohup、setsid、&）；本任务只读，不需要 scheduler。

## 汇报格式

报告开头先给结论：错误叶总数、各类数量（至少含：纯前态断言排除／非前态断言排除／执行错误／SMT 超时／solver_unknown／到限／无法判定）、纯前态占比、前 20 站点表、可行性意见。再给例子和依据。
