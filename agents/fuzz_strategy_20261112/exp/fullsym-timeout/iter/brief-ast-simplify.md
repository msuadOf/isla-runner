# 送进 Z3 之前先做表达式化简与相同子表达式共享（参考 claripy 的做法）

## 目标（用户 2026-11-18 要求）
claripy 在把约束交给 Z3 前先做 AST 化简和缓存，相同子表达式共享。要在 Isla 里评估并实现**通用**的等价：在 SMT 层（`isla-lib/src/smt.rs`、`smt/`）送给 Z3 前做语义保持的化简与结构共享，降低内部化/位爆破成本。动机：PMA 范围查询（`range_subset`）慢，去掉 PMP 产生的 65 条断言后从 37 秒降到 0.013 秒（result.md「PMA 范围查询重放」「每轮耗时归因」），公式里可能有大量冗余/重复子项；无 SMT 与 defer 模式下大量恒值证明耗时。

## 工作树
`.worktree/isla-ast-simplify-20261118`，分支 `perf/ast-simplify-20261118`（基于 isarch@fe2c9e08）。只改此树。

## 步骤
1. **只读**：Isla 现在已经做了什么（表达式类型、构造时的常量折叠、`Exp` 结构、变量定义/let 展开方式、断言怎样写进 Z3、是否已有 hash-consing）。
2. **取数据（先小后大）**：用 isarch 已合入的慢查询导出（`--slow-query-dump-dir/--slow-query-threshold/--slow-query-dump-limit`）在 LOAD/STORE 整条 clause 取 3–5 份 PMA 范围慢查询（沿用 raw/whole-clause-20261117/*-task.json 写法与 lazy/defer 配置，30 秒–3 分钟起步）。离线（Z3 命令行或 Python z3，只重放，不重跑 isarch）量：树形大小 vs DAG（共享后）大小、重复子表达式比例、常量折叠/恒等律/双重否定/ite 折叠/位切片拼接合并等化简后的大小；再对比化简前后 Z3 的内部化时间、位爆破子句数、总耗时。
3. **实现（有收益才做）**：默认关闭、TOML `[execution_limits]` 或 CLI flag 开关（不用环境变量）；放在新模块，不堆进 smt.rs；化简规则只做语义保持的通用规则（位向量/布尔/ite/切片/拼接/常量），**不得含 RISC-V/模型名/函数名/位置特判**；TDD：每条规则先写等价性测试（可用 Z3 对规则前后公式做等价检查作测试辅助）；`cargo fmt`；区域 120/5 忽略、去重/义务 18、共享历史 4 项不变。
4. **A/B**：同输入同 T32，开/关对照（先 30 秒/1–2 分钟）：真实查询耗时分布、`range_subset` 耗时、PMP 64 轮提交、终态/分钟、RSS。要提议合并时才做 PMP=2 两输入 judge 签收。
5. 报告：冗余度量化、各规则收益、对照数据、风险；不合并。

## 规则
- 只改本工作树；git 写操作由 Claude 做；不动 Sail 模型/基础配置/其它工作树；防御性编程不写 fallback；中文。
- 实验走 scheduler（本机 `public-Super-Server` 或 4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；同时还有别的 Codex 任务在跑，由 scheduler 调度，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「表达式化简与共享」（写前重读、局部编辑），原始数据放 raw/ast-simplify-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆（4090 仅 62.46 GiB）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加要求：配置位置（用户 2026-11-18）
path merge 的参数应是全局的，不属于 region_options。本任务**新增**的开关一律放在 `[execution_limits]` 顶层（与 `path_merging`、`region_step_budget` 并列）并配同名 CLI flag，不要加进 `[execution_limits.region_options]`；已有 region_options 字段本任务不搬动、不改名（统一迁移由 Claude 另做）。
