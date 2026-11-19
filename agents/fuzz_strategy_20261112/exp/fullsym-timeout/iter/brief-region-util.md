# 区域合并利用率：先查 nesting_limit 与 incompatible_state 是否必要，再做简单方向尝试

## 目标
前态全符号 LOAD/STORE 各 ≤2h 出完整 DAG。无 SMT 长测（result.md「无 SMT 两小时长测」）里区域根尝试结果：LOAD 成功 1100/10346（10.6%）、STORE 654/9757（6.7%）；回退主因 incompatible_state（4543/4876）与 nesting_limit（3982/3687）。要回答：这两类回退是不是必要的，能不能通用地减少，减少后总耗时/终态吞吐/内存怎样。用户 2026-11-18 要求"先做简单方向尝试，收集数据再讨论"。

## 工作树
`.worktree/isla-region-util-20261118`，分支 `perf/region-utilization-20261118`（基于 isarch@fe2c9e08，含延迟作用域、共享合并历史、预算可配置）。只改此树。

## 步骤
1. **只读定位**：`isla-lib/src/executor/region_merge.rs:13` 的 `MAX_REGION_MERGE_DEPTH=16` 写死；`:537` 超深度返回 NestingLimit。弄清：深度怎么计（嵌套的区域，还是调用嵌套？）、为什么设上限（栈？爆炸？）、真实任务里被拒时的实际深度分布与函数/位置（Sail 行号）、被拒后回退到普通分叉的代价。incompatible_state 同理：列出产生它的全部源位置（`region_merge.rs:682/867/1092/1111/2051` 等），给出每个原因的细分类（哪个字段/寄存器/内存/事件不兼容）与计数，必要时加默认关闭的诊断。数据来源：LOAD/STORE 整条 clause 30–120 秒运行（冻结任务写法见 raw/whole-clause-20261117/*-task.json、raw/nosmt-2h-20261118/*-task.json），换新二进制。
2. **判断必要性并做简单尝试**（每个尝试默认关闭，开关用 TOML `[execution_limits.region_options]` 或 CLI flag，**不用环境变量**；TDD；`cargo fmt`）：
   a. nesting_limit：把上限做成可配置（TOML/flag，默认 16 不变），试 32/64/不限，看成功率、耗时、内存、是否栈溢出；
   b. incompatible_state：按细分类里占比最大的原因，找通用的放宽方式（例如允许更多值形态参与合并，或把不兼容状态做成可合并的 ite），先估收益再实现，逐个尝试，不一次做多个。
   Isla 保持模型通用：**不得出现 RISC-V/模型名/函数名/位置特判**；不得为某个 Sail 函数写 workaround。
3. 每个尝试的对照：同输入、同 T32、基线与候选同一 -T；先 30 秒/1–2 分钟，不够 5、10 分钟；指标：区域结果分布、终态/分钟、RSS、真实查询耗时分布。语义门：PMP=2 两输入 judge（沿用 raw/shared-merge-history-20261118 的写法，judge 现有分批恢复）只在某个尝试要提议合并时才做。
4. 报告：哪些回退不必要（理由）、尝试数据、推荐下一步；不合并任何东西。

## 规则
- 只改 `.worktree/isla-region-util-20261118`；git 写操作由 Claude 做；不动 Sail 模型/基础配置/其它工作树；防御性编程不写 fallback。
- 实验走 scheduler（本机 `public-Super-Server` 或 4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；共享 daemon 带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；不过度测试。
- 报告追加到 iter/result.md 新章节「区域合并利用率」（写前重读、局部编辑，其他任务也在追加），原始数据放 raw/region-util-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展、RSS 撑爆（4090 仅 62.46 GiB）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加要求（用户 2026-11-18，覆盖上文相应处）
1. **嵌套深度上限不写死**：`MAX_REGION_MERGE_DEPTH=16` 改成可配置（TOML `[execution_limits.region_options]` 与 CLI flag，不用环境变量），**默认无限**；每次区域尝试在日志/诊断里记录实际嵌套深度（至少深度分布与最大深度）。出现栈溢出/内存问题再处理，把现象与深度如实写进报告。
2. **8192 步区域预算默认关闭**（默认 -1），仍可配置为正整数。
3. **调查延后（defer）模式里"分支条件必须当场得到真实答案，否则拒绝区域"这条规则**：是否必须如此设计，能否通用放宽（例如改为在出口一并检查/保留为待证条件）。先量化被拒次数与占比，再试放宽并给数据。
4. 保持 Isla 模型通用，不做函数/位置特判。默认值变化在报告里单列对照：旧默认（16 / 8192）与新默认的差别（区域结果分布、终态/分钟、RSS）。

## 追加要求：配置位置（用户 2026-11-18）
path merge 的参数应是全局的，不属于 region_options。本任务**新增**的开关一律放在 `[execution_limits]` 顶层（与 `path_merging`、`region_step_budget` 并列）并配同名 CLI flag，不要加进 `[execution_limits.region_options]`；已有 region_options 字段本任务不搬动、不改名（统一迁移由 Claude 另做）。
