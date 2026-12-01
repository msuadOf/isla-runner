# 公共续接路径合并回归

新增 28 个场景，修订 16 个旧场景，覆盖八条能力。基于 Isla `d77c384c` 的最终矩阵运行了 **181 个场景、2,172 格：1,944 PASS、188 待实现（XFAIL）、40 FAIL**。40 格出自三个逐输入错误和一个执行器崩溃，均保留硬失败。简报要求的“新增场景全部 PASS 或待实现”尚未达到。旧场景的 1,836 格执行行为保持一致。运行器 46 项单测全部通过。 [逐格数据](../../output/merge-tests53-20261201/final-results.json.gz) · [旧格对照](../../output/merge-tests53-20261201/final-comparison-summary.json) · [单测](../../output/merge-tests53-20261201/unittest.log)

## 审查意见

1. 草稿实际列出 25 项。把“正常路径数”“退出或错误终态”“执行公共续接的次数”拆开核对。提前返回在调用方还有续接；可捕获异常也可能重新到达正常续接。不同的引用选择可能写出相同返回值，故同时核对两只寄存器及逐输入的有效访问。
2. 旧草图的未初始化寄存器、丢弃的格式化结果、未读取的周期和对零宽写只检查返回值，都会让实现错误仍有机会通过。可执行夹具用已知前态、后态、实际字节或活跃的字符串消费者，使这些差异可观察。程序求出的数据记录在 `out_value`；正常性质返回值为 `true`。
3. 汇合位置、拒绝名和拆片方法是实现细节。主要指标是完整输入域、正确且唯一的逐输入观测、目标分区和续接调用数；目标拒绝次数作为补充诊断。明确列出有序事件对照、非透明设备、资源限额、缺失外部实现和无界循环各自的适用边界。现版本枚举中有 53 个主原因、10 个状态子原因与 8 个操作数子类。覆盖映射及符号字符串、带守卫引用、union 载荷的表示建议见[能力定义的审查修订](merge-everything/capability.md#审查修订)。
4. 解释器用相同的 `formatted-string-predicate.sail`，执行 `bits_str(0b01)`、与文本的相等比较、`prop(0b01)`、`out_value`，每条命令后执行 `:run`。Isla 的 `string_of_segment` 使用位向量的 Display 生成文本。把规格换成 Isla 输出的前缀会掩盖格式语义错误。 [解释器记录](../../output/merge-tests53-20261201/sail-reference.log.gz) · [Isla 格式化](../../.worktree/isla-merge-tests53-20261201/isla-lib/src/primop.rs)

5. 可执行场景使用 Sail 0.20.1（`446fb477`）、同基点的 property B64/B129 和官方 Z3。所取有限域逐项穷举，例如最低置位场景覆盖 16 个位型，六层分支覆盖 64 个控制值与两个累加初值，打印覆盖全部 256 个八位值，同时观察原值和字符串比较结果。还用 Sail 解释器独立验证六个场景的正常输入，包含六层分支的 128 组后态和组合场景的 16 组后态。 [解释器逐输入记录](../../output/merge-tests53-20261201/concrete-sail.log.gz) · [打印](../../output/merge-tests53-20261201/sail-print.log.gz) · [降序向量下标](../../output/merge-tests53-20261201/sail-vector-order.log.gz)
6. 有限场景先核对程序是否完成、可达输入、终态、返回值、寄存器后态及有效访问，再核对分组、`finish` 调用数和目标拒绝。仅有显式登记的形状、续接或目标计数差距时才判待实现，修复后自动转 PASS。若拒绝明细限量，只在一级原因零次目标的逐个事件 ID 与最终去重计数能完全对上时接受统计。根区域拒绝计数来自完成的根尝试，底层事务回滚目前没有独立观测。 [运行器说明](../../.worktree/isla-merge-tests53-20261201/test/path-merge/README.md)

### 四个 FAIL 的最小复现与归属

| 场景 | 输入与触发操作 | 语义期望与实际结果 | 影响与归属 |
| --- | --- | --- | --- |
| `guarded-cycle-count-progress` | 分支前后各 `tick(())` 一次，只有 `x=1` 在臂内额外推进两次。取 `x=0`。 | 应读到 2，实际为 1。`x=1` 读到 4。普通任务检查点把周期字段置零；恢复被分叉的任务时丢失分叉前的一次推进。 | 12 格 FAIL，含 off。已分派 `effects51`。 |
| `assertion-with-normal-join` | 在 `x=0` 臂执行 `assert(y != 0b0)`，取 `x=0,y=1`。 | 应正常返回 true，`out_value=0x01`、`A=0xA1`。实际把 `(0,0)` 和 `(0,1)` 都列为失败输入。显式写成 `if y == 0b0 then assert(false)` 的独立对照 12 格全过。 | 12 格 FAIL，含 off。已分派 `join-relocate51`。 |
| `formatted-string-predicate` | 比较 `bits_str(0b01) == "0b01"`。 | **期望正确，Isla 格式化实现有误。** Sail 解释器返回 true，场景写 `0xA1`。Isla 使用 SMT 位向量显示前缀 `#b`，比较为假，写 `0xB2`。 | 12 格 FAIL，含 off。归 `value-split51`。 |
| `early-return-guarded-reference-format` | 符号输入进入 `step`；除提前返回臂外，选 R/S 写入并格式化，再按符号下标选择读取。16 个具体输入都能在 Sail 正常完成。 | 通用配置的两种合并模式均在 `MergeTerms::expression_sort` 命中“汇合只定义值、守卫和连接”，退出 101。off 的结果正确。长跑配置的逐输入观测正确，但仍有 9 组、9 次续接，且有 2 次 IncompatibleState、1 次 UnknownDeferredMode。 | 通用合并 4 格 FAIL；长跑合并 4 格待实现。汇合规划由 `join-relocate51` 排查，格式化/按值消费由 `value-split51` 配合，状态写入由 `effects51` 联验。 |

可以用同名场景分别复现。下例在父仓根目录同时选中这四个场景，保留全部配置与模式。正式失败归档包含 40 格的原始 property 日志。 [失败摘要](../../output/merge-tests53-20261201/final-failures.tsv) · [压缩日志](../../output/merge-tests53-20261201/final-failures.tar.gz) · [普通任务检查点](../../.worktree/isla-merge-tests53-20261201/isla-lib/src/smt.rs) · [汇合表达式类型](../../.worktree/isla-merge-tests53-20261201/isla-lib/src/primop_util/merge_terms.rs)

```sh
make -C .worktree/isla-merge-tests53-20261201 test-path-merge \
    PATH_MERGE_FILTER='^(guarded-cycle-count-progress|assertion-with-normal-join|formatted-string-predicate|early-return-guarded-reference-format)$'
```

## 逐场景结果

下表覆盖本次 28 个新增、16 个修订场景。两种位宽的定级逐格相同。配置列按 **off / recursive / flat** 排列，P 表示 PASS，待表示 XFAIL，F 表示 FAIL。“目标”分别给出正常完成路径数及 `finish` 调用数从 off 到合并的变化。所有 181 个场景的独立逐格记录另附。 [全部场景](../../output/merge-tests53-20261201/final-scenarios.tsv)

| 能力 | 场景 | 所测行为 | 目标：路径，续接 | 通用配置 | 长跑配置 | 当前状态 | 实现归属 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | [early-return-with-state](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/early-return-with-state.sail) | 显式分支中提前返回并写寄存器 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M1 | [nested-early-return](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/nested-early-return.sail) | 嵌套分支从内层提前返回 | 3→1，3→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M1 | [early-return-or-call](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/early-return-or-call.sail) | 提前返回与调用后返回 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M1 | [loop-first-set-return](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/loop-first-set-return.sail) | 循环按最低置位提前返回 | 5→1，5→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M1 | [caught-exception-at-caller](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/caught-exception-at-caller.sail) | 调用方捕获异常后汇合 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M2 | [exit-with-normal-join](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/exit-with-normal-join.sail) | 显式退出与三个正常臂共享分支 | 3→1，3→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [nonreturning-call-with-normal-join](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/nonreturning-call-with-normal-join.sail) | 不返回的调用与三个正常臂共享分支 | 3→1，3→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [assertion-with-normal-join](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/assertion-with-normal-join.sail) | 臂内符号断言失败与正常路径汇合 | 2→1，2→1 | F / F / F | F / F / F | FAIL | join-relocate51 |
| M2 | [guarded-assertion-with-normal-join](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/guarded-assertion-with-normal-join.sail) | 分支将断言失败输入隔离成叶子 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M2 | [direct-exit-branch](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/direct-exit-branch.sail) | 一臂直接退出 | 1→1，1→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [nonreturning-call](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/nonreturning-call.sail) | 分支调用无正常返回的函数 | 1→1，1→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [exit-after-inner-join](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/exit-after-inner-join.sail) | 汇合内层分支后退出 | 1→1，1→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [symbolic-assertion-in-arm](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/symbolic-assertion-in-arm.sail) | 分支内断言仍依赖符号输入 | 1→1，1→1 | P / P / P | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [exception-check-after-call](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/exception-check-after-call.sail) | 调用后的异常检查 | 1→1，1→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M2 | [arbitrary-exception-return](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/arbitrary-exception-return.sail) | 异常占位返回 | 1→1，1→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M3 | [guarded-register-reference-read](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/guarded-register-reference-read.sail) | 活跃寄存器引用汇合后读取 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M3 | [guarded-register-reference-write](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/guarded-register-reference-write.sail) | 活跃寄存器引用汇合后写入 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M3 | [union-guarded-register-reference](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/union-guarded-register-reference.sail) | union 汇合同时保留标签和引用载荷 | 3→1，3→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M3 | [scoped-register-reference-write](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/scoped-register-reference-write.sail) | 分支内引用失活后汇合 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M3 | [union-guarded-payload-width](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/union-guarded-payload-width.sail) | 同一 union 构造子汇合后保留载荷位宽 | 2→1，2→1 | P / P / P | P / P / P | PASS | join-relocate51 |
| M3 | [distinct-register-references](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/distinct-register-references.sail) | 两臂在汇合点保留不同的寄存器引用 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M3 | [union-register-reference](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/union-register-reference.sail) | 同一 union 构造子的不同寄存器引用 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | join-relocate51 |
| M4 | [guarded-cycle-count-progress](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/guarded-cycle-count-progress.sail) | 跨分支累加并读回完整周期数 | 2→1，2→1 | F / F / F | F / F / F | FAIL | effects51 |
| M4 | [branch-cycle-effect](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/branch-cycle-effect.sail) | 分支内推进外部周期 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | effects51 |
| M4 | [conditional-branch-announcement](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/conditional-branch-announcement.sail) | 单臂公告分支目标后汇合 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | effects51 |
| M4 | [indirect-register-write](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/indirect-register-write.sail) | 经寄存器引用间接写 | 2→1，2→1 | P / P / P | P / P / P | PASS | effects51 |
| M4 | [indirect-write-in-callee](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/indirect-write-in-callee.sail) | 分支内调用经引用写寄存器的函数 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | effects51 |
| M4 | [zero-byte-store](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/zero-byte-store.sail) | 分支内出现零字节写 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | effects51 |
| M4 | [zero-byte-store-preserves-ram](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/zero-byte-store-preserves-ram.sail) | 零字节写保留 RAM 旧值 | 2→1，2→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | effects51 |
| M4 | [opposite-register-write-order](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/opposite-register-write-order.sail) | 交换独立寄存器写序 | 2→1，2→1 | P / P / P | P / P / P | PASS | effects51 |
| M4 | [opposite-register-write-order-strict](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/opposite-register-write-order-strict.sail) | 交换独立寄存器写序（严格顺序） | 2→2，2→2 | P / P / P | P / P / P | PASS | effects51 |
| M4 | [bounded-loop-writes-ram-prefix](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/bounded-loop-writes-ram-prefix.sail) | 有界循环改写 RAM 前缀 | 4→1，4→1 | P / P / P | P / P / P | PASS | effects51 |
| M5 | [symbolic-register-reference-index](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/symbolic-register-reference-index.sail) | 符号下标选择不同的寄存器引用 | 3→1，3→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | value-split51 |
| M5 | [symbolic-read-width](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/symbolic-read-width.sail) | 活臂读取一或两字节 | 3→1，3→1 | P / P / P | P / P / P | PASS | value-split51 |
| M5 | [symbolic-read-width-high-byte](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/symbolic-read-width-high-byte.sail) | 读取不同位宽的高字节 | 3→1，3→1 | P / P / P | P / P / P | PASS | value-split51 |
| M5 | [symbolic-write-width](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/symbolic-write-width.sail) | 活臂写入一或两字节 | 3→1，3→1 | P / P / P | P / P / P | PASS | value-split51 |
| M5 | [incomplete-format-domain](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/incomplete-format-domain.sail) | 格式化需要完整的具体值候选 | 3→1，3→1 | P / 待 / 待 | P / 待 / 待 | 待实现 | value-split51 |
| M5 | [deferred-symbolic-format](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-failures/deferred-symbolic-format.sail) | 内层汇合后格式化符号位 | 3→1，3→1 | P / P / P | P / 待 / 待 | 待实现 | value-split51 |
| M6 | [format-merged-symbolic-bits](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/format-merged-symbolic-bits.sail) | 格式化合并后的符号位向量 | 2→1，2→1 | 待 / 待 / 待 | 待 / 待 / 待 | 待实现 | value-split51 |
| M6 | [formatted-string-predicate](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/formatted-string-predicate.sail) | 按格式化字符串的相等条件分组 | 2→1，2→1 | F / F / F | F / F / F | FAIL | value-split51 |
| M6 | [print-concatenated-symbolic-string](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/print-concatenated-symbolic-string.sail) | 拼接并打印符号字符串 | 1→1，1→1 | 待 / 待 / 待 | 待 / 待 / 待 | 待实现 | value-split51 |
| M6 | [reverse-string-mapping](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/reverse-string-mapping.sail) | 符号名字作为反向映射输入 | 4→1，4→1 | P / P / P | P / P / P | PASS | value-split51 |
| M7 | [six-branches-carry-state](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/six-branches-carry-state.sail) | 六个分支逐次更新同一组数据 | 64→1，64→1 | P / P / P | P / P / P | PASS | 公共回归 |
| M8 | [early-return-guarded-reference-format](../../.worktree/isla-merge-tests53-20261201/test/path-merge/scenarios/merge-everything/early-return-guarded-reference-format.sail) | 提前返回、寄存器引用和符号字符串组合 | 9→1，9→1 | P / F / F | P / 待 / 待 | FAIL | 三组联查 |

### 验收与覆盖边界

- **旧场景**。137 个未改场景的 1,644 格全部 PASS，归一化工作树路径后所有报告字段一致。16 个修订场景的 192 格逐条核对原始路径及错误叶、配置、公共计数和程序体，执行行为也一致。合计 1,836 格中 1,664 格报告字段相同，另 172 格仅期望或诊断字段变化；其中 96 格按新的合并要求转为待实现。新增的 336 格为 204 PASS、92 待实现、40 FAIL。 [逐格对照](../../output/merge-tests53-20261201/final-comparison.json.gz)
- **观测范围**。两套 property 配置均未打开 `region_global_state`。另跑同基点库测试 `global_state_address_writes_remain_rejected_and_relaxed_obeys_event_policy`，在全局状态模式下，地址写的 off 和合并都为两组，寄存器后态等价。该库观测补充 U2。分支公告场景能观测原语执行后的返回值、拒绝及续接，property 未导出 Branch 事件。打印场景验证 IR 保留调用且输入与拼接谓词逐值正确，Isla 的 `print_endline` 消费字符串后返回 unit，实际渲染文本仅由 Sail 解释器验证。六层分支的判据是一次续接，未设置 SMT 公式尺寸门槛。 [全局状态库测试](../../output/merge-tests53-20261201/global-state-test.log.gz)
- **运行与配额**。09:00–09:20 北京时间的 EDQUOT 导致首次直接检出失败；恢复前使用共享 Git 对象的临时工作树。基线是配额事件前完成的同树 `55e23ac1`（与 `d77c384c` 的 tree 相同），JSON 完整覆盖 153×12 个唯一键。09:14 左右的双位宽构建已有 scheduler 确认退出 0，之后以同一份 target 的二进制运行 12 格冒烟，结果与基线相同。4090 缺相容的工具链，本次调度落在本机。正式批次六个分片调用 `make -C isla -o isla-sail -o build-path-merge-property test-path-merge` 复用该构建；每条外部命令限 30 秒，property 固定 `-T 2`，程序 1,140 秒、调度外限 1,200 秒。678.84 秒交付，完整读取全部 2,172 格，调度记录业务退出 1 对应真实 FAIL。探针输出已压缩，交付工作树已恢复为指定的原生 Git worktree。 [构建](../../output/merge-tests53-20261201/property-build-scheduler.jsonl) · [调度](../../output/merge-tests53-20261201/final-scheduler.jsonl) · [完整性与退出码](../../output/merge-tests53-20261201/final-summary.json)

## 提交

基点 `d77c384c`，私有分支 `perf/merge-tests53-20261201`，工作树 [isla-merge-tests53-20261201](../../.worktree/isla-merge-tests53-20261201/)。

| 提交 | 内容 |
| --- | --- |
| `6db9e1af` | test(path-merge): 逐格登记已核对语义的合并缺口 |
| `d0ce68b2` | test(path-merge): 覆盖公共续接、状态更新与符号值消费 |
