# 循环拆片的挂起与汇合修复

**循环内提前汇合已在 L15 修复并验证。** 两片以具体段数 1、2 进入循环，成功的两段输入在回边后读回首段写入的数据。真实 SD 在首段译址到达程序限时，尚未验证 `@106`、同片后续段 PMP 或 `@298` 汇合。真实 LOAD 已确认在 `@94` 拆片，首段到限未完成。

## 根因与修复

拆片走通用组织者。旧实现只根据区域有回边、内层分支与外层区域同出口，就把当前帧登记为 `pending_branch`。这个挂起帧只有有环组织者能消费。通用组织者收到同 PC 的两片后尝试配对，按出口活跃性处理局部槽。真实 SD 在 `@106` 重新读取译址结果时，所需的 `$42` 已被裁剪。段数槽也可能随提前汇合变成带守卫的多值。 [前次现场](result-loop-split-long.md)

进入有环组织者时显式登记其消费能力。通用组织者里的分片遇到内层有环分支，沿正常嵌套区域入口在本片内推进。进入规划前检查挂起分支已消费。成对汇合核对区域入口对应的函数、调用层和实际出口，函数虚拟出口要求两臂确实执行到各自的 `End`。原有的两臂指令和调用栈匹配继续生效。局部变量裁剪在这些检查通过后进行，已认证切点沿原交付入口。 [挂起条件](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L784) · [有环组织者入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L2062) · [到达检查](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_engine.rs#L391) · [出口配对与活跃性](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_engine.rs#L803)

## 定向与回归

L15 先写 `0x10`，每段先读 RAM。输入高位为 1 时提前返回 `0xff`。其余输入分别走 1 段和 2 段，返回 `0x11` 和 `0x12`。两段输入的实际顺序为写 `0x10`、读 `0x10`、写 `0x11`、读 `0x11`、写 `0x12`。定向场景逐输入核对返回值、地址、字节数、数据和读写顺序，同时核对分段辅助函数收到的实参是具体的 1、2。译址成败仍允许是符号条件，实际回边的段数判断均为具体值。 [L15 规格](../../.worktree/isla-loop-split-20261128/test/path-merge/scenarios/L15-split-loop-shared-exit.sail) · [回边观测](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/l15-green-loop-stats.json)

- 先用只读基点 `5a800d56` 跑定向测试。早期试件在拆出 1、2 后报 `VariableNotFound("$30")`，该试件关闭合并时另遇到整数字段类型问题。将试件字段与实际整数表示对齐后，基点仍尝试在共同出口前配对，在 `segment_range.last` 上拒绝，随后分别继续两片。候选将同一试件的两片推进到共同出口，L15 在缺省／长跑、B64／B129、关闭／递归／平铺 12 格均通过。 [未绑定变量](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/l15-red-missing-variable.log) · [最终试件基点诊断](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/red4-detail.log) · [候选结果](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/green.log)
- `python3 -m unittest discover -s test/path-merge` 22 项通过。`cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。 [Python 日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/python.log)
- `cargo test --locked -p isla-lib` 跳过已指定的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 后通过。库单测 1543 通过、27 忽略、1 项跳过，集成和文档测试通过。第一次加入出口检查时一项异常捕获回归失败。该延续用祖先函数记录的指令构造基帧，实际两臂共用另一份等价的指令数组。修正后按原规则比较实际两臂的指令身份，该回归通过。 [库日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/lib-verified.log)
- 从上层运行 `make -C isla test-path-merge`。基点和候选均退出 0。原有 1248 格的状态、错误、形状与循环能力诊断逐格一致，其中 1228 PASS、12 TODO、8 XFAIL。新增 L15 的 12 格全部 PASS。 [基点矩阵](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/matrix-baseline.json) · [候选矩阵](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/matrix-candidate.json) · [逐格比较](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/matrix-comparison.json)

## 真实指令复验

沿用冻结 RV64D IR、场景配置和指令位。IR 来源记录为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。两项均钉在 `public-4090server` 并使用 `-T 32`。SD 的程序限时为 1200 秒，外限 1260 秒。LOAD 的程序限时为 600 秒，外限 630 秒。实验副本重新使用已有计时探针，并记录选边后的实际 RAM 读取版本。 [SD 参数](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/queue-sd-final.json) · [LOAD 参数](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/queue-load-final.json) · [探针补丁](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/probe.patch)

### SD

`sd x2, 0(x1)`（`0x0020b023`）在 `vmem_write_addr@49` 取得段数候选 1、2、4、8。首片于探针计时 12.072 秒以具体段数 1、段下标 0、RAM 版本 0 到达 `@72`。首段四笔 PTE 读取实际引用的 RAM 版本均为 0，出现于 69.185、285.092、542.436、1163.091 秒。调度器确认运行 1202.649 秒、退出 124，停止原因为 `program-timeout`。本次观察窗口内没有未绑定变量。 [执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/sd-focus.jsonl) · [调度终态](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/scheduler-sd-final.jsonl)

程序止于首段译址。`@106`、写侧 PMP、实际 `Store`、`@231`、回边 `292→72` 和 `@298` 均没有到达证据，因此无法确认这份真实输入上的修复效果、后续段的 RAM 版本和 PMP 耗时。L15 已独立覆盖提前退出、回边、写后读和出口汇合。 [SD 逐轮摘要](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/sd-summary.json)

### LOAD

`ld x2, 0(x1)`（`0x0000b103`）用 `scenario-B-retry.toml` 运行。`vmem_read_addr@94` 在探针计时 10.842 秒到达，拆出 1、2、4、8 四个候选。首片在 11.848 秒以具体段数 1、段下标 0 到达 `@115`，从 `@94` 到首段入口用 1.006 秒。首段三笔 PTE 读取分别在 60.838、304.827、486.587 秒，实际 RAM 版本均为 0。到最后一笔读取为止，首段至少耗时 474.739 秒。调度器确认运行 601.617 秒、退出 124，停止原因为 `program-timeout`。首段完整耗时和 `@277` 汇合均无实测，观察窗口内没有未绑定变量。 [执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/load-focus.jsonl) · [逐轮摘要](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/load-summary.json) · [调度终态](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/scheduler-load-final.jsonl)

## 版本与交付

`perf/loop-split-20261128` 从 `f5e11553` 快进到 `isarch` 基点 `5a800d56`，提交 `76e4bc96` 修复拆片挂起和提前汇合，`130832f3` 保留异常捕获延续的出口配对。构建用 Rust 1.93.1、Sail 0.20.1 和 Z3 `d6c9b4fbb`。`/dev/shm` 触及用户配额，工作树所在磁盘随后出现写入拥堵。最终在独立的 `/tmp` 目录构建和运行，用工作树实验目录保存证据。早期 SD 作业因更新二进制或迁移暂存目录取消。最终两项远端作业均由调度器确认进程已收尾。
