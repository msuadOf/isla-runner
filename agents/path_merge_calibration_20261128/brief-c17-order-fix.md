# 简报：修 C17——合并把寄存器读移到 RAM 访问之前（sol high，2026-11-29）

## 背景

- [结果](result-calib-order-scan.md)：新场景 C17（`test/path-merge/scenarios/C17-register-ram-order.sail`，`ordered_events = true`）在 B64／B129、缺省／长跑的 8 个合并格 FAIL，4 个关闭格 PASS。`x=1` 臂的规格是 `RAM 读 0x1000 → RAM 写 0x1002 → 读 R`，合并后变成 `读 R → RAM 读 → RAM 写`；`x=0` 臂本来就是 `读 R` 在前。即两臂在不同位置读同一寄存器，汇合后寄存器读被统一放到了前面，丢了各臂自己的相对次序。
- 工作树 `.worktree/isla-calib-order-scan-20261128`，分支 `perf/calib-order-scan-20261128`（已有 `217319fd` 场景、`20ca12e0` 计数、`a082ea31` 测试），在其上继续。

## 步骤

1. 定位：寄存器读事件在区域事务／汇合（`smt/transaction.rs` 的事件迹、`executor/region_engine.rs` 与 `region_engine/join_groups.rs` 的汇合与发布、寄存器读的去重或提升逻辑）中在哪里被合成或去重，使得 `x=1` 臂的读位置丢失。写清是“两臂同寄存器读被当成同一事件合并并取了较早位置”，还是“寄存器读在事务里不按与 RAM 事件的统一序号记录”，或别的。
2. 修复：`ordered_events = true` 时，合并后每个输入在其守卫下看到的事件序列必须与该臂原序列一致（跨种类：寄存器读与 RAM 访问的相对次序）。可选做法：两臂寄存器读位置不同就不当成同一事件，各自带守卫保留在各自位置；不得通过拒绝整个汇合来过测试，除非证明无法表达，并在报告写明。`ordered_events = false` 的行为不变。
3. 先红后绿：C17 8 个合并格转 PASS；加一个两臂同位置读同寄存器的对照，确认仍合成一个事件。
4. 验收：全矩阵 `make -C isla test-path-merge`（从上层运行）除 C17 转 PASS 外逐格一致；`cargo test -p isla-lib`（跳过已知 `i128_to_i64`）；`cargo fmt`。构建目录和矩阵输出可放内存盘以避开共享盘拥堵。

## 规则

- 只在本工作树与本分支改；不改 isarch、STATUS.md、子模块指针，不 push、不 merge；按功能中文提交。
- 不加开关、环境变量或探索限制；不改 Sail 模型；不放宽场景期望。
- 判据不看成功根、路径、终态、叶的数量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-c17-order-fix.md`，中文：先结论，再写根因（文件:行号）、修复、测试、提交号。
