# 简报：把六个结果确定的场景的宽松判据写死为精确期望（sol high，2026-11-29）

## 背景

用户要求（2026-11-29）：结果完全确定的回归场景，预期形状和数量必须写死，实测必须完全一致，有偏差就是缺陷；不能用"至少一个""> 0""任意"这类宽松判据。[l7-exact 报告](result-l7-exact.md)的盘点列出了六个场景：

| 场景 | 现判据 | 应写死的期望 |
| --- | --- | --- |
| C17 跨种类事件顺序 | 每个输入的事件序列精确；合并只要求至少一个汇合记录，未填完成路径数 | off 两条，各覆盖一个 `path_x`；recursive／flat 各一条，覆盖两个输入，恰一个汇合记录 |
| I1 内层不兼容 | 任意内层 `IncompatibleState` 局部拒绝 | `prop@30` 恰一次目标拒绝 |
| I2 四层中间不兼容 | 任意内层 `IncompatibleState` 局部拒绝 | `prop@49`、`prop@36` 各恰一次目标拒绝 |
| I5 固化前缀 | 一次 `UnknownDeferredMode` 固化，`fixed_records > 0`，至少一条终态记录数不小于固化数 | `prop@41` 固化恰一条；`path_a=0` 的终态恰收到一条，另一条终态为零 |
| I6 出口约束锥 | 任一次切片 `removed > 0` | 每次出口可行性切片恰删一个独立的 `scratch != 0`、恰留一个 `x != 0xff`；当前配置每格恰三次出口切片 |
| L6 RAM 选边 | 已定 ITE 引用数为零，样本只要求非空 | 合并模式恰一次 `0x3000` 一字节符号读；定义中恰保留一个由 `path_x[1]` 选择 `0x11／0x22` 的数据 ITE；已定引用与不完整样本均为零 |

## 步骤

1. 工作树 `.worktree/isla-pin-exact12-20261129`、分支 `perf/pin-exact12-20261129`，基于 isarch 最新（`6f3df128` 或之后）。
2. 对每个场景，先**从 Sail 源码与语义独立推出**精确期望（上表是盘点给的候选，须逐条核对是否就是语义上唯一正确的结果，而不是"当前实现恰好的输出"）。若推出的期望与上表不同，以语义推导为准并在报告写明理由。
3. 在 `test/path-merge/run_scenarios.py` 与各场景 `.sail` 头部，把宽松判据换成精确判据（恰好次数、恰好站点、恰好形状），复用 L7 已加的精确比较设施（`round_guard` 的多重集合核对与 Z3 等价证明等），不另造平行机制。
4. 跑这六个场景：若实测与精确期望不一致，**不放宽判据、不标 XFAIL**，记为 FAIL，查清偏差来源；偏差若是实现缺陷且修法明确、局部，在同一分支修（单独提交）；修法涉及面大的，停下写进报告由 Claude 定夺。
5. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`），除这六个场景的判据变化外逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，判据与代码修复分开提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型的语义（场景 `.sail` 只改判据头部）。
- 并行任务 `coi-prune11`（`smt/finite_domain/`）、`join-check10`（只读长跑）、`clause-screen2`；提交前 rebase 到最新 isarch。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放独立临时目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-pin-exact12.md`，中文：先结论（六个场景各自写死了什么、哪些一次通过、哪些暴露偏差及如何处理），再写判据实现（文件:行号）、修复（如有）、测试、提交号。
