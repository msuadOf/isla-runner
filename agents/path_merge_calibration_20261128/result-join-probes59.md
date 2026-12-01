# 汇合点探针和路径合并场景审计

## 结论

基于 `isarch 44d18864` 的全矩阵覆盖 190 个场景、2,280 格，结果为 **2,124 PASS、128 XFAIL、28 FAIL**。28 个硬失败与基线的场景、位宽、配置和模式逐格一致。运行器单测 57 项通过。变基前后判定和路径数逐格一致。 [逐格结果](../../output/join-probes59-20261201/results.json) · [基线对照](../../output/join-probes59-20261201/comparison.json)

189 个执行场景共登记 247 个探针，46 个场景有多个探针。有限域共有 1,961 行逐输入规格，全部穷举。`coi-independent-assertion` 按 Sail 的 `assume` 排除 255，并检查该输入不可达。`unbounded-symbolic-count` 单独核对不透明循环的静态报告。

`loop-local-table-proof` 恢复了四位表数据 × 一位段数的 32 个输入。第 `j` 个字节取表输入的第 `j` 位，最低位选择 `0x9000` 或 `0x9100`。循环分别读 2 或 4 个字节，读到 0 加 1，读到 1 加 3。32 行期望写明返回值、四笔初始化写以及随后每笔读的地址和数据。off 的 2 轮组按低两位分成 4 条，4 轮组按全部四位分成 16 条。合并模式的循环出口和调用方探针各执行一次，覆盖全部输入。该场景 12 格均通过。合并格附带四个各含一次普通断言扫描的反证窗口记录，供诊断使用。 [Sail 夹具](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-local-table-proof.sail) · [off 形状](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-local-table-proof.off.shape)

## 实现与判据

- property 接受多个 `--join-probe`。函数实际进入时生成仅供场景测试使用的执行迹事件。保存点回滚会撤销事件，后续分叉共享同一次调用的标识。交付迹保留事件守卫，处理执行器正常的合并与交付。 [executor.rs:3818](../../.worktree/isla-join-probes59-20261201/isla-lib/src/executor.rs#L3818) · [smt.rs:4019](../../.worktree/isla-join-probes59-20261201/isla-lib/src/smt.rs#L4019) · [paths.rs:486](../../.worktree/isla-join-probes59-20261201/src/property/paths.rs#L486)
- 探针统一使用完整输入列表，`["*"]` 表示全部可达输入。Z3 按路径守卫和事件守卫的合取判定各输入。运行器对同一次调用在各交付迹的输入取并集，再按多重集合对比各次调用的输入分组。漏掉或重复执行任一输入直接 FAIL。每个输入的执行次数正确时，只有分组差距可以登记。旧尾段字段按未知字段报错。 [run_scenarios.py:169](../../.worktree/isla-join-probes59-20261201/test/path-merge/run_scenarios.py#L169) · [run_scenarios.py:621](../../.worktree/isla-join-probes59-20261201/test/path-merge/run_scenarios.py#L621)
- 逐输入规格核对终态、返回值、指定寄存器后态、RAM 读写和抽象调用。缺省按多重集合核对事件，同一字节的写另按小端拆分后的次序核对。显式开启顺序的场景核对各输入的事件交错。内部拒绝、原生查询、符号判定和固化记录供诊断。 [run_scenarios.py:769](../../.worktree/isla-join-probes59-20261201/test/path-merge/run_scenarios.py#L769) · [测试说明](../../.worktree/isla-join-probes59-20261201/test/path-merge/README.md) · [能力指标](merge-everything/capability.md#2-能力要求与指标)

## 逐场景审计

探针列的两个数字是 off 和合并模式中调用输入集合的条数。完整输入集合、调用位置和逐输入期望可从场景链接查看。路径数只计正常完成，终态栏另列独立的异常、退出和断言失败输入。

| 场景 | 输入行 | 正常路径 off／合并 | 探针调用 off／合并 | 返回观测、后态、事件与终态输入 | 配置与能力 |
| --- | ---: | --- | --- | --- | --- |
| [`control/assert-leaf`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/assert-leaf.sail) | 2 | 1／1 | `write_result_value` 1／1 | `out_value`，—及初始化位 `out_value`，空事件，`assertion_failure` [[0]] | 独立断言导出 |
| [`control/bounded-loop-common-tail`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/bounded-loop-common-tail.sail) | 4 | 4／1 | `loop_tail` 4／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`control/caught-exception`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/caught-exception.sail) | 2 | 2／1 | `write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/comparison-guarded-merge`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/comparison-guarded-merge.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，空事件，正常 | 显式配置 |
| [`control/diamond`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/diamond.sail) | 2 | 2／1 | `probe_join_taken_arm` 1／1<br>`write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/early-return`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/early-return.sail) | 2 | 2／1 | `write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/implicit-else`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/implicit-else.sail) | 2 | 2／1 | `probe_join_taken_arm` 1／1<br>`write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/loop-early-store-return`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/loop-early-store-return.sail) | 4 | 3／1 | `write_result_value` 3／1<br>`probe_join_loop_fallthrough` 1／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`control/nested-diamond`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/nested-diamond.sail) | 4 | 4／1 | `probe_join_left` 2／1<br>`probe_join_right` 2／1<br>`write_result_value` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/one-inner`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/one-inner.sail) | 4 | 3／1 | `write_result_value` 3／1<br>`inner_result` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/pure-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/pure-call.sail) | 4 | 2／1 | `flip` 1／1<br>`write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/read-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/read-call.sail) | 4 | 2／1 | `getR` 1／1<br>`write_result_value` 2／1 | `out_value`，—，寄存器读，正常 | 通用 |
| [`control/three-match`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/three-match.sail) | 4 | 3／1 | `write_result_value` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/transparent-exception-wrapper`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/transparent-exception-wrapper.sail) | 4 | 3／1 | `probe_join_handler` 1／1<br>`check_result` 3／1<br>`probe_join_dispatch_return` 2／1 | `out_value`，`handled`，RAM 写，`uncaught_exception` [[3]] | 登记形状差距 |
| [`control/unequal-loops`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/unequal-loops.sail) | 2 | 2／1 | `left_step` 1／1<br>`right_step` 2／2<br>`write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`control/write-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/control/write-call.sail) | 2 | 2／1 | `put` 1／1<br>`probe_join_caller` 2／1 | `out_value`，`R`及初始化位 `R`，寄存器写、寄存器读，正常 | 通用 |
| [`global-state/callee-indirect-register-write`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/global-state/callee-indirect-register-write.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，`R`，寄存器写、寄存器读，正常 | 通用 |
| [`global-state/cycle-count-survives-fork`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/global-state/cycle-count-survives-fork.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，抽象调用，正常 | 保全事件顺序 |
| [`global-state/event-only-conditional-write`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/global-state/event-only-conditional-write.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`incompatible/coi-independent-assertion`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/coi-independent-assertion.sail) | 255 | 2／1 | `check_result` 2／1 | `out_value`，—，空事件，正常 | 显式配置、排除 [[255]] |
| [`incompatible/fewest-paths-equivalent-fragments`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/fewest-paths-equivalent-fragments.sail) | 8 | 4／1 | `probe_join_after_z` 2／2<br>`probe_join_after_w` 2／2<br>`encode_label` 4／2 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`incompatible/four-level-middle-incompatible`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/four-level-middle-incompatible.sail) | 16 | 5／2 | `probe_join_after_c` 2／1<br>`encode_label` 5／2 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`incompatible/no-over-merge-distinct-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/no-over-merge-distinct-labels.sail) | 8 | 4／3 | `probe_join_after_z` 2／2<br>`probe_join_after_w` 2／2<br>`label_bits` 4／3 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`incompatible/overlay-vector`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/overlay-vector.sail) | 8 | 2／1 | `pack_saved` 2／1 | `out_value`，`saved_bits`，空事件，正常 | 通用 |
| [`incompatible/prefix-kept-after-midregion-failure`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/prefix-kept-after-midregion-failure.sail) | 4 | 3／2 | `check_result` 3／2<br>`probe_join_inner` 2／1 | `out_value`，`prefix_value`，空事件，正常 | 显式配置 |
| [`incompatible/sequential-top-level-product`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/sequential-top-level-product.sail) | 4 | 4／2 | `encode_label` 4／2 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`incompatible/top-level-dead-string-split`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/top-level-dead-string-split.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`incompatible/two-level-inner-incompatible`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/incompatible/two-level-inner-incompatible.sail) | 4 | 3／2 | `encode_label` 3／2 | `out_value`，—，空事件，正常 | 关闭不同具体值合并 |
| [`join-grouping/five-fragments`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/five-fragments.sail) | 8 | 5／1 | `join_tail` 5／1 | `out_value`，`R`，RAM 写、寄存器写，正常 | 通用 |
| [`join-grouping/five-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/five-labels.sail) | 8 | 5／1 | `project_label` 5／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/five-leaves-ready-order`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/five-leaves-ready-order.sail) | 8 | 5／1 | `project_label` 5／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/four-fragments`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/four-fragments.sail) | 4 | 4／1 | `project_label` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/four-register-reads`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/four-register-reads.sail) | 8 | 4／1 | `project_label` 4／1 | `out_value`，—，寄存器读，正常 | 通用 |
| [`join-grouping/i64-bridge`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/i64-bridge.sail) | 8 | 3／1 | `project_integer` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/overlap`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/overlap.sail) | 4 | 4／1 | `project_label` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/union-bridge`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/union-bridge.sail) | 4 | 3／1 | `project_union` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`join-grouping/union-other-tree`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/join-grouping/union-other-tree.sail) | 4 | 3／1 | `project_union` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`loops/bounded-early-exit`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/bounded-early-exit.sail) | 8 | 4／1 | `finish_value` 4／1<br>`probe_join_loop_fallthrough` 1／1 | `out_value`，—，空事件，正常 | 通用 |
| [`loops/control-and-data`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/control-and-data.sail) | 8 | 6／1 | `finish_value` 6／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/decided-merge-condition`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/decided-merge-condition.sail) | 4 | 3／1 | `finish_value` 3／1 | `out_value`，`out_payload`，RAM 写、RAM 读，正常 | 通用 |
| [`loops/finite-recursion`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/finite-recursion.sail) | 4 | 4／1 | `finish_value` 4／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/fixed-loop-body-merge`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/fixed-loop-body-merge.sail) | 16 | 16／1 | `round_join` 30／4 | `out_value`，—，空事件，正常 | 通用 |
| [`loops/loop-local-table-proof`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-local-table-proof.sail) | 32 | 20／1 | `probe_join_after_loop` 20／1<br>`probe_join_caller` 20／1 | `out_value`，—，RAM 写、RAM 读，正常 | 显式配置、独立断言导出 |
| [`loops/loop-split-descending-first-read`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-split-descending-first-read.sail) | 2 | 2／1 | `read_table` 3／3<br>`probe_join_after_loop` 2／1<br>`probe_join_caller` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`loops/loop-split-shared-exit`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-split-shared-exit.sail) | 4 | 4／1 | `probe_join_loop_exit` 2／1<br>`finish_value` 4／1 | `out_value`，—，RAM 写、RAM 读，正常 | 登记形状差距 |
| [`loops/loop-split-shared-first-read`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/loop-split-shared-first-read.sail) | 2 | 2／1 | `read_table` 3／2<br>`probe_join_after_loop` 2／1<br>`probe_join_caller` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`loops/nested-inner-count`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/nested-inner-count.sail) | 4 | 4／1 | `finish_value` 4／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/prior-write-controls-exit`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/prior-write-controls-exit.sail) | 4 | 3／1 | `probe_join_loop_exit` 1／1<br>`finish_value` 3／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`loops/reassigned-loop-control`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/reassigned-loop-control.sail) | 2 | 2／1 | `finish_value` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/reused-control-and-exit-data`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/reused-control-and-exit-data.sail) | 2 | 2／1 | `write_final` 2／1<br>`write_middle` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/round-guard-no-growth`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/round-guard-no-growth.sail) | 16 | 5／1 | `finish_value` 5／1<br>`step` 4／4 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`loops/same-control-diff-data`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/same-control-diff-data.sail) | 4 | 4／1 | `write_twice` 4／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`loops/shared-flag-value-arms`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/shared-flag-value-arms.sail) | 8 | 8／1 | `probe_join_caller` 8／1 | `out_flags`，`out_test`，空事件，正常 | 通用 |
| [`loops/shifted-bounds-share-iterations`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/shifted-bounds-share-iterations.sail) | 4 | 4／1 | `probe_join_caller` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`loops/split-count-then-remerge`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/split-count-then-remerge.sail) | 4 | 3／1 | `probe_join_loop_exit` 3／1<br>`finish_value` 3／1 | `out_value`，—，RAM 写，正常 | 登记形状差距 |
| [`loops/unbounded-symbolic-count`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/unbounded-symbolic-count.sail) | 不透明循环 | 静态报告 | `spin` 第 11 行，依赖 `keep_going` | — | 静态判据 |
| [`loops/while-zero-repeat-first`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/loops/while-zero-repeat-first.sail) | 2 | 2／1 | `finish_value` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`merge-everything/assertion-with-normal-join`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/assertion-with-normal-join.sail) | 8 | 2／1 | `finish` 2／1 | `out_value`，`A`，寄存器写，`assertion_failure` [[0, 0]] | 通用 |
| [`merge-everything/bounded-loop-writes-ram-prefix`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/bounded-loop-writes-ram-prefix.sail) | 8 | 4／1 | `finish` 4／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-everything/caught-exception-at-caller`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/caught-exception-at-caller.sail) | 4 | 2／1 | `probe_join_handler` 1／1<br>`finish` 2／1 | `out_value`，`A`，寄存器写，正常 | 通用 |
| [`merge-everything/conditional-branch-announcement`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/conditional-branch-announcement.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，抽象调用，正常 | 通用 |
| [`merge-everything/early-return-guarded-reference-format`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/early-return-guarded-reference-format.sail) | 16 | 9／1 | `finish` 9／1 | `out_value`，`R`、`S`，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-everything/early-return-or-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/early-return-or-call.sail) | 4 | 2／1 | `finish` 2／1<br>`probe_join_fallthrough` 1／1 | `out_value`，`A`，寄存器写，正常 | 通用 |
| [`merge-everything/early-return-with-state`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/early-return-with-state.sail) | 4 | 2／1 | `finish` 2／1<br>`probe_join_fallthrough` 1／1 | `out_value`，`A`，寄存器写，正常 | 通用 |
| [`merge-everything/exit-with-normal-join`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/exit-with-normal-join.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，`A`，寄存器写，`exit` [[3]] | 登记形状差距 |
| [`merge-everything/format-merged-symbolic-bits`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/format-merged-symbolic-bits.sail) | 8 | 2／1 | `finish` 2／1 | `out_value`，`formatted_match`，空事件，正常 | 登记形状差距 |
| [`merge-everything/formatted-string-predicate`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/formatted-string-predicate.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/guarded-assertion-with-normal-join`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/guarded-assertion-with-normal-join.sail) | 8 | 2／1 | `finish` 2／1 | `out_value`，`A`，寄存器写，`assertion_failure` [[0, 0]] | 通用 |
| [`merge-everything/guarded-cycle-count-progress`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/guarded-cycle-count-progress.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，抽象调用，正常 | 通用 |
| [`merge-everything/guarded-register-reference-read`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/guarded-register-reference-read.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，`R`、`S`，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-everything/guarded-register-reference-write`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/guarded-register-reference-write.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，`R`、`S`，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-everything/indirect-write-in-callee`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/indirect-write-in-callee.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，`R`，寄存器写、寄存器读，正常 | 通用 |
| [`merge-everything/inner-live-string-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/inner-live-string-labels.sail) | 4 | 3／1 | `probe_join_inner` 2／1<br>`finish` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/loop-first-set-return`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/loop-first-set-return.sail) | 16 | 5／1 | `finish` 5／1<br>`probe_join_loop_fallthrough` 1／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/nested-early-return`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/nested-early-return.sail) | 8 | 3／1 | `finish` 3／1<br>`probe_join_fallthrough` 2／1 | `out_value`，`A`，寄存器写，正常 | 通用 |
| [`merge-everything/nested-live-string-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/nested-live-string-labels.sail) | 16 | 5／1 | `probe_join_after_c` 2／1<br>`finish` 5／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/nonreturning-call-with-normal-join`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/nonreturning-call-with-normal-join.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，`A`，寄存器写，`exit` [[3]] | 登记形状差距 |
| [`merge-everything/opposite-register-write-order-strict`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/opposite-register-write-order-strict.sail) | 8 | 2／2 | `finish` 2／2 | `out_value`，`R`、`S`，寄存器写，正常 | 保全事件顺序 |
| [`merge-everything/opposite-register-write-order`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/opposite-register-write-order.sail) | 8 | 2／1 | `finish` 2／1 | `out_value`，`R`、`S`，寄存器写，正常 | 通用 |
| [`merge-everything/print-concatenated-symbolic-string`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/print-concatenated-symbolic-string.sail) | 256 | 1／1 | `finish` 1／1 | `out_value`，`formatted_match`，空事件，正常 | 登记形状差距 |
| [`merge-everything/reverse-string-mapping`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/reverse-string-mapping.sail) | 4 | 4／1 | `finish` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/scoped-register-reference-write`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/scoped-register-reference-write.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，`R`、`S`，寄存器写，正常 | 通用 |
| [`merge-everything/sequential-live-string-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/sequential-live-string-labels.sail) | 4 | 4／1 | `probe_join_first_choice` 2／1<br>`finish` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/six-branches-carry-state`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/six-branches-carry-state.sail) | 128 | 64／1 | `probe_join_after_bit_0` 2／1<br>`probe_join_after_bit_1` 4／1<br>`probe_join_after_bit_2` 8／1<br>`probe_join_after_bit_3` 16／1<br>`probe_join_after_bit_4` 32／1<br>`finish` 64／1 | `out_value`，`R`、`S`，寄存器写，正常 | 通用 |
| [`merge-everything/symbolic-read-width-high-byte`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/symbolic-read-width-high-byte.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-everything/three-live-string-labels`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/three-live-string-labels.sail) | 8 | 4／1 | `probe_join_after_z` 2／1<br>`probe_join_after_w` 2／1<br>`finish` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/union-guarded-payload-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/union-guarded-payload-width.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-everything/union-guarded-register-reference`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/union-guarded-register-reference.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，`R`、`S`，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-everything/zero-byte-store-preserves-ram`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-everything/zero-byte-store-preserves-ram.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-failures/arbitrary-exception-return-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/arbitrary-exception-return-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/arbitrary-exception-return`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/arbitrary-exception-return.sail) | 2 | 1／1 | `finish` 1／1 | `out_value`，—，空事件，`uncaught_exception` [[1]] | 通用 |
| [`merge-failures/branch-cycle-effect-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/branch-cycle-effect-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/branch-cycle-effect`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/branch-cycle-effect.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，抽象调用，正常 | 通用 |
| [`merge-failures/deferred-symbolic-format-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/deferred-symbolic-format-merges.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/deferred-symbolic-format`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/deferred-symbolic-format.sail) | 4 | 3／1 | `finish` 3／1<br>`probe_join_inner` 2／1 | `out_value`，—，空事件，正常 | 登记形状差距 |
| [`merge-failures/direct-exit-branch-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/direct-exit-branch-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/direct-exit-branch`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/direct-exit-branch.sail) | 2 | 1／1 | `finish` 1／1 | `out_value`，—，空事件，`exit` [[1]] | 通用 |
| [`merge-failures/distinct-register-references-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/distinct-register-references-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，寄存器写、寄存器读，正常 | 通用 |
| [`merge-failures/distinct-register-references`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/distinct-register-references.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-failures/exception-check-after-call-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/exception-check-after-call-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/exception-check-after-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/exception-check-after-call.sail) | 2 | 1／1 | `finish` 1／1 | `out_value`，—，空事件，`uncaught_exception` [[1]] | 通用 |
| [`merge-failures/exit-after-inner-join-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/exit-after-inner-join-merges.sail) | 4 | 3／1 | `finish` 3／1<br>`probe_join_inner` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/exit-after-inner-join`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/exit-after-inner-join.sail) | 4 | 1／1 | `finish` 1／1<br>`probe_join_inner` 2／1 | `out_value`，—，空事件，`exit` [[1, 0], [1, 1]] | 通用 |
| [`merge-failures/incomplete-format-domain-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/incomplete-format-domain-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/incomplete-format-domain`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/incomplete-format-domain.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，空事件，正常 | 登记形状差距 |
| [`merge-failures/indirect-register-write-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/indirect-register-write-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，`R`，寄存器写、寄存器读，正常 | 通用 |
| [`merge-failures/indirect-register-write`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/indirect-register-write.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，`R`，寄存器写、寄存器读，正常 | 通用 |
| [`merge-failures/live-undefined-value-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/live-undefined-value-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/live-undefined-value`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/live-undefined-value.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/nonreturning-call-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/nonreturning-call-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/nonreturning-call`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/nonreturning-call.sail) | 2 | 1／1 | `finish` 1／1 | `out_value`，—，空事件，`exit` [[1]] | 通用 |
| [`merge-failures/symbolic-assertion-in-arm-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-assertion-in-arm-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/symbolic-assertion-in-arm`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-assertion-in-arm.sail) | 4 | 1／1 | `finish` 1／1 | `out_value`，—，空事件，`assertion_failure` [[1, 0], [1, 1]] | 通用 |
| [`merge-failures/symbolic-read-address-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-read-address-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-failures/symbolic-read-address`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-read-address.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-failures/symbolic-read-width-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-read-width-merges.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-failures/symbolic-read-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-read-width.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`merge-failures/symbolic-register-reference-index-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-register-reference-index-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，寄存器写、寄存器读，正常 | 通用 |
| [`merge-failures/symbolic-register-reference-index`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-register-reference-index.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-failures/symbolic-vector-index-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-vector-index-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/symbolic-vector-index`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-vector-index.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/symbolic-write-width-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-write-width-merges.sail) | 4 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`merge-failures/symbolic-write-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/symbolic-write-width.sail) | 4 | 3／1 | `finish` 3／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`merge-failures/union-payload-width-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/union-payload-width-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/union-payload-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/union-payload-width.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`merge-failures/union-register-reference-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/union-register-reference-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，寄存器写、寄存器读，正常 | 通用 |
| [`merge-failures/union-register-reference`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/union-register-reference.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，寄存器写、寄存器读，正常 | 登记形状差距 |
| [`merge-failures/zero-byte-store-merges`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/zero-byte-store-merges.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`merge-failures/zero-byte-store`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/merge-failures/zero-byte-store.sail) | 2 | 2／1 | `finish` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`state-events/different-memory-events`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/different-memory-events.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`state-events/disjoint-writes`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/disjoint-writes.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，`R`、`S`及初始化位 `R`、`S`，寄存器写，正常 | 通用 |
| [`state-events/guarded-vector-read-assertion`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/guarded-vector-read-assertion.sail) | 16 | 8／1 | `probe_join_caller` 8／1 | `out_value`，—，空事件，正常 | 显式配置、独立断言导出 |
| [`state-events/let-scope`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/let-scope.sail) | 4 | 2／1 | `write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`state-events/load-address`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/load-address.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 读，正常 | 通用 |
| [`state-events/load-conditional`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/load-conditional.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 读，正常 | 通用 |
| [`state-events/load-same`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/load-same.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 读，正常 | 通用 |
| [`state-events/local-reassign`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/local-reassign.sail) | 4 | 2／1 | `write_result_value` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`state-events/memory-order`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/memory-order.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`state-events/register-order`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/register-order.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，`R`、`S`及初始化位 `R`、`S`，寄存器写，正常 | 通用 |
| [`state-events/register-ram-order`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/register-ram-order.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 写、RAM 读、寄存器读，正常 | 保全事件顺序 |
| [`state-events/register-read`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/register-read.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，寄存器读，正常 | 通用 |
| [`state-events/same-register-diff-value`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/same-register-diff-value.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，`X`及初始化位 `X`，寄存器写、寄存器读，正常 | 通用 |
| [`state-events/shared-fault`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/shared-fault.sail) | 8 | 4／1 | `write_result_value` 4／1 | `out_value`，`dev_time`、`fault_address`，RAM 写，正常 | 通用 |
| [`state-events/store-address`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/store-address.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`state-events/store-same`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/store-same.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`state-events/symbolic-memory-read`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/symbolic-memory-read.sail) | 4 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，RAM 读，正常 | 通用 |
| [`state-events/unreachable-reset`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/state-events/unreachable-reset.sail) | 2 | 2／1 | `probe_join_caller` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`symbolic-width/device-access-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/device-access-width.sail) | 4 | 4／1 | `probe_join_caller` 4／1 | `out_value`，`device_state`，空事件，正常 | 通用 |
| [`symbolic-width/positive-width-common-tail`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/positive-width-common-tail.sail) | 2 | 2／1 | `width_tail` 2／1 | `out_value`，—，RAM 写、RAM 读，正常 | 通用 |
| [`symbolic-width/split-store-loop`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/split-store-loop.sail) | 4 | 3／1 | `finish_value` 3／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`symbolic-width/symbolic-read-size`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/symbolic-read-size.sail) | 512 | 2／1 | `finish_value` 2／1 | `out_value`，—，RAM 读，正常 | 通用 |
| [`symbolic-width/symbolic-store-or-device`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/symbolic-store-or-device.sail) | 8 | 6／1 | `check_result` 6／1 | `out_value`，`dev_reg`，RAM 写、寄存器写，正常 | 通用 |
| [`symbolic-width/symbolic-write-size`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/symbolic-write-size.sail) | 2 | 2／1 | `finish_value` 2／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`symbolic-width/translate-store-exit`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/symbolic-width/translate-store-exit.sail) | 16 | 4／1 | `finish_value` 4／1 | `out_value`，—，RAM 写，正常 | 通用 |
| [`values/boolean`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/boolean.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/callee-result-match`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/callee-result-match.sail) | 4 | 3／1 | `probe_join_callee_return` 3／1<br>`write_and_check` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/concrete-diff-string`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/concrete-diff-string.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/distinct-int`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/distinct-int.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/distinct-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/distinct-width.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/enum`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/enum.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/equal-int`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/equal-int.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/equal-string`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/equal-string.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/equal-symbol`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/equal-symbol.sail) | 4 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/init-slot`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/init-slot.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—及初始化位 `R`，寄存器写，正常 | 通用 |
| [`values/list`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/list.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/mixed-bits`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/mixed-bits.sail) | 4 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/mixed-int`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/mixed-int.sail) | 4 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/option-tag`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/option-tag.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/struct`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/struct.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/symbolic-bitwidth-abstract`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/symbolic-bitwidth-abstract.sail) | 4 | 4／1 | `probe_join_after_abstract` 4／1<br>`probe_join_caller` 4／1 | `out_value`，—，抽象调用，正常 | 登记形状差距 |
| [`values/symbolic-level-mask`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/symbolic-level-mask.sail) | 4 | 1／1 | `variable_ones` 1／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/two-symbols`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/two-symbols.sail) | 4 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/union-equal`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/union-equal.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/union-payload`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/union-payload.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/union-string`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/union-string.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/union-tag`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/union-tag.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/union-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/union-width.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/value-concrete-diff-bits`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/value-concrete-diff-bits.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`values/vector`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/values/vector.sail) | 2 | 2／1 | `write_and_check` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/affine-slice`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/affine-slice.sail) | 4 | 4／1 | `slice_level` 4／1<br>`check_nibble` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/chosen-slice-size`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/chosen-slice-size.sail) | 8 | 8／1 | `slice_level` 8／1<br>`check_index` 8／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/descending-index`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/descending-index.sail) | 4 | 4／1 | `check_result` 4／1 | `out_value`，—，寄存器写，正常 | 通用 |
| [`width/extend-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/extend-width.sail) | 4 | 4／1 | `slice_address` 4／1<br>`compare_extensions` 4／1 | `out_value`，`zero_match`，空事件，正常 | 通用 |
| [`width/mapping-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/mapping-width.sail) | 4 | 4／1 | `slice_width` 4／1<br>`check_result` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/match-width`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/match-width.sail) | 4 | 4／1 | `slice_width` 4／1<br>`check_result` 4／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/translate-result`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/translate-result.sail) | 8 | 5／1 | `project_walk` 5／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/two-consumers`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/two-consumers.sail) | 4 | 4／1 | `slice_address` 4／1<br>`sign_bit` 4／1 | `out_value`，`wide`，空事件，正常 | 通用 |
| [`width/union-width-append`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/union-width-append.sail) | 2 | 2／1 | `append_nibble` 2／1<br>`check_payload` 2／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/union-width-tag`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/union-width-tag.sail) | 4 | 3／1 | `is_ok` 3／1 | `out_value`，—，空事件，正常 | 通用 |
| [`width/vpn-index`](../../.worktree/isla-join-probes59-20261201/test/path-merge/scenarios/width/vpn-index.sail) | 4 | 4／1 | `slice_vpn` 4／1<br>`check_result` 4／1 | `out_value`，—，空事件，正常 | 通用 |

## 判定变化

共 84 格改变判定，4 格改变正常路径数。下表逐格列出。

首轮在三个周期场景发现规格漏写了 cycle_count 事件。按 Sail 补齐次数后，这三个场景各 12 格均通过。严格字符串场景首轮新增的一个调用会改变该场景的续接形状，去掉后恢复一组完成路径。该场景仍核对 encode_label 调用及两臂的探针。

| 场景 | 位向量 | 配置 | 模式 | 基线 → 当前（正常路径） | 原因 |
| --- | --- | --- | --- | --- | --- |
| `arbitrary-exception-return` | B129 | default | flat | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B129 | long | flat | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B64 | default | flat | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B64 | long | flat | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `arbitrary-exception-return` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部异常退出及根拒绝判据，保留未捕获异常和正常叶的逐输入规格。 |
| `direct-exit-branch` | B129 | default | flat | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B129 | long | flat | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B64 | default | flat | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B64 | long | flat | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `direct-exit-branch` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部 Exit 和根拒绝判据，保留显式退出的独立守卫。 |
| `exception-check-after-call` | B129 | default | flat | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B129 | long | flat | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B64 | default | flat | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B64 | long | flat | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exception-check-after-call` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 移除占位返回及根拒绝判据，保留调用后异常终态和载荷的检查。 |
| `exit-after-inner-join` | B129 | default | flat | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B129 | long | flat | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B64 | default | flat | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B64 | long | flat | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `exit-after-inner-join` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 去掉内部 Exit 拒绝判据，保留退出前覆盖两个输入的臂内探针。 |
| `incomplete-format-domain` | B129 | default | flat | XFAIL（1）→ PASS（1） | 通用配置的路径与逐输入语义均相符，去掉内部格式化重试判据。 |
| `incomplete-format-domain` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 通用配置的路径与逐输入语义均相符，去掉内部格式化重试判据。 |
| `incomplete-format-domain` | B64 | default | flat | XFAIL（1）→ PASS（1） | 通用配置的路径与逐输入语义均相符，去掉内部格式化重试判据。 |
| `incomplete-format-domain` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 通用配置的路径与逐输入语义均相符，去掉内部格式化重试判据。 |
| `loop-local-table-proof` | B129 | default | off | PASS（4）→ PASS（20） | 恢复四位表数据。off 分为低两位的 4 组和四位的 16 组。 |
| `loop-local-table-proof` | B129 | long | off | PASS（4）→ PASS（20） | 恢复四位表数据。off 分为低两位的 4 组和四位的 16 组。 |
| `loop-local-table-proof` | B64 | default | off | PASS（4）→ PASS（20） | 恢复四位表数据。off 分为低两位的 4 组和四位的 16 组。 |
| `loop-local-table-proof` | B64 | long | off | PASS（4）→ PASS（20） | 恢复四位表数据。off 分为低两位的 4 组和四位的 16 组。 |
| `loop-split-shared-exit` | B129 | default | flat | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B129 | default | recursive | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B129 | long | flat | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B129 | long | recursive | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B64 | default | flat | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B64 | default | recursive | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B64 | long | flat | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `loop-split-shared-exit` | B64 | long | recursive | PASS（1）→ XFAIL（1） | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| `nonreturning-call` | B129 | default | flat | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B129 | long | flat | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B64 | default | flat | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B64 | long | flat | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `nonreturning-call` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 移除内部 RegionEscaped 及根拒绝判据，保留不返回调用的独立退出叶。 |
| `split-count-then-remerge` | B129 | default | flat | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B129 | default | recursive | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B129 | long | flat | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B129 | long | recursive | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B64 | default | flat | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B64 | default | recursive | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B64 | long | flat | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `split-count-then-remerge` | B64 | long | recursive | PASS（1）→ XFAIL（1） | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| `symbolic-assertion-in-arm` | B129 | long | flat | XFAIL（1）→ PASS（1） | 长跑配置的断言叶和正常续接均据守卫交付，移除内部拒绝判据。 |
| `symbolic-assertion-in-arm` | B129 | long | recursive | XFAIL（1）→ PASS（1） | 长跑配置的断言叶和正常续接均据守卫交付，移除内部拒绝判据。 |
| `symbolic-assertion-in-arm` | B64 | long | flat | XFAIL（1）→ PASS（1） | 长跑配置的断言叶和正常续接均据守卫交付，移除内部拒绝判据。 |
| `symbolic-assertion-in-arm` | B64 | long | recursive | XFAIL（1）→ PASS（1） | 长跑配置的断言叶和正常续接均据守卫交付，移除内部拒绝判据。 |
| `symbolic-bitwidth-abstract` | B129 | default | flat | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B129 | default | recursive | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B129 | long | flat | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B129 | long | recursive | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B64 | default | flat | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B64 | default | recursive | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B64 | long | flat | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-bitwidth-abstract` | B64 | long | recursive | PASS（4）→ XFAIL（4） | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| `symbolic-register-reference-index` | B129 | default | flat | XFAIL（1）→ PASS（1） | 通用配置的形状和逐输入访问均相符，去掉内部下标重试判据。 |
| `symbolic-register-reference-index` | B129 | default | recursive | XFAIL（1）→ PASS（1） | 通用配置的形状和逐输入访问均相符，去掉内部下标重试判据。 |
| `symbolic-register-reference-index` | B64 | default | flat | XFAIL（1）→ PASS（1） | 通用配置的形状和逐输入访问均相符，去掉内部下标重试判据。 |
| `symbolic-register-reference-index` | B64 | default | recursive | XFAIL（1）→ PASS（1） | 通用配置的形状和逐输入访问均相符，去掉内部下标重试判据。 |
| `transparent-exception-wrapper` | B129 | default | flat | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B129 | default | recursive | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B129 | long | flat | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B129 | long | recursive | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B64 | default | flat | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B64 | default | recursive | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B64 | long | flat | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |
| `transparent-exception-wrapper` | B64 | long | recursive | PASS（1）→ XFAIL（1） | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |

### 新登记的形状差距

| 能力归属 | 场景 | 格数 | 差距 |
| --- | --- | --- | --- |
| 循环拆片的共同出口 | `loop-split-shared-exit` | 8 | 正常的 1／2 轮分片各自执行循环出口，调用方才成为一组。 |
| 不同段数的循环出口 | `split-count-then-remerge` | 8 | 1／2／4 段分别执行循环出口，完成路径在调用方合并。 |
| 变长实参的抽象调用交付 | `symbolic-bitwidth-abstract` | 8 | 四种实参应随守卫交付，实测原语后与调用方仍按位宽各保留四组。 |
| 异常包装器的正常返回汇合 | `transparent-exception-wrapper` | 8 | 正常输入 0 和 1 分别执行包装器后的赋值，捕获处理后的共同续接才合并。 |

### 已有硬失败

| 场景 | 格 | 失败表现 |
| --- | --- | --- |
| `assertion-with-normal-join` | 12，两种位宽、两套配置、三个模式 | 正常输入 `(0, 1)` 也被交付为失败断言。 |
| `formatted-string-predicate` | 12，两种位宽、两套配置、三个模式 | `x=1` 的结果期望为 `0xa1`，实测 `0xb2`。 |
| `early-return-guarded-reference-format` | 4，两种位宽的 default，recursive 和 flat | property 退出 101。 |

[基线差距](result-tests-fix56.md#判定变化清单) · [逐格变化与实际分组](../../output/join-probes59-20261201/changes.json)

## 验证与交付

- 首轮以 `82823b60` 为基点，八片跑完 2,280 格，按改过的场景复验 120 格和 168 格。目标编译一次，后续分片复用 B64、B129 和 Sail 插件。 [首轮矩阵](../../output/join-probes59-20261201/pre-rebase-results.json) · [首轮调度](../../output/join-probes59-20261201/scheduler-full/results.jsonl) · [规格复验](../../output/join-probes59-20261201/scheduler-revised/results.jsonl) · [站点复验](../../output/join-probes59-20261201/scheduler-sites/results.jsonl)
- 变基到 `44d18864` 后保留主线删除两个优化开关的修改。表读场景保留延后认证与部分提交，独立断言场景用最终布尔性质直接核对 scratch 非零。该基点与 `671a4dcb` 的源码树一致，逐格对照采用该树的既有全矩阵。 [新基线](../../output/switch-eval57-20261201/validation/matrix/results.json) · [开关删除记录](result-switch-eval57.md)
- 使用本机 scheduler，以便复用工作树内原地构建的插件和二进制。新版八片共用一次 5 分 49 秒的增量构建，最慢分片用时约 401 秒。每片调用 `make -C <工作树> -o isla-sail -o build-path-merge-property test-path-merge`，程序限时 1,500 秒，调度外限 1,560 秒，子命令限时 30 秒，property `-T 2`。Sail 0.20.1（`446fb477`）、Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）。 [增量构建](../../output/join-probes59-20261201/rebased-build.log) · [新版调度](../../output/join-probes59-20261201/scheduler-final-results.jsonl)
- 新版首次调度的控制器启动超过 35 秒，8 个任务均未派出。将控制器的运行记录放入共享内存并沿用原节点锁重试后，8 片均交付。两片业务退出非零，对应有已知 FAIL 的分片。 [首次调度退出记录](../../output/join-probes59-20261201/scheduler-final/ended.json)
- `python3 -m unittest discover -s test/path-merge` 通过 57 项。`cargo fmt --all --check` 与 `git diff --check isarch...HEAD` 通过。报告及能力文档位于根仓工作区，代码在 Isla 私有分支。
- `9ab44a10` · test(path-merge): 从交付执行迹核对汇合探针的输入划分
- `39f2dbab` · test(path-merge): 逐场景固定汇合点和逐输入语义
