# 简报：循环拆片推迟到首个依赖段宽处，四片共享首段译址（sol high，2026-11-29）

## 背景

- 实施方案已由 Astra 给出：[plan-loop-split-parallel-astra.md](plan-loop-split-parallel-astra.md)，**第一节与“派工 A”第 1–6 步**。本任务只做派工 A，不做片间并行（B1–B3）。
- 现状（isarch `d995a40c`）：真实 SD 在 `vmem_write_addr@49` 按 n∈{1,2,4,8} 拆片，四片依次从头执行首段。首段的 `@94 translateDataAddr`（含 `pt_walk`、5 笔 PTE、1 字节 PMP）与段宽无关，却执行四遍。而且越靠后的片前缀越大：首段译址 `n=1` 54 秒，`n=2` 93 秒，`n=4` 241 秒（[seg-carry3](result-segment-carry3.md)）。共享后，这段译址只在拆片前以小前缀执行一次。
- 并行任务 `history-cost4` 正在改前片断言的前缀消费者与段边界缩写（`smt/finite_domain/`、`smt.rs`、可能还有 `executor/region_merge/loop_control.rs` 的缩写部分）。本任务的主要改动在 `ir/regions/loop_control.rs`（静态选址）和 `executor/region_merge/loop_control.rs`／`executor.rs` 的拆片接入；**不改 `smt/finite_domain/`**。必须改 `executor/region_merge/loop_control.rs` 的缩写相关代码时，在报告写明。

## 步骤

1. 工作树 `.worktree/isla-shared-prefix5-20261129`、分支 `perf/shared-prefix5-20261129`，基于 isarch `d995a40c`。
2. 按方案派工 A 第 1–6 步实施，要点：
   - **静态选址**：沿定义追踪找出首轮中“全部实参在各片守卫下都等于同一个公共表达式”的首个调用（SD 即 `@94`），作为延后拆片的边界；选址靠 IR 操作、控制流、效应摘要和实参关系，不靠函数名、PC。方向未知、倒序下标改变地址、证明失败时沿用现有早拆。
   - **运行时**：新增随帧的 `PendingLoopSplit`（调用实例、首轮身份、控制值原绑定、有序候选与绝对守卫、派生槽恢复表达式、边界），实现符号收集、重命名、帧冻结／恢复；只在所属调用实例触发一次。
   - **共同执行**：在原入口保存点下，以父条件与全部候选的并集为守卫执行前缀，保留一次 RAM／TLB／寄存器效应；首版遇到无法交付的多前沿或切点时，撤销试行并从原入口早拆一次，不反复尝试。
   - **到边界拆片**：每个候选取“当前到达条件 ∧ 原候选守卫”，在该候选下恢复 `n, first, last, step, i, bytes` 等活跃控制槽；不重做已执行的读、译址、页表更新；恢复不了就回滚早拆。
   - 不加开关、白名单、探索限制；不改 Sail 模型。
3. **先红后绿**：在 `test/path-merge` 加 Sail 场景，或在 Rust 单测中构造：循环入口按段数拆片，首轮先调用一个与段数无关、会读表的函数，再做与段宽相关的写。断言：该函数只执行一次（读表事件计数为 1），各片后续行为与早拆逐输入一致；另测倒序方向或证明失败时回退早拆。L 组现有场景必须不变。
4. **复验**：冻结 SD（输入、探针沿用 `.worktree/isla-seg-carry3-20261129/artifacts/` 的配置），`public-4090server`、`-T 32`，程序限时 1200 秒、外限 1260 秒。记录：共享前缀的耗时；拆片后各片到首个段宽相关写的时刻；`n=4`、`n=8` 首段完成时刻；`@298` 汇合。与 `d995a40c` 同节点对照（可同一调度项并跑）。冻结 LOAD 600／630 秒同样记录。数据够判断即取消。
5. **回归**：全矩阵 `make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致或仅新增场景 PASS；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。**不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`**，记录只写本任务的报告文件，由 Claude 汇总。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建可放 `/tmp` 独立目录，用完删。
- 有限的带守卫具体值集合不是需要停止汇报的无界循环；次数为不透明符号且无法证明有限的循环，停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-shared-prefix5.md`，中文：先结论（选出的边界、共享是否生效、`n=4`／`n=8` 首段时刻、`@298`、LOAD），再写实现（文件:行号）、测试、提交号。
