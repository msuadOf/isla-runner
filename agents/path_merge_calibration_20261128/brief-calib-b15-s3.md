# 简报：校准 B15（透明异常包装转发）与 S3（多正宽回到共同后续）（sol high，2026-11-28）

## 背景

- 方案 [plan.md](plan.md) 第 0.3 项与修订节：
  - **B15**：透明的异常包装（函数只把内层抛出的异常原样转发，外层只捕获 E、F 未捕获）在合并下没有按期望形状交付，目前 XFAIL（每种组合 8 格）。
  - **S3**：多个正宽在原语处展开后应回到共同后续再合并，作为独立交付；目前没有场景或场景未达标，先确认现状。
- 场景与运行器：`isla/test/path-merge/`，`make -C isla test-path-merge PATH_MERGE_FILTER='^B15'`。
- 代码基点：isarch `be425348`。并行另有入口拆片（改 `executor.rs` 普通 Call、`region_merge/loop_control.rs`、`region_merge.rs` 出口认证附近）、选边（`join_selection.rs`、`specialize.rs`、`region_engine.rs`、`join_groups.rs`、`memory/sequential.rs`）、I8 延迟发布三路在别的分支，合入时由 Claude 解冲突；尽量少碰这些位置。

## 工作树

`.worktree/isla-calib-b15-s3-20261128`，分支 `perf/calib-b15-s3-20261128`（已由 Claude 从 isarch 建好）。

## 步骤

1. B15：跑现状，写清实际交付形状与期望的差（哪一层的异常没被转发成同一汇合、在哪个函数／PC 分开）。找出根因后修，先红后绿让 B15 转 PASS。
2. S3：检索现有场景是否覆盖“多个正宽在原语处展开后回到共同后续”。没有就按 `isla/test/path-merge/` 现有格式写一个最小 Sail 场景（写清逐输入规格：返回值、写的地址／宽／数据／次序），今天做不到就标 XFAIL 并写当前路径与原因；能修则修。两件事分开提交。
3. 验收：全矩阵 `make -C isla test-path-merge`（从上层运行，两种位宽、缺省与长跑配置）中 B15 转 PASS、S3 新场景 PASS 或带原因的 XFAIL，其余格与基点逐格一致；`cargo test -p isla-lib`（跳过已知 `i128_to_i64` 一项）；`cargo fmt`。

## 规则

- 只在本工作树和本分支上改；不改 isarch、STATUS.md、子模块指针，不 push、不 merge；按功能中文提交。
- 不加开关、环境变量或探索限制；不写函数名／PC 白名单；不改 Sail 模型；不放宽任何场景期望。xfail 只用于形状差距，崩溃、超时、性质失败一律 FAIL。
- 判据不看成功根、路径、终态、叶的数量本身；场景的形状期望按场景文件判定。
- 长任务交 scheduler（节点由 scheduler 定，不钉 preston），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-calib-b15-s3.md`，中文：先结论，再分 B15、S3 写成因、修复（文件:行号）、测试、提交号。
