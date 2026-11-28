# 循环入口按控制量拆片

六个目标场景的 48 个合并格由 XFAIL 转为 PASS，原有矩阵逐格一致。真实 SD 已到达段数站点，有限域未认证，四种段数的分片仍未通过验收。执行器按已认证的控制值运行原循环，并在调用返回处或循环出口交付后态。L10 的首轮写入保持公共执行，L13 的 while 和 repeat 分别按各自的零轮与必做首轮语义执行。

私有分支 `perf/loop-split-20261128` 从 isarch `be425348` 建立，合入 L 组后以 `dbc6d355` 作对照。生产改动提交到 `eec51906`。复查时 L14 的独立分支仍指向 `7da8c92a`，已再次尝试合入，结果为 `Already up to date.`

## 实施

| 顺序 | 提交 | 实现 |
| --- | --- | --- |
| 1 | `0713831b` | 复用自然循环 CFG 和到达定义查找计数。直接比较、`finished` 菱形和重复赋值使用同一套分析。已逃逸、覆盖更新的回边和不透明的轮内读取保持原执行。 [站点分析](../../.worktree/isla-loop-split-20261128/isla-lib/src/ir/regions/loop_control.rs#L446) |
| 2 | `c5ab70d3` | 在正常 Call 推栈前按声明类型定域，冻结已求值实参。相同控制值的守卫取并。各片使用原 Call，返回后在调用者 `pc+1` 汇合。 [普通 Call](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor.rs#L3547) · [候选域](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L88) |
| 3 | `eec51906` | 在循环头消费最新计数，或在派生顺序槽之前消费段数。独立证明顺序辅助函数返回字段的依赖与正、反步长关系。分片沿用区域保存点、片段预算和出口认证，余集随帧冻结和重命名。 [槽位入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L379) · [顺序证明](../../.worktree/isla-loop-split-20261128/isla-lib/src/ir/regions/loop_control.rs#L583) · [出口认证](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L2600) · [帧快照](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/frame.rs#L422) |

## 定向验证

- 静态测试两个场景先红后绿。原 L 组提供调用入口和重定义的失败对照，初次接通普通 Call 后跑出 L13 的 while 通过、repeat 仍失败，随后修复后测循环的更新位置。最终六项定向单测均通过。域单测覆盖 1／2／4、重复 4 的守卫并集、父前缀排除和单值、负整数、2／32／64 位向量、无可证显式域及余集符号重命名。
- `cargo test --offline --locked -j 8 -p isla-lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。库单测 1535 通过、27 忽略、1 项按简报跳过；集成和文档测试通过。仅跑了 debug 库测试。
- L2、L4 的实际调用参数各为 `1,2,4`。L5 依外层轮次出现 `1,2`、`1,2`。L10 初始调用仍传符号 `x`，在 `count_rounds@6` 才观察到更新后的 `1,2`。L12 的前、后循环各收 `1,2`，公共写接收一次守卫值，末尾继续读取原输入对应的计数。L13 两处都收 `0,2`，逐输入 RAM 写入与独立规格一致。六个场景的符号循环判定数均为 0。
- L6、L7 的读时已定选择引用仍为 0。L7 四轮守卫规模在缺省档为 1、13、27、45，在长跑档为 1、13、53、91，R7 的 1.5 倍判据仍未满足。
- `cargo fmt` 和 `git diff --check` 通过。

## 方案边界

- 普通 Call 的短区域和局部有环区域使用同一个 `concrete_consumer`。控制值余集经 `separate_nested_fragments` 推进，复用 `eval_operands_before_concrete_choice` 的实参快照。`retry_partition` 的普通调用路径可能增加 fork 和记拒绝，本实现通过同 PC 的控制值入口交给现有区域推进，保留原限制和原错误路径。
- 静态首版支持有明确更新的复制、字段、转换和加减链。辅助函数的顺序证明只接纳直线或单个前向方向选择的可核对返回关系。更一般的多层调用及任意字段依赖保留原执行。分析用于确定拆片站点，按原 IR 比较执行每轮；无证据的进度或回绕不标为已证终止。
- 已认证的余集随帧传递。若根部分提交交回普通执行且余集仍有多值，普通执行保留余集的绝对守卫与已求值操作数。适应模式的控制事务在预算、前缀或出口不成立时整体撤销。延后模式中，未能证明候选可行的域保留原域。
- 远端传输沿用原帧重命名。控制事务本身由当前所有者推进。定向测试核对余集重命名，完整的远端成本、跨作用域取消、余集部分提交与可观察寄存器实参组合未逐项单独实测。
- 未判界诊断覆盖已找到的运行时站点，记录比较、回边、槽及依赖。L9 沿用已有的不变布尔守卫诊断。不可约环和未识别进度的通用分类仍有缺口。L14 的长跑崩溃由独立工作处理。
- 选边和守卫公因子属方案第 4 步。并行任务的 `specialize.rs`、`join_selection.rs`、`join_groups.rs` 均未触及，Sail 和 isarch 主线保持原版本。

## 矩阵

`make test-path-merge` 的基线为 `dbc6d355`，候选为 `a1a79fbc`。两边都用 Sail 0.20.1（`446fb477`）、Z3 `d6c9b4fbb` 和 Rust 1.93.1，在同一本机 scheduler 节点执行。每条属性命令外限 30 秒。

| 场景 | off 的 4 格 | recursive 的 4 格 | flat 的 4 格 |
| --- | --- | --- | --- |
| L1 | PASS → PASS | PASS → PASS | PASS → PASS |
| L2 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L3 | PASS → PASS | PASS → PASS | PASS → PASS |
| L4 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L5 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L6 | PASS → PASS | XPASS → XPASS | XPASS → XPASS |
| L7 | PASS → PASS | XPASS → XPASS | XPASS → XPASS |
| L8 | PASS → PASS | PASS → PASS | PASS → PASS |
| L9 | PASS → PASS | PASS → PASS | PASS → PASS |
| L10 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L11 | PASS → PASS | PASS → PASS | PASS → PASS |
| L12 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L13 | PASS → PASS | XFAIL → PASS | XFAIL → PASS |
| L14 | PASS → PASS | 缺省 PASS → PASS，长跑 FAIL → FAIL | 缺省 PASS → PASS，长跑 FAIL → FAIL |

每格按 B64／B129 与缺省／长跑展开。两条分支的 L14 长跑合并格均退出 `-11`，错误差异仅为日志路径。L6 和 L7 的 XPASS 来自已通过的读时选择检查仍带旧预期。候选单跑 L 组时，L2 一次 Sail 编译失败且日志为空。随后的 L2 单独重跑和全矩阵都通过 L2 的 12 格。 [168 格对照](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l-cells.tsv) · [L2 重跑](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l2-retry.md)

原有 88 场景的 1,056 格状态、错误和形状检查逐格一致，两边均为 **1,028 PASS、16 XFAIL、12 TODO**。全矩阵覆盖 102 个场景、1,224 格。Make 两边均因继承的 L14 FAIL 和 L6／L7 XPASS 返回 2。 [原有矩阵差异](../../.worktree/isla-loop-split-20261128/artifacts/evidence/old-matrix-diff.json) · [调度器记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/scheduler-matrix.jsonl)

## 真实 SD 短测

两个档都在 `public-4090server` 上用 `-T 32`，以 `--instruction-bits=0x0020b023` 固定为 `sd x2, 0(x1)`，保留符号前态与段数。生产二进制取自 `eec51906` 的 release 构建。

| 程序限时／外限 | 结果 | 入口证据 |
| --- | --- | --- |
| 120／150 秒 | 121.50 秒，程序到限退出 124 | 到达写根段数站点，有限域未认证 |
| 600／630 秒 | 524.69 秒主动取消，退出 143，调度器确认结束 | 同一站点仍报告有限域未认证。获得同样的定位证据后提前取消 |

冻结 IR 的只读核对识别出写根 `@49` 的 `zz418`，循环头 `@72`，回边 `292→72`，汇合 `@298`。读根是 `@94` 的 `zz426`，循环头 `@115`，回边 `271→115`，汇合 `@277`。两处都证明了顺序辅助函数的正向、反向返回关系。实际作业均在写根 `@49` 报告符号 469 的 `finite_domain_unproven`，继续执行原 IR。**未证实真实 SD 的 `n=1,2,4,8` 分片，真实指令验收仍未通过。** 现有记录可确定失败发生在定域，尚不足以细分是穷尽上界、当前前缀下的候选可行性，还是求解未决。后续选项是在同一冻结前缀下补足可认证的段数域，再用原短测复验。没有做两小时长跑。 [冻结 IR 站点](../../.worktree/isla-loop-split-20261128/artifacts/evidence/frozen-ir-sites.log) · [120 秒入口日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/sd-120-loop-control.log) · [600 秒入口日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/sd-600-loop-control.log)
