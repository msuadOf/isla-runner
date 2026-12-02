# 方案：补齐循环出口三类回归（LoopExitShape／LoopExitPrefix／LoopRegisterOrder），2026-12-02

## 目标

`StateEffect` 里有三个与循环有关的拒绝原因，至今没有专门的 Sail 回归：

| 原因 | 源码判据（isarch `dbd933e4`） | 触发条件（白话） |
| --- | --- | --- |
| `LoopExitShape` | `region_merge.rs:2649`（`fold_loop_exit`）：出口帧既不在函数 `End`，也不是"无序事件且停在区域汇合点" | 循环退出后，前沿停在函数体内部的某个位置（循环后面还有代码），并且开着 `ordered_events`；或者出口停在既不是 End、也不是汇合点的位置 |
| `LoopRegisterOrder` | `region_merge.rs:2652`：`ordered_events && !global_state && 修改过寄存器` | 严格事件顺序下，循环体写了普通寄存器 |
| `LoopExitPrefix` | `region_merge.rs:3341`：`ordered_events && exit_prefix 非空 && !(expanded && branch_pc != root_branch)` | 严格事件顺序下，循环有的轮次提前退出（已有出口前缀），其余轮次还要继续 |

三者都只在严格事件顺序 `ordered_events = true` 下才会遇到，第一项在无序模式下也可能出现。

按"全部能合并"原则，这三个拒绝都是能力缺口，不是合理的边界。但这次先把回归写对、写死，暂不要求同时实现合并能力。

## 场景草稿

草稿在本目录下：

1. `loop-exit-ordered-tail.sail` → `LoopExitShape`：循环后同一函数里还有代码（读寄存器、写 RAM），开 `ordered_events`。
2. `loop-register-order.sail` → `LoopRegisterOrder`：循环体先写寄存器 A 再写 B，轮数由 2 位输入决定，开 `ordered_events`。
3. `loop-early-exit-ordered.sail` → `LoopExitPrefix`：有上界的循环，按数据提前退出；每轮写 RAM，开 `ordered_events`。

每个场景都要写死以下内容：

- **`expected_outcomes`**：穷举全部有限输入，写明返回值、寄存器写、RAM 读写的地址／字节数／数据，并写明事件的严格顺序（因为开了 `ordered_events`，运行器会比较完整交错）。
- **`join_probes`**：关闭合并时各汇合点的输入分组，以及开启合并时的理想分组。理想分组是 `[["*"]]`，即全部汇合。
- **`expect_paths_unmerged`／`expect_paths_merged`**：后者写理想值 1。
- **形状文件**：`.off.shape` 和 `.shape`。
- **自检**：每个场景先确认真的触发了目标原因：用 `--merge-diagnostics detail` 查拒绝明细，必须看到对应的 `StateEffect` 子原因。没触发就改夹具，直到触发为止。

## 当前实现不能合并时怎么办

- 结果和关闭合并的分组按语义写死。
- 开启合并时的理想分组如果当前达不到，就在 `capability_xfails` 里登记实际分组，只登记精确分组，并注明对应的拒绝子原因。逐输入结果必须仍然全部正确。
- 不允许为了让测试变绿而改写期望。

## 顺带修补

- `loops/unsigned-field-endpoint` 补 `.off.shape`。
- `merge-everything/early-return-reference-width-format`、`mixed-terminal-guards`、`overlapping-writes-readback`、`values/symbolic-level-mask`、`loops/loop-split-shared-exit` 等缺形状文件的场景：形状文件按 README 只是辅助诊断，主判据是逐输入期望和探针。能补的顺便补；不能补的说明原因。

## 验收

- **三个新场景**：在 B64、B129 与通用缺省、长跑配置下，全部 PASS，或按规则 XFAIL。逐输入结果 100% 正确。
- **全矩阵**：不新增 FAIL。
- **运行器单测**：通过。

## 流程

1. Claude 写方案和草稿（本文件）。
2. Astra 审查草稿：触发条件对不对、期望是否按 Sail 语义推导、顺序是否只比较必要部分。
3. Codex sol 落地：放到 `isla/test/path-merge/scenarios/loops/`，跑通、自检触发。
