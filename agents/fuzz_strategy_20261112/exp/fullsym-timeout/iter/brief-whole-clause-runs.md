# 整条 clause 运行：延迟 Z3 作用域候选下，PMP 通过后整条 clause 下一个卡在哪里、占多少时间

## 目标（所有实验围绕它）
前态全符号下 LOAD、STORE 各自 ≤2h 无 error/panic/未完成路径地产出完整 DAG。上一轮只量了 pmpCheck 循环（result.md「延迟 Z3 作用域」）：2 分钟内完成 64 轮目标提交。现在要回答：**PMP 通过之后，整条 clause 下一个卡住的地方是哪里，占总耗时多少。** 只回答这一件事，不预先猜、不改源码。

## 受测程序
冻结二进制 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/lazy-z3-scope-20261117/inputs/isarch-lazy-scope`（isla 分支 fix/fullsym-lazy-z3-scope-20261117@96549e16 的候选构建；若该二进制与 96549e16 不一致，以报告说明为准），环境开关与上一轮 2 分钟档相同：defer、见证快路、`ISLA_REGION_LAZY_Z3_SCOPE=1`、成本探针 `ISLA_PROBE_ROUND_COST=1`、`ISLA_PROBE_QUERY_TIMINGS=1`。完整 IR 与基础配置 `raw/merge-iterate-20261116/inputs/current.toml` 沿用上一轮，PMP/非对齐/字段域不改。T32，`nodes:["public-4090server"]`，不指定 preston，不加 --smt-timeout（用户要求按需启用）。

## 两条线（用户 2026-11-17 定）
我们暂判 **LOAD 较简单、STORE 较复杂**（依据：此前基线终态吞吐 LOAD 约 48/分钟、STORE 约 32/分钟；这只是粗判，请在报告里用数据确认或修正，若相反则对调）。

### 复杂的一条（暂定 STORE）：直接跑 2 小时
- 程序限时 7200 秒；scheduler 外限 = 程序限时 + 收尾缓冲（建议 7500 秒，不超过 2 小时 10 分钟）。
- 打开所有数据/调试输出：成本探针、查询计时、区域进度、内存分账、路径缓存写出（`--path-cache-write`，格式 both，沿用原任务写法）、终态/超时/预算失败的分类统计；日志要能事后回答"最远轮号、完整 64 轮提交次数、提交后每次真实查询的位置与耗时、预算失败位置（pt_walk@…、get_X、split_misaligned 等）与计数、RSS 曲线"。
- 数据够判断就提前取消，不等满；不中途升/降档。

### 简单的一条（暂定 LOAD）：10 分钟 → 30 分钟 → 60 分钟逐级放宽
- 每档先看数据，够回答问题就停；不够再放宽到下一档。程序限时 10/30/60 分钟，外限各多 5 分钟收尾。
- 每档同样打开全部数据输出。

## 每档报告必须回答
1. 最远轮号、64 轮目标提交次数；整 clause 是否出现完整结束的根尝试（完整 clause 路径/终态数）。
2. 耗时分账：区域内展开、出口检查/提交、提交后下游真实查询（按调用位置分）、预算失败、其余；各占墙钟比例。
3. 预算失败/必需查询被拒的位置排名（Sail 函数名与 `sail-riscv/model` 源码行号，不要只给 IR 偏移）及占比。
4. RSS 峰值与增长趋势，是否触及保护。
5. 结论：下一个最大瓶颈是什么；与此前"提交后下游查询 22–26 秒、pt_walk@157/@210/@226 预算失败、get_X/split_misaligned 必需查询被拒"是否一致。

## 规则
- 只读运行：不改源码、配置、模型，不提交 git，不 push；只新建/追加报告与原始数据。
- 实验只在一台机器跑一次；长任务走 scheduler，在本回合内轮询 scheduler 状态直到结果出来、写完报告后才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限。
- 共享 daemon 必须带 `--continue-on-timeout --continue-on-error`，提交前确认输入齐全；删目录前确认队列未引用。
- 与 `brief-lazy-pmp2-judge.md` 的任务并行时不要抢同一个 4090 的核；由 scheduler 调度即可。
- 报告追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「整条 clause 运行」，原始数据放 raw/whole-clause-20261117/；中文，先结论后证据，写清未验证项。
- 停止判据：RSS 撑爆、节点失联、单步 30 分钟无进展。
- 术语：fuzzing 语境写 corpus / corpus entry。
