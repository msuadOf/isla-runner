# 简报：long11 B-retry 到限路径重新归因（只读）

## 目标

NA4 前态约束之后（NA4 检查已从 7,696.8 秒降到 1.8 秒），B-retry 仍有 82 条最终逐路径到限。重新归因，回答：**这 82 条现在的时间花在哪**，据此排序下一步优化：(1) 页表切片携带分页模式／层级边界；(2) PMP/PMA 重复查询去重；(3) 其他。写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-attr-long11.md`（中文，先结论后例子）。

## 技术路径（只读；不改源码、不跑 cargo／isarch、不提交 scheduler；仅新建上述报告）

1. 数据：`.worktree/isla-long11-20261121/artifacts/B-retry/{raw.log,summary.json,publication.tsv,progress.tsv,z3-observer.tsv}`。照 `limit-causes-paths.md` 的同样口径（`PATH_ACCOUNT timeout_final` 行，字段含 active_s、smt_s、smt_pct、max_check_site、max_check_s、pmp_calls、pmp_backedges、ir_steps、rolled_ir_steps 等）生成 B-retry 的逐路径分账，另存为 `limit-causes-paths-long11.md`（同目录，TSV 块）。
2. 与 long7／long8／long9 的同口径分账对比：82 条的活动时间构成（SMT 占比、解释器、合并、回滚 IR 步数占比）有何变化；最大单次 check 的 Sail 站点分布（vmem.sail:123:31、vmem_pte.sail:83:4、prelude.sail:93:21、pmp_control.sail:77:6、mem.sail:222 等）在 NA4 消除后变成什么。
3. 按"停点站点"和"最大 check 站点"各给 Top 站点表，并读对应 Sail 源码（`sail-riscv/model/`，冻结 `2edce019`）解释每个站点在做什么、为什么贵（符号边界切片？符号宽度？重复 PMP 扫描？）。
4. 结论要给出：82 条里各占多少属于 (1) 页表切片类、(2) PMP/PMA 重复查询类、(3) 其他；每类给 3 条代表路径的证据（raw_line）；对 (1)(2) 各给"最小可验证的优化点"（在 Isla 哪个函数/哪个文件、要携带或复用什么信息），只写意见，不实现。

## 硬性规则

中文；git 写操作由 Claude 做；不要为核对算哈希；不删除任何文件；不得留下脱离会话进程；单步 30 分钟无进展就停下并写明卡点。

## 汇报格式

报告开头先给结论（三类占比、最大收益的方向、依据），再给表和例子。
