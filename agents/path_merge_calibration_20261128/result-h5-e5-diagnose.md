# H5 长跑超时与 E5 长跑断言拒绝诊断

基点为 `isla@a2cecf68`，工作树分支为 `probe/h5-e5-diag-20261128`。两例均由 **`defer_exit_check` 单独复现**，覆盖 B64／B129、recursive／flat。H5 从第 4 次候选后跳开始已不可达，长跑仍推演了 495–497 次。E5 的前缀和守卫在两种认证方式下一致，差异出在 `w <= 64` 的布尔证明被延后，执行器在推演臂中遇到符号操作数便立即拒绝合并。 [60 秒消融矩阵](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/matrix-60/results.json) · [H5 回边计数](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-endpoints.csv) · [E5 证明重放](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-replays-final.json)

## 1. H5 回边条件与有限域

按执行器的实际 PC 计数，`prop@154` 检查 `finished`，假侧在 `155 → 22` 后跳。第 1 次后跳发生在第 1 次写之后。Sail 的 `n` 由 `low` 决定，`00 → 1`，`10 → 2`，`01/11 → 4`。因此最多写 4 次，最多发生 3 次可达后跳。探针记录的简化形式如下，其中 `I` 是循环索引，`F` 是 `finished`，`j` 从 1 开始。 [H5 Sail](../../.worktree/isla-h5-e5-diag-20261128/test/path-merge/scenarios/H5-split-store-loop.sail#L24) · [编译 IR](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/H5-split-store-loop/model.ir#L228)

```text
I₀ = 0，F₀ = false
Pⱼ = (Iⱼ₋₁ == n - 1)
Iⱼ = ite(Pⱼ, Iⱼ₋₁, Iⱼ₋₁ + 1)
Fⱼ = ite(Pⱼ, true, Fⱼ₋₁)
第 j 次后跳保留此前守卫，并加入 ¬Fⱼ
countⱼ = j mod 8
```

首轮的 `i` 为带守卫的具体值 `0/1`，随后为 64 位符号值。`count` 每轮都是具体 3 位值，第 8 次回到 0。B64 长跑 recursive 的 `finished` 符号依次为 53、115、177、239、301、363，原始日志逐回边保留编号与定义。下表的有限域和区间在后跳臂守卫已进入当前前缀之后读取。`off` 是本轮使用的入轮索引。 [B64 长跑 recursive 探针日志](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/H5-split-store-loop/B64-long/recursive.stderr) · [有限域实现](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/finite_domain.rs#L619)

| 候选后跳 | Z3 重放可达输入（十进制） | `prefix.bounds(i)` | `compute_finite_domain(i)` | `structural_int_bounds(i)` |
| --- | --- | --- | --- | --- |
| 1 | 1、2、3 | `i` 为带守卫的具体值 | `i` 为带守卫的具体值 | 同左 |
| 2 | 1、3 | `None` | `Bounded([2])` | [0, 2] |
| 3 | 1、3 | `None` | `Bounded([3])` | [0, 3] |
| 4 | 空 | `None` | `Known([])` | [0, 4] |
| 5–10、20、30、40 | 第 5–8 次重放均为空 | `None` | `Known([])` | [0, j] |

第 4 次起，抽样的 `off` 也返回 `prefix.bounds=None`、`compute_finite_domain=Known([])`，其结构区间为 `[0, j-1]`。因此带守卫的完整有限域能判死，直接取界和结构区间仍给不出空域。八个延后运行的第 1–8 次快照共重放 64 次，每次还逐一核对四种输入。 [逐输入重放](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-replays.csv) · [第 4 次后跳 SMT-LIB2](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/H5-split-store-loop/B64-long/recursive-probe/h5-edge-4.smt2) · [直接取界](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/finite_domain.rs#L279) · [结构区间](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/no_smt.rs#L114)

## 2. H5 延后检查位置与开关消融

- `run_loop_inner` 在 `@154` 先用 `feasible` 检查 `Fⱼ` 和 `¬Fⱼ`。`check_sat_with_for_branch` 先尝试结构判定和有限域布尔判定；当延后且两层均未证伪时，只登记 `branch_feasibility` 计数并返回 `None`，`feasible` 将其当作潜在可行。这里的有限域布尔入口解析到顶层 `Ite`，而 `comparison_subjects` 只遍历比较、否定、合取和析取，因而没有收集比较操作数，也没有调用上题针对 `i` 的域计算。探针记录延后状态下 `can_exit=true`、`can_reenter=true`。 [分支调用](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor.rs#L2748) · [可行性入口](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L295) · [延后分支判定](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/dedup.rs#L39) · [比较操作数收集](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/finite_domain.rs#L291) · [有限域布尔入口](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/finite_domain.rs#L478)
- `try_region` 启动延后作用域，同一循环的重访挂起交给 `execute_loop_region`。臂收尾调用的 `check_sat_for_arm` 在延后状态直接返回 `None`。启动作用域的外层须等区域返回成功，先由 `check_deferred_assertions_from` 查询冻结的 `前缀 ∧ 守卫 ∧ ¬安全条件` 的析取，再检查正常出口可行性。分支跳过只增加计数，区域没有为每条后跳登记待查查询。H5 一直在推进继续前沿，超时前未到达上述认证步骤。 `prop@154` 区域内的原生 SMT 查询始终为 0，入区前的首轮分支检查和独立重放采用各自口径。 [循环重访](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L749) · [进入延后作用域](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L889) · [臂收尾](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_engine.rs#L162) · [跳过臂检查](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/dedup.rs#L93) · [区域出口认证](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L959) · [义务收集与重放](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/deferred_assertions.rs#L435)
- 两个位宽和两种策略在 60 秒外限下均得到同一消融结论。单开 `defer_exit_check` 与长跑全开均超时，两组延后运行放宽到 120 秒仍超时。单开 `lazy_z3_scope`、`witness_eval`、`arm_error_leaf`，以及长跑仅关 `defer_exit_check`，均通过且交付 1 条。各配置的 off 均通过且交付 3 条。 [开关缺省](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/config/path_merge.rs#L198) · [60 秒结果](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/matrix-60/results.json) · [120 秒结果](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-progress-120/results.json)

## 3. H5 超时前回边、义务和前缀大小

120 秒探针测量从 `prop@154` 入区起统计到 `@155` 的候选后跳，最后一行是进程被外限停止前已写出的观测。缺省对照均只观察到 3 次后跳，第 3 次已有 33 次区域查询，义务为 0。延后组的每条后跳查询计数均为 0。 [终点数据](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-endpoints.csv) · [探针批次结果](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/results.json)

| 位向量 | 配置 | 策略 | 后跳 | 步数 | 义务 | 前缀合取步 | 缓冲事件 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| B64 | 单开延后 | recursive | 377 | 58,667 | 376 | 375 | 33,098 |
| B64 | 单开延后 | flat | 374 | 58,199 | 373 | 372 | 32,834 |
| B129 | 单开延后 | recursive | 374 | 58,199 | 373 | 372 | 32,834 |
| B129 | 单开延后 | flat | 377 | 58,667 | 376 | 375 | 33,098 |
| B64 | 长跑 | recursive | 495 | 77,075 | 494 | 493 | 43,482 |
| B64 | 长跑 | flat | 496 | 77,231 | 495 | 494 | 43,570 |
| B129 | 长跑 | recursive | 497 | 77,387 | 496 | 495 | 43,658 |
| B129 | 长跑 | flat | 496 | 77,231 | 495 | 494 | 43,570 |

延后组首条后跳为 1 步、0 义务、0 前缀合取步、0 缓冲事件，第二条为 167 步、1 义务、0 前缀合取步、98 缓冲事件。此后每条新增 156 步、1 义务、1 前缀合取步、88 缓冲事件。第 401 条后跳复核到历史报告的观测点，计 62,411 步、400 条义务、399 个前缀合取步、580,000 个事务定义表达式节点。事务定义节点计数包含整个缓冲区，前缀列只计冻结义务使用的前缀合取步。 [增量前缀计数位置](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/deferred_assertions.rs#L319) · [事务定义统计](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt/deferred_assertions.rs#L389) · [历史报告](result-deferred-prefix.md)

下面列出 B64 长跑 recursive 的十次采样曲线。全部运行的曲线和逐回边数据另附。 [每十次采样](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-curve-every-10.csv) · [逐回边数据](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-curve-all.csv)

| 回边 | 区域步数 | 区域SMT查询 | 义务 | 前缀合取步 | 事务缓冲事件 | 事务定义表达式节点 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 10 | 1,415 | 0 | 9 | 8 | 802 | 2,493 |
| 20 | 2,975 | 0 | 19 | 18 | 1,682 | 5,833 |
| 30 | 4,535 | 0 | 29 | 28 | 2,562 | 9,773 |
| 40 | 6,095 | 0 | 39 | 38 | 3,442 | 14,313 |
| 50 | 7,655 | 0 | 49 | 48 | 4,322 | 19,453 |
| 60 | 9,215 | 0 | 59 | 58 | 5,202 | 25,193 |
| 70 | 10,775 | 0 | 69 | 68 | 6,082 | 31,533 |
| 80 | 12,335 | 0 | 79 | 78 | 6,962 | 38,473 |
| 90 | 13,895 | 0 | 89 | 88 | 7,842 | 46,013 |
| 100 | 15,455 | 0 | 99 | 98 | 8,722 | 54,153 |
| 110 | 17,015 | 0 | 109 | 108 | 9,602 | 62,893 |
| 120 | 18,575 | 0 | 119 | 118 | 10,482 | 72,233 |
| 130 | 20,135 | 0 | 129 | 128 | 11,362 | 82,173 |
| 140 | 21,695 | 0 | 139 | 138 | 12,242 | 92,713 |
| 150 | 23,255 | 0 | 149 | 148 | 13,122 | 103,853 |
| 160 | 24,815 | 0 | 159 | 158 | 14,002 | 115,593 |
| 170 | 26,375 | 0 | 169 | 168 | 14,882 | 127,933 |
| 180 | 27,935 | 0 | 179 | 178 | 15,762 | 140,873 |
| 190 | 29,495 | 0 | 189 | 188 | 16,642 | 154,413 |
| 200 | 31,055 | 0 | 199 | 198 | 17,522 | 168,553 |
| 210 | 32,615 | 0 | 209 | 208 | 18,402 | 183,293 |
| 220 | 34,175 | 0 | 219 | 218 | 19,282 | 198,633 |
| 230 | 35,735 | 0 | 229 | 228 | 20,162 | 214,573 |
| 240 | 37,295 | 0 | 239 | 238 | 21,042 | 231,113 |
| 250 | 38,855 | 0 | 249 | 248 | 21,922 | 248,253 |
| 260 | 40,415 | 0 | 259 | 258 | 22,802 | 265,993 |
| 270 | 41,975 | 0 | 269 | 268 | 23,682 | 284,333 |
| 280 | 43,535 | 0 | 279 | 278 | 24,562 | 303,273 |
| 290 | 45,095 | 0 | 289 | 288 | 25,442 | 322,813 |
| 300 | 46,655 | 0 | 299 | 298 | 26,322 | 342,953 |
| 310 | 48,215 | 0 | 309 | 308 | 27,202 | 363,693 |
| 320 | 49,775 | 0 | 319 | 318 | 28,082 | 385,033 |
| 330 | 51,335 | 0 | 329 | 328 | 28,962 | 406,973 |
| 340 | 52,895 | 0 | 339 | 338 | 29,842 | 429,513 |
| 350 | 54,455 | 0 | 349 | 348 | 30,722 | 452,653 |
| 360 | 56,015 | 0 | 359 | 358 | 31,602 | 476,393 |
| 370 | 57,575 | 0 | 369 | 368 | 32,482 | 500,733 |
| 380 | 59,135 | 0 | 379 | 378 | 33,362 | 525,673 |
| 390 | 60,695 | 0 | 389 | 388 | 34,242 | 551,213 |
| 400 | 62,255 | 0 | 399 | 398 | 35,122 | 577,353 |
| 410 | 63,815 | 0 | 409 | 408 | 36,002 | 604,093 |
| 420 | 65,375 | 0 | 419 | 418 | 36,882 | 631,433 |
| 430 | 66,935 | 0 | 429 | 428 | 37,762 | 659,373 |
| 440 | 68,495 | 0 | 439 | 438 | 38,642 | 687,913 |
| 450 | 70,055 | 0 | 449 | 448 | 39,522 | 717,053 |
| 460 | 71,615 | 0 | 459 | 458 | 40,402 | 746,793 |
| 470 | 73,175 | 0 | 469 | 468 | 41,282 | 777,133 |
| 480 | 74,735 | 0 | 479 | 478 | 42,162 | 808,073 |
| 490 | 76,295 | 0 | 489 | 488 | 43,042 | 839,613 |
| 495 | 77,075 | 0 | 494 | 493 | 43,482 | 855,608 |

## 4. E5 断言、证明和拒绝位置

- 根入口 `translate@17` 对 `m[2] == 1` 走 Bare 早返回。推演到比较 `@54` 和断言 `@56` 的是 `m[2] == 0` 臂。断言为 `w <= length(addr)`，其中 `addr = 0x0000004000000000`，位宽恒为 64。符号输入 `m` 为 3 位，`w = mode_width(m[1:0])`，按低两位取 32、39、48、57。实际 SMT 表达式是 `bvsle(v15, 64₁₂₈)`，`v15` 是 `w` 符号扩展到 128 位后的值。 [E5 Sail](../../.worktree/isla-h5-e5-diag-20261128/test/path-merge/scenarios/E5-translate-result.sail#L14) · [编译 IR](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-probe-final/E5-translate-result/model.ir#L223) · [比较的 SMT-LIB2](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-probe-final/E5-translate-result/B64-defer_exit_check/recursive-probe/e5-negated-assertion.smt2)
- 即时模式下，`lteq_int` 通过 `try_concretize_bool_exp` 查否定式，实测结果为 `Unsat`，所以 `@56` 收到 `Bool(true)`。两种模式导出的前缀和目标在 16 组取样中逐字节一致。断言点活跃守卫都是 `Not(v2)`，缓冲断言为空，映射定义已经限制了全部四个取值。独立 Z3 重放得到「前缀 `sat`、加入断言否定式 `unsat`」，移除 Bare 守卫后仍为 `unsat`。因此即时证明可以仅靠映射定义，延后模式仍保有同一份定义和进臂守卫。 [有符号比较原语](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/primop.rs#L669) · [布尔具体化](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/primop.rs#L145) · [逐组重放与哈希](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-replays-final.json)
- 延后模式下，`check_sat_with_strategy` 对 `BooleanProof` 返回 `Unproven(DeferredQuery)`，`try_concretize_bool_exp` 保留比较结果为符号 `v16`。property 默认使用悲观断言，`run_loop_inner` 在区域内遇到这个符号操作数，调用悲观断言原语之前就在 `@56` 返回 `SymbolicAssertion`。详细日志把 `translate@17` 根标记为 `arm_execution` 拒绝，义务数为 0。根事务回滚，普通分叉回放交付 5 条正常路径。 [布尔证明延后位置](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/smt.rs#L4066) · [property 断言模式](../../.worktree/isla-h5-e5-diag-20261128/src/property.rs#L86) · [执行器提前拒绝](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor.rs#L3142) · [根事务回滚](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L1054) · [普通分叉回放](../../.worktree/isla-h5-e5-diag-20261128/isla-lib/src/executor/region_merge.rs#L1188) · [带探针的拒绝日志](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-probe-final/E5-translate-result/B64-defer_exit_check/recursive.stderr)

## 5. E5 开关消融

试验在运行器生成配置时取消 E5 原有的 `defer_exit_check=false` 局部覆盖，保留原始 Sail 与 IR。B64、B129 的 recursive／flat 结果一致。长跑保留原场景覆盖和仅关闭此项的对照都通过。延后组完成了性质检查，按照关闭合并的基线核对逐输入观测也一致，场景失败项为路径数 5 对目标 1。所有配置 off 均通过且交付 5 条。 [E5 原场景覆盖](../../.worktree/isla-h5-e5-diag-20261128/test/path-merge/scenarios/E5-translate-result.sail#L7) · [60 秒消融矩阵](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/matrix-60/results.json) · [原运行器对照](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-runner-original/results.json)

| 配置 | H5 recursive／flat | E5 recursive／flat |
| --- | --- | --- |
| 缺省 | 通过，1 条 | 通过，1 条 |
| 仅 `defer_exit_check` | 60 秒及 120 秒超时 | `SymbolicAssertion`，5 条 |
| 仅 `lazy_z3_scope` | 通过，1 条 | 通过，1 条 |
| 仅 `witness_eval` | 通过，1 条 | 通过，1 条 |
| 仅 `arm_error_leaf` | 通过，1 条 | 通过，1 条 |
| 长跑，允许延后出口检查 | 60 秒及 120 秒超时 | `SymbolicAssertion`，5 条 |
| 长跑，仅关闭 `defer_exit_check` | 通过，1 条 | 通过，1 条 |

## 原始数据与复核

- 无探针 debug 构建用于消融和 120 秒超时复测，复测开启原有进度日志。原有日志每个区域最多留 512 个后跳点，用临时探针另跑 120 秒取得逐回边计数、实际索引域和快照。探针另有日志与导出成本，表中墙钟和终点属于各自测量运行。首轮 H5 探针把一条转换错认成复制指令而中止，修正观测点后重跑，表中采用重跑结果。 [构建日志](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/build-baseline.log) · [无探针 120 秒结果](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-progress-120/results.json) · [H5 探针日志目录](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/h5-probe-120/H5-split-store-loop/) · [E5 探针日志目录](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/e5-probe-final/E5-translate-result/)
- 运行复用第 0 阶段的 Sail 编译、property 调用、观测和形状校验。运行器为外限退出保留 stdout、stderr、配置、命令和墙钟耗时。单次先设 60 秒，再以 120 秒复核 H5。每条 property 命令使用 `-T 2`。编译使用 `-j 12`，按本机负载分批并行。Sail 为 0.20.1，Z3 构建为 `d6c9b4fbb`。临时目录使用 `/data1/baiyifan/tmp-codex`，构建使用本工作树 `target`、`CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1`，debug 构建关闭调试信息以减小产物。 [消融运行器](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/run-matrix.py) · [H5 汇总与重放](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/summarize-h5.py) · [E5 重放](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/replay-e5.py) · [二进制与探针补丁哈希](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/provenance.sha256)
- 无探针消融矩阵有 96 条记录，26 组三策略均完成了逐输入观测及 recursive／flat 守卫分组的交叉核对。路径合并运行器的 10 项单元测试与 `cargo fmt --check` 已通过。临时探针已从源码撤下，基点与已跟踪文件保持原状。探针补丁和二进制随本工作树原始数据保留。 [运行器单元测试](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/runner-tests.log) · [探针补丁](../../.worktree/isla-h5-e5-diag-20261128/artifacts/h5-e5/probe.patch)
