# 简报 P-F：循环逐轮合并覆盖更多形状 ＋ 已完成轮次历史真正释放

## 背景（必读）
- result-review-pmp.md（第 14、15、34、76、77 行及“设计判断”）、result-review-capability.md（C 节第 32–38 行、第 94、116 行）。读它们并核对当前源码，不凭旧结论。
- 现状：`execute_loop_region`（isla/isla-lib/src/executor/region_merge.rs 约 507、587、1947–2008 行）的滚动折叠（`loop_iteration_fold`）只接受：Adaptive、无相关采样限制、汇合在 End 或函数出口、当前只有一层工作项、首臂单一存活 End、事务内无内存写。`prefix_compact`（默认关，`MergeHistory::replace_suffix_with_root`，merge_history.rs）只覆盖“只读、单继续脊柱、无寄存器写”的形状，且与“允许寄存器写的滚动”冲突，会让可滚动形状退出快路。已完成轮次的逻辑臂、`exit_ids`、记录载荷、事务事件仍随轮数增长（pmpCheck 为 Θ(N²) 记录）。
- 注意：不得加步数/嵌套/片段/域大小限制；panic 策略不变；不得改 Sail 模型。

## 目标
1. 把“可折叠”与“可压记录”两个判定拆开：二者各自独立判定，互不抑制。
2. 扩大可折叠形状：分别支持（每项一个小步，各带红测试）：(a) 退出极性反转；(b) 循环体内一处嵌套分叉；(c) 寄存器写；(d) 版本化 RAM 写（保留写入顺序与事件）；先复用现有逻辑，遇到无法表示的形状回退原执行器，不报错不丢路径。
3. 已完成轮次历史有界释放：压缩后的历史直接引用原入口前缀（先验证两者前缀确为同一批记录和父臂元数据），非空 `Range` 不再保活旧树；逻辑臂与 `exit_ids` 对已淘汰轮次回收。判断依据是“活前沿仍引用什么”，可观察事件必须完整保留。
4. 新开关一律在 `PathMergeConfig`（TOML/CLI，不用环境变量），先默认关，验证后与 `prefix_compact` 一起评估是否默认开（合并优先原则）。

## 做法
- 新分支 `perf/loop-shapes-20261123`，工作树 `.worktree/isla-loop-shapes-20261123`，基于 isla `isarch` 当前 HEAD。TDD：先红测试。夹具取现有 pmpCheck 扫描夹具 N=4、16，对照合并关/开、`prefix_compact` 关/开，比较返回/RAM/事件关系（用 `equivalent_paths`）；逐轮记录前沿数、存活记录槽、读载荷、`exit_ids`、逻辑臂数、事务深度、事件数。
- 验证：定向测试 + `cargo fmt` + release 构建；内存对照用 jemalloc 或 RSS；LOAD 探针只在 P-F 小夹具收益明确后才跑 600 秒（scheduler，public-Super-Server，`-T 64`，RSS 64 GiB），当前有 1800 秒探针在占用，先不抢。
- 与并行的 P-G 分工：P-G 只改 region_merge/parallel_arms.rs 和 region_arm.rs 的并行部分；你只改 merge_history.rs、loop 折叠、dependencies.rs、frame 中历史相关部分。若必须改 region_merge.rs，保持最小改动并在报告里列出行号。

## 规矩
中文；输出放数据盘；不留脱离进程（长任务交 scheduler 并在回合内等结果）；不自己 commit，改动留工作树；回合内不要中途结束；结果写工作树内 `result-loop-shapes.md`，先结论后例子；单步 30 分钟无进展停下并写明。
