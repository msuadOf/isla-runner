# 简报：循环拆片的片间并行（Astra 方案第二部分 B1／B2）（sol high，2026-11-29）

## 背景

- 真实 SD 写根拆成 n=1/2/4/8 四片后，四片在同一 worker 上串行推进（[长测](result-loop-split-long.md#串行原因)）。Astra 已给出实施方案：[plan-loop-split-parallel-astra.md](plan-loop-split-parallel-astra.md) 第“二、片间并行：固定组织者，按原逻辑顺序导入”节（派工 B1、B2），以及其中的测试清单。**照该方案实施**，方案中的文件:行号以 isarch `5a800d56` 为准，现 isarch 为 `9287f43d`，行号需重新核对。
- 另有 `slice-cost` 任务在 `.worktree/isla-slice-cost-20261129` 改单片内的递归层级拆片（可能改 `ir/regions/loop_control.rs`、`executor/region_merge/loop_control.rs`），本任务尽量把改动放在并行调度与交付侧（`executor/region_arm.rs`、`executor/region_merge/parallel_arms.rs`、`smt/arm_replay.rs`、`concrete_consumer` 的 `LoopControl` 分派），减少重叠；合入时由 Claude 解冲突。

## 步骤

1. 工作树：新建 `.worktree/isla-slice-parallel-20261129`，分支 `perf/slice-parallel-20261129`，基于 isarch（`git -C isla worktree add -b perf/slice-parallel-20261129 ../.worktree/isla-slice-parallel-20261129 isarch`）。
2. 按方案 B1：把已认证的每个控制值候选变成可领取的 `LoopSlice` 工作，保持与串行同形的二分树与逻辑路径，冻结时机、成本策略照方案；线程占满、预算、Force 等不允许时保留原串行。
3. 按方案 B2：交付协议与导入事务（带守卫的 RAM 读写事件与版本、延迟断言／出口义务、错误前沿、符号重命名、祖先回滚与取消撤销）。
4. 先红后绿测试：方案测试清单全部落实——并行与串行逐输入返回值、条件 RAM、事件顺序、错误与断言一致；1 线程与多线程对照；取消与回滚。L 组（尤其 L2、L4、L5、L10、L12、L13、L15）在多线程下与串行一致。
5. 复验：真实 SD（冻结输入同前，`public-4090server`、`-T 32`，探针同前）600／630 秒：确认各片由不同 worker 领取并行推进，记录四片首段写侧 PMP 时刻，与串行基点（isarch `9287f43d`）同节点同时对照。数据够判断即取消。
6. 回归：全矩阵 `make -C isla test-path-merge`（从上层）逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，按功能拆。
- 不加开关、环境变量或探索限制；不改 Sail 模型；不写函数名／PC 白名单。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建可放 `/tmp` 独立目录，用完删。
- 方案某处不可行时，写进报告并按最接近方案意图的做法推进；需要改区域事务或汇合协议的大改动先写方案再停下。

## 汇报

`agents/path_merge_calibration_20261128/result-slice-parallel.md`，中文：先结论（是否并行、SD 四片墙钟对照），再写实现（文件:行号）、测试、提交号。
