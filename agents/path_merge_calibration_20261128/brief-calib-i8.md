# 简报：校准 2.1——I8 延迟发布到可证明的共同后续（sol high，2026-11-28）

## 背景

- 方案 [plan.md](plan.md) 第 2.1 项与修订节：根把多个组交付成普通任务之后，后续顺序区域无法共同分组。I8 场景期望 2 叶、实得 4 叶，目前是 XFAIL（每种组合 8 格）。
- 修订要求：先确定 I8 的观察位置，再改；动发布路径时补并行交付的对照。
- 场景与运行器：`isla/test/path-merge/`（I8 的 `.sail` 与期望文件、`long.toml`），`make -C isla test-path-merge PATH_MERGE_FILTER='^I8'`。
- 代码基点：isarch `be425348`。并行另有入口拆片（改 `executor.rs` 普通 Call、`region_merge/loop_control.rs`、`region_merge.rs` 出口认证附近）与选边（`join_selection.rs`、`specialize.rs`、`region_engine.rs`、`join_groups.rs`、`memory/sequential.rs`）两路在别的分支，合入时由 Claude 解冲突；尽量少碰这些位置。

## 工作树

`.worktree/isla-calib-i8-20261128`，分支 `perf/calib-i8-20261128`（已由 Claude 从 isarch 建好）。

## 步骤

1. 读 I8 的 Sail 与期望，跑一次现状，写清 4 叶各是什么：哪个根、在哪个 PC 交付成普通任务、后续顺序区域为何没能共同分组。
2. 设计：在同一调用实例、同一后续 PC 内延迟发布，证明旧槽已死后再丢弃，保留与输入相关的返回值和事件。先只覆盖“两个顺序分支”的 I8 形状，不做跨任意任务、跨求解上下文的全局合并。先在报告里写一段方案（改哪个函数、延迟到哪、怎么证明槽已死），再实现。
3. 先红后绿：I8 转 PASS；加一个并行交付（多线程）对照场景或断言，确认延迟发布不改并行交付结果。
4. 验收：全矩阵 `make -C isla test-path-merge`（从上层运行，两种位宽、缺省与长跑配置）中 I8 转 PASS，其余格与基点逐格一致（以基点实测为准；已知 B15 XFAIL、D2 TODO）；`cargo test -p isla-lib`（跳过已知 `i128_to_i64` 一项）；`cargo fmt`。

## 规则

- 只在本工作树和本分支上改；不改 isarch、STATUS.md、子模块指针，不 push、不 merge；按功能中文提交。
- 不加开关、环境变量或探索限制；不写函数名／PC 白名单；不改 Sail 模型；不放宽任何场景期望。
- 判据不看成功根、路径、终态、叶的数量本身；I8 的叶数是该场景的形状期望，按场景文件判定。
- 长任务交 scheduler（节点由 scheduler 定，不钉 preston），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-calib-i8.md`，中文：先结论（I8 是否 PASS、矩阵是否一致），再写 4 叶成因、方案、改动（文件:行号）、测试、提交号。
