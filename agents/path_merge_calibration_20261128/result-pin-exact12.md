# 六个路径合并场景的精确判据（2026-11-29）

首次定向运行覆盖 B64、B129 的默认与长跑配置，共 72 格，全部 PASS。六个场景的 Sail 执行体逐字一致。判据需要的切片断言和读值 ITE 由现有详细诊断导出。运行结果符合从 Sail 推出的期望，生产执行逻辑无需修复。

| 场景 | 从 Sail 和当前验收配置推出的期望 | 首次定向结果 |
| --- | --- | --- |
| C17 | `x` 分别为 0、1 时，读寄存器和访存的顺序不同，但返回值都是 `0xa735`。off 的两条路径各覆盖一个输入、各零条汇合记录。recursive、flat 都应在同一处汇合，各一条路径覆盖两个输入、各一条汇合记录。 | 12 格 PASS |
| I1 | `a=0` 才进入 `z` 分支，`z` 的两臂分别携带字符串 `p`、`q`，在禁止合并不同具体值的配置下，内层 `prop@30` 恰一次 `IncompatibleState`。外层把所有带 `p` 的到达项并为一组，`q` 单独完成。 | 12 格 PASS |
| I2 | `c` 两臂都是 `p` 且先汇合，`b=1` 引出的 `q` 在 `b` 层 `prop@49` 与 `p` 不兼容。分离后的 `q` 续接到 `a` 层，又在 `prop@36` 遇到 `p`，两处各恰一次 `IncompatibleState`。外层 `d` 的分组由既有守卫形状继续核对。 | 12 格 PASS |
| I5 | `a=0` 时在 `bits_str(a)` 之前只完成一次由 `b` 触发的汇合。延后模式在 `prop@41` 需要模型时恰一次 `UnknownDeferredMode` 固化，固化一条记录。只有覆盖 `a=0` 两种 `b` 的终态收到该记录，覆盖 `a=1` 的终态为零。外层根区域 `prop@15` 只启动一次。 | 12 格 PASS |
| I6 | Sail 先登记独立的 `scratch != 0`，再登记 `x != 0xff`。两个 `x == 0x12` 条件各有一个合并区域出口，property 保存终态还有一次出口可行性检查。三个出口都用到 `x`，各恰保留 `x != 0xff`、移除 `scratch != 0`。完整路径仍保留独立前提。 | 12 格 PASS |
| L6 | `x[0]=1` 独立选择唯一的成功读写。成功臂对 `0x3000` 执行一次一字节符号读，值依赖中恰一个数据 ITE，`x[1]=0` 为 `0x11`，`x[1]=1` 为 `0x22`。失败臂没有访存。已定 ITE 引用、不完整读样本均为零。 | 12 格 PASS |

[首次定向结果](../../output/pin-exact12-20261129/candidate-targeted/scenarios.md) · [I2 拒绝日志](../../output/pin-exact12-20261129/candidate-targeted/I2-four-level-middle-incompatible/B64-default/recursive.log) · [I5 固化日志](../../output/pin-exact12-20261129/candidate-targeted/I5-prefix-kept-after-midregion-failure/B64-default/recursive.log) · [I6 切片日志](../../output/pin-exact12-20261129/candidate-targeted/I6-coi-independent-assertion/B64-default/recursive.log) · [L6 读取日志](../../output/pin-exact12-20261129/candidate-targeted/L6-decided-merge-condition/B64-default/recursive.log)

## 判据实现

- C17 和 I5 沿用逐输入 Z3 重放得到路径分组，并按多重集合比较每组的汇合记录数。C17 保留原有按输入核对的跨种类事件序列。 [完成路径核对](../../.worktree/isla-pin-exact12-20261129/test/path-merge/run_scenarios.py#L506)
- I1 和 I2 逐条登记所有内层局部失败的函数、IR PC 和原因，额外或重复的拒绝都会改变多重集合。I5 核对唯一固化记录的起点、失败点、原因和条数，并检查启动记录与固化记录属于同一次区域尝试。IR PC 对应生成 IR 中的 `z`、`b`、`a` 条件跳转及 `bits_str` 调用处。 [局部拒绝](../../.worktree/isla-pin-exact12-20261129/test/path-merge/run_scenarios.py#L652) · [前缀固化](../../.worktree/isla-pin-exact12-20261129/test/path-merge/run_scenarios.py#L661)
- I6 读取已有查询诊断中新增的删留断言正文，逐次核对三次出口切片。断言与终态中的原输入和独立前提绑定，再用 L7 的 Z3 异或反例检查证明两条断言等价于期望。证明只加载声明，避免原前提使错误断言通过。 [切片判据](../../.worktree/isla-pin-exact12-20261129/test/path-merge/run_scenarios.py#L676) · [切片诊断](../../.worktree/isla-pin-exact12-20261129/isla-lib/src/smt/coi.rs#L154)
- L6 复用原有实际读样本计数和 ITE 依赖遍历，检查符号读的地址与宽度、唯一 ITE 的两臂常量和高位选择条件。Sail 头部逐输入登记成功路径的写后读序列，失败输入的访存列表为空。 [读值判据](../../.worktree/isla-pin-exact12-20261129/test/path-merge/run_scenarios.py#L711) · [ITE 诊断](../../.worktree/isla-pin-exact12-20261129/isla-lib/src/smt/loop_observations.rs#L201)

## 回归

使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 5.4.0（`d6c9b4fb`）。基线与候选各有独立的构建目录，结果都写入数据盘。复用本机共享 scheduler 队列，因为本机已有 Sail、Dune 和约定版本的 Z3，且可从隔离工作树的上层直接运行 Make。矩阵任务的命令限时 900 秒、调度外限 930 秒。初次单独启动 controller 未进入测试，改用现有队列完成调度。 [基线队列参数](../../output/pin-exact12-20261129/baseline-batch.json) · [候选队列参数](../../output/pin-exact12-20261129/candidate-batch.json)

首次定向通过后，复核把 I6 的删项进一步绑定到完整路径中的同一个独立前提。最终 I6 定向复跑 12 格 PASS。保留条数和常量、将 I6 的删项换成独立前提之外的符号时，判据拒绝。将 L6 ITE 选择位改为低位时，Z3 等价检查也拒绝。 [I6 定向复跑](../../output/pin-exact12-20261129/final-i6/scenarios.md) · [反向检查](../../output/pin-exact12-20261129/negative-checks.log)

- 基线和候选都从上层执行 `make -C isla test-path-merge`。两版各 1,284 PASS、12 TODO。六个场景之外的 1,224 格逐格核对状态、路径数、错误、形状差异、能力判据和诊断。L9 的 12 格诊断携带绝对源码路径，换算成工作树相对路径后也一致。 [基线矩阵](../../output/pin-exact12-20261129/baseline/results.json) · [候选矩阵](../../output/pin-exact12-20261129/candidate/results.json) · [逐格比较](../../output/pin-exact12-20261129/matrix-comparison.json) · [六个场景的 IR 来源](../../output/pin-exact12-20261129/ir-provenance.txt)
- 候选完整矩阵在 I6 最后一次收紧之前启动。用最终判据重放该矩阵中 I6 的 8 个合并格，全部 PASS。 [完整矩阵的 I6 重放](../../output/pin-exact12-20261129/final-i6-matrix-replay.log)
- 候选组合任务在矩阵完成后，于库测试阶段触发 900 秒命令限时，退出 124。库测试独立重跑，命令限时 300 秒、调度外限 330 秒，退出 0。`cargo test --locked -p isla-lib -- --test-threads=12 --skip i128_to_i64` 的库单测 1,565 通过、27 忽略、3 项按名称跳过，集成与文档测试通过。 [独立重跑日志](../../output/pin-exact12-20261129/candidate-lib.log) · [调度终态](../../output/pin-exact12-20261129/scheduler-final.json)
- `python3 -m unittest discover -s test/path-merge` 共 22 项通过。执行了 `cargo fmt`、`cargo fmt --check` 和 `git diff --check`。 [Python 日志](../../output/pin-exact12-20261129/candidate-python.log)

## 提交

分支 `perf/pin-exact12-20261129` 提交前重放到当时最新的 isarch `6f3df128`。判据和诊断提交为 `30ef4849`，无需生产行为修复提交。数据盘上的临时构建目录和基线工作树已清理，保留候选工作树和回归证据。
