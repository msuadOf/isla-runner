# 查因 A：PMP/PMA 结果分派查询慢与逐路径到限


## 共同背景
smt-long3（带 SMT，LOAD/STORE 各 -T 32，2 小时，isla `isarch@5af7617e`，还原版 IR，父仓 `a3ba3310`）未生成完整 DAG。报告在 `result.md` 章节"带 SMT 长跑第三轮（含错误叶认证优化）"（约 13762 行起），原始数据在 `.worktree/isla-smt-long3-20261121/artifacts/`（raw.log、progress.tsv、comparison.md、log-evidence.json、scenario.toml、load/、store/）。用户要求：**每一个现象都要查清"是什么原因"，不是只描述现象**。给出因果链和证据（日志行、IR/Sail 位置、小复现、计数），分清"已证实"和"推测"。本简报是**只做诊断**：除非明确写了可改，不改生产源码，不改默认配置，不为让数据好看而放宽限制（不具体化前态、不关 PMP/misaligned、不改 Sail 标准行为）。
## 规矩
中文；实验走 scheduler 或本机 `-T 32`、预算由小到大（30 秒/1–2 分钟起，够判断即停）；本机另有其他任务，不要碰别人的进程和文件；不留脱离会话的进程，长任务在本回合内等结果；不 push、不动 T2（fuzz*）；git 只在自己的 `.worktree/` 分支；报告写绝对路径 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节（写前重读、局部编辑），原始数据放 `raw/<名字>-20261121/`；汇报先结论后例子，白话。每个现象的结论格式：现象 → 直接原因 → 根因 → 证据 → 建议的修法（不实施）。

## 要查清的现象（逐条给根因）
1. `sys/mem.sail:181–182`（按 PMP/PMA 结果是否 `None` 分派访存后继）的已返回 Z3 check 计数 162/18 → 1,062/1,281，累计 44,945/44,436 秒，STORE 最慢 420.48 秒。问：这些查询里的公式具体是什么（节点数、含哪些 PMP 项、地址符号、模型函数展开）？慢在**构造/重放约束**还是 **Z3 搜索**？用 raw.log 中该行的 SLOW_SMT 诊断，抽 3–5 个最慢查询导出公式（isarch 已有的 dump 能力，见 `result.md` 里 62de535c 的有界查询导出），做离线分解：同公式在新 Z3 solver 上冷启动耗时、各 PMP 项条件贡献、是否存在可结构性证明的平凡情形（例如两臂守卫互斥由 PMP 项编码直接决定）。
2. 逐路径到限（`Timeout(Timeout)`）179/202 条：`pmpCheck:130` 25/43、`phys_access_check:9` 27/42。问：路径预算（`--timeout 1200s`）是被**少数单次大查询**耗尽，还是被**大量小查询累积**，或是被**非求解执行**耗尽？按路径统计求解时间占比、查询数、最大单查询。给出每类的代表路径。
3. `phys_access_check@15`/`@9`、`translationMode@56` 含嵌套 `solver_unknown`（621/743 根；含嵌套 1,199/1,442）：Unknown 的底层原因（Z3 reason_unknown：timeout/resource/incomplete/…）分布，对应的是哪个预算（区域内可选预算、分支可行性、布尔证明），为什么这些位置而不是别处。
## 交付
章节"smt-long3 查因 A"：每条现象的因果链与证据；一张"耗时去向"表（构造 vs 求解 vs 其他）；按收益排序的修法建议（对应 merge-principle-audit.md 条目）。
