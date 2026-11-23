# 简报：审查为什么 pmpCheck 一类循环在时间预算内符号执行不完（只读审查，写报告）

## 你的角色与范围
审查 `isla/` 主工作树（分支 `isarch`）里符号执行与 path merge 的代码，找出"`pmpCheck` 的 64 项循环在 2 小时预算里一直执行不完"的**根因**，并判断它是实现问题还是设计问题。不改源码、不跑 cargo/isarch/scheduler；只新建报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-pmp.md`（沙箱拒绝建文件时，把完整报告放在最终消息里）。

## 已有事实（须对照当前源码核实，不要只信）
读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-roots.md`、`result-pmp-loop.md`、`result-parallelism.md`、`result-full1h-attr.md`、`result-engine-profile.md`、`result-translate-cache.md`、`result-partial-commit.md`、`result-arms-as-tasks.md`。要点：
- 全符号前态下，LOAD/STORE 整场 2 小时（Isla `75390184`，`-T 64`）里所有长根（STORE 4 个、LOAD 7 个）都是 `translateAddrWithPBMT@13`（`sys/vmem.sail:388` 的 `if mode == Bare`），分页一侧进入 `pt_walk` 再进入 `pmpCheck`（`sail-riscv/model/sys/pmp_control.sail` 第 118 行起的 64 项 `foreach`，冻结模型 `2edce019`）。
- 每个根保留 26–30 个在途区域，区域深度最高 32，事务深度最高 62；完成区域速率从 11.6/s 降到 1.7/s，STORE 在 2700 秒后降到 0；每根每秒仅推进 1–4 个控制步，每步 85–125 ms；RSS 每个在途区域约 0.8–1 GiB，LOAD 4500 秒时 101 GiB。
- 日志持续出现 `loop_iteration_fold`（滚动收敛，`logical_frontiers=2`，提交 `1ea3b6e1`），但 `returned_records`/`continuation_records` 仍涨到几十万；`prefix_compact`（默认关）能把记录压到数百条，但区域/事务深度不降、内存只降约 10%、完整 DAG 仍未出。
- 其他事实：线程利用率低（64 线程只有 4–14 个在干活）；`split_misaligned` 产生大量小翻译（`simplify`/`translate_exp` 占 CPU 大头，`split_misaligned@pc=11` 占 99% 的 `other` 翻译）；翻译缓存无命中；`pmpCheck` 在 PMP 全符号配置下每项的匹配/权限判断都带符号分支。
- 观察：Bare 分支与分页分支在 `translateAddrWithPBMT` 汇合后，分页一侧的区域嵌套了 `pt_walk`（页表级数）→ `pmpCheck`（64 项循环）→ 每项内的 `pmpMatchAddr`/权限判断，路径乘积来自这些符号分支。

## 请回答
1. **增长机制**：对 `pmpCheck` 的 64 项 foreach，逐轮发生了什么？每轮新增了哪些分叉/区域/事务层/记录？为什么"滚动收敛"后深度仍不降？到底是哪个数据结构的哪个字段随轮数无界增长（给文件:行号），这是实现疏漏还是当前区域模型（"区域"= 单入口多臂 + 汇合时 ITE 合并）决定的？
2. **汇合点问题**：这个循环每一轮的"退出/继续"该怎么理想地合并？理想做法下，64 轮之后应该只剩 O(轮数) 大小的状态还是 O(2^轮数)？当前实现落在哪一类？若是指数/超线性，指出破坏线性的具体合并步骤（例如某个状态量每轮在 ITE 里被复制、守卫累积、已完成轮的前缀记录被带入下一轮等）。
3. **与 pt_walk、split_misaligned 的乘积**：外层 `translateAddrWithPBMT` 两臂、`pt_walk` 多级、`pmpCheck` 64 项、`split_misaligned` 多次小访存——它们是相乘还是相加？当前哪一层没有把下一层的结果收成"一个带 ITE 的值"而是继续让路径分裂？
4. **是否设计问题**：判断此类"每轮产生符号分支的有界循环 + 嵌套在多臂区域内"的负载在现设计下**能否**在合理时间内完成。如果不能，指出必须改的设计点（例如：循环体按"摘要"整体合并、对只读循环做"累积 ITE 折叠"、区域记录/事务层随轮数常量化、守卫简化、对 `pmpCheck` 这类"遍历表项找第一个匹配"的结构用有序守卫合并而非 per-entry 区域嵌套），并给出最小可验证原型的做法与预期复杂度。
5. **内存**：每在途区域 0.8–1 GiB 的主要构成是什么（Z3 Context/Solver、事务事件、帧记录、事件缓冲）？哪个可以共享或延迟创建？
6. **两三个最值得先做的修改**，按「预期收益/风险/工作量」排序，并写明验证方法（用哪个探针、看哪个指标）。

## 规则
中文；先结论后例子；每条结论带文件:行号并结合已有数据核实；热点文件：`isla-lib/src/executor/region_merge.rs`、`region_engine.rs`、`merge_history.rs`、`merge_record.rs`、`frame.rs`、`isla-lib/src/executor/loop*.rs`、`smt/transaction.rs`、`smt/query.rs`、`executor/symbolic_length.rs`、`executor/stats/merge_diagnostics.rs`；不算哈希；不产生二级子代理；30 分钟无进展停下写明卡点。
