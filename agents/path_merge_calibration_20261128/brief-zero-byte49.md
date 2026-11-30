# 简报：零字节写在普通执行中 panic（sol high，2026-12-01）

## 现象

回归场景 `test/path-merge/scenarios/merge-failures/zero-byte-store` 在 isarch `c37fa0d7` 上有 12 格 FAIL：两种位宽 × 两套配置 × 三种模式。

- x=1 的臂向顺序 RAM 写 0 个字节。
- 推演正确报出 `StateEffect/ZeroByteWrite` 并回滚。
- 回滚后，普通执行回放这次写入时 panic。关闭路径合并（off 模式）也能独立复现，所以这是执行器本身的缺陷，与合并无关。
- 运行日志：`output/failure-scenarios44-20261201/zero-byte-store-B64-default-off.log`；场景说明见 [result-failure-scenarios44.md](result-failure-scenarios44.md)。

## 要做的

1. 从日志定位 panic 的位置（文件:行号）和触发条件。
2. 修复。语义按 Sail：零字节写不改变任何字节、照常返回，后续执行继续。是否产生一条零长度写事件，按 Isla 现有对写事件的约定处理，在报告里写明取舍。
3. 检查读侧有没有同类问题（零字节读），一并修掉。

## 验收

- `zero-byte-store` 的 12 格全部 PASS，按场景里已写死的期望；不得改动期望。若确认期望违背 Sail 语义，先在报告里写明理由。
- 全矩阵其余各格逐格一致。
- `cargo test -p isla-lib -- --skip i128_to_i64` 通过；`cargo fmt`。
- 先写红绿单测。

## 规则

- 工作树 `.worktree/isla-zero-byte49-20261201`，分支 `perf/zero-byte49-20261201`，基于 isarch 最新头，用 git worktree，不复制源码。
- 一个提交，说明用 `fix(...)`：中文描述；代码和提交说明里不出现计划编号或任务名。
- 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；不加开关、环境变量；不改 Sail 模型。
- 长任务交给 scheduler，不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- 报告：写到 `agents/path_merge_calibration_20261128/result-zero-byte49.md`，中文。先写结论，再写实现（文件:行号）、测试和提交号。
