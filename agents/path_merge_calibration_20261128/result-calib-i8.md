# I8 顺序区域延迟发布

**I8 的 8 个合并格全部由 4 叶 XFAIL 转为 2 叶 PASS。** 全矩阵 1,056 格中，其余 1,048 格与基点实测一致。关闭合并的 4 个 I8 格仍为 4 叶 PASS。候选共 1,036 PASS、8 XFAIL（B15）、12 TODO（D2）。

## 基点的四叶

I8 第一个根是 `prop@17`，在 PC 23 汇合时两臂的 `s1` 分别为 `p` 和 `q`，后面仍需要这个值。`publish_join_groups` 在 PC 23 冻结并提交一个普通继续任务，当前线程按另一组的守卫原地继续。随后每个任务独立进入 `prop@30`，按 `b` 计算 `s2`，并在 PC 41 交付。各自的 PC 41 只有同一个 `a` 下的两组，无法让不同 `a` 的同值 `s2` 同批参与分组。

| `a,b` | 第一组 `s1` | 第二组 `s2` | `out_value` |
| --- | --- | --- | --- |
| 0,0 | `p` | `p` | `00` |
| 0,1 | `p` | `q` | `01` |
| 1,0 | `q` | `q` | `11` |
| 1,1 | `q` | `p` | `10` |

## 实现前方案

在 `execute_region` 取得根的两个不兼容汇合组后、`delivery::finish` 发布前，尝试让两个逻辑臂在原求解器事务中前进。只跟进同一调用中的直线局部计算和紧接的一个前向区域，停在它的指令汇合点。I8 停在 PC 41，下一条对 `s2` 的比较仍由普通执行完成。

用 `FunctionRegions::slot_unused_at` 在完整控制流上检查原来有冲突的局部字符串槽，要求槽在第一个汇合点仍有用、在第二个汇合点在重建前没有后续读取或依赖已有槽位的写入，且地址未逃逸。只在到达后移除经证明已死的槽。保留输入、活跃值和各逻辑臂的守卫与事件，复用 `advance_region_arm`、`finish_arrivals` 和原有交付。续接单独使用保存点，未能证明边界或完成正常续接时仍交付第一个区域原有的组。并行对照要求工作线程实际认领和导入逻辑臂，再逐输入检查返回值及事件守卫。

## 改动和版本

候选提交 `28427504b3fd43128ac0bee6efb8434799085dfb` 位于私有分支 `perf/calib-i8-20261128`，基点为 `be42534878aeed895a4b9c7659c4376e0e07aece`。续接接在 `execute_region` 取得不兼容分组之后。新模块同时核对函数、调用栈、调用实例、作用域和汇合 PC，并在通过检查后才进入局部续段。第一段有寄存器写入时使用原交付，以保持每个写入的可见域。 [接入点](../../.worktree/isla-calib-i8-20261128/isla-lib/src/executor/region_merge.rs#L1682) · [续接和槽位检查](../../.worktree/isla-calib-i8-20261128/isla-lib/src/executor/region_merge/sequential_continuation.rs#L39)

I8 只移除 XFAIL 元数据。Sail 指令、四组输入输出的期望、两组守卫形状和反序执行检查都沿用原场景。新增 Rust 对照分别以 1 线程和 4 线程执行，要求并行侧实际导入逻辑臂，并求解检查每组输入的返回值和寄存器读取守卫。 [I8 场景](../../.worktree/isla-calib-i8-20261128/test/path-merge/scenarios/I8-sequential-top-level-product.sail) · [并行对照](../../.worktree/isla-calib-i8-20261128/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L435)

## 验证记录

- 基点 I8 的运行器命令使用 `PATH_MERGE_FILTER='^I8'`。B64、B129 的缺省及长跑配置均得到 off 4 叶 PASS、recursive 和 flat 各 4 叶 XFAIL。正序和反序均复现同样的四个单输入守卫。B64 缺省 recursive 的详细诊断确认一个 `prop@17` 根及两个独立的 `prop@30` 根。 [基点 I8](../../.worktree/isla-calib-i8-20261128/output-calib-i8/i8-baseline.json) · [根诊断](../../.worktree/isla-calib-i8-20261128/output-calib-i8/baseline-traced.log)
- 基点全矩阵首轮的构建及运行合计达到 900 秒外限。复用该轮的基点二进制和 Sail 插件后，在 1,200 秒外限内生成 1,056 格。原始结果有 12 个 A24 FAIL，均来自该场景的一次 Sail 编译超过运行器 30 秒外限。维持同一运行器外限和基点二进制，单跑 A24 后 12 格均 PASS。用于比较的基点为 1,028 PASS、16 XFAIL、12 TODO。 [原始全矩阵](../../.worktree/isla-calib-i8-20261128/output-calib-i8/base-matrix-raw.json) · [A24 补跑](../../.worktree/isla-calib-i8-20261128/output-calib-i8/base-a24.json)
- 候选首跑暴露了挂起片段不能复制的帧所有权检查。改为移动原有挂起组再复制普通帧后，I8 合并格全过。并行夹具首跑发现测试没有启用项目已有的寄存器读取守卫记录，已在回归中调用同一个启用入口。 [首跑错误](../../.worktree/isla-calib-i8-20261128/output-calib-i8/first-candidate-panic.log) · [I8 定向通过](../../.worktree/isla-calib-i8-20261128/output-calib-i8/i8-candidate.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check --test-threads=12` 退出 0。1,520 项单元测试、54 项集成测试、3 项文档测试通过，27 项按既有标记忽略，已知失败按简报跳过 1 项。新增并行对照定向执行及全量中均通过。 [并行对照日志](../../.worktree/isla-calib-i8-20261128/output-calib-i8/parallel-final.log) · [Rust 日志](../../.worktree/isla-calib-i8-20261128/output-calib-i8/rust-candidate.log)
- 首版全矩阵 `a98c2e79` 发现 I1、I2、I3 的 24 格提前合并。例如直接进入 `label == "p"`，旧标签决定了这个分支，每个组已知道选哪一臂。验证要求该场景按原有标签分组。候选因此要求第二个入口分支及其直线准备段都独立于旧槽，旧槽仅在第二个区域的臂内使用。 [首版矩阵差异](../../.worktree/isla-calib-i8-20261128/output-calib-i8/matrix-diff-first.json) · [独立性检查](../../.worktree/isla-calib-i8-20261128/isla-lib/src/executor/region_merge/sequential_continuation.rs#L90)
- `make -C isla test-path-merge` 在候选 `28427504` 上退出 0。收紧准入后先定向通过 I1、I2、I3、I8 共 48 格，随后全量覆盖 B64、B129 的缺省和长跑配置以及 off、recursive、flat。I8 正序与反序均得到 `a=b`、`a≠b` 两组，四组输入的值由原场景逐组校验。其余 1,048 格的状态、路径数、诊断、错误及形状差异字段逐格一致。 [定向复跑](../../.worktree/isla-calib-i8-20261128/output-calib-i8/i-group-final.json) · [候选全矩阵](../../.worktree/isla-calib-i8-20261128/output-calib-i8/candidate-matrix.json) · [逐格对照](../../.worktree/isla-calib-i8-20261128/output-calib-i8/matrix-diff.json)
- 已执行 `cargo fmt`，`cargo fmt --check` 和 `git diff --check` 通过。

长任务通过 scheduler 执行。本机已有 Sail 插件工具链和本任务所用的官方 Z3，因此选择本机工具链会话。矩阵运行器对每条外部命令用 30 秒外限，property 固定 2 线程。最终矩阵和 Rust 验收任务各有 1,500 秒外限。工具版本及 I8 IR 的 SHA-256 仅记录来源。 [工具与 IR 来源](../../.worktree/isla-calib-i8-20261128/output-calib-i8/provenance.txt)
