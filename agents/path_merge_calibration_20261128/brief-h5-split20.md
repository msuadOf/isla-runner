# 简报：循环控制量来自调用结果的元组字段时也要按值拆片（H5，sol high，2026-11-29）

## 问题

[pin-hil16](result-pin-hil16.md) 在 H5 的 8 个合并格里发现，循环没有按段数拆开。H5 的写法是 `let ('n, 'bytes) = split(low)` 返回一个元组，段数 `'n` 作为 `prop` 内联 `repeat` 循环的上界。期望与实测：

| 观测 | 期望 | 实测 |
| --- | --- | --- |
| 段数入口 | 1、2、4 各一次 | 只进入一次，段数为符号值 |
| 以符号值判断循环是否继续 | 0 次 | 3 次 |

每个输入的结果都正确。对照 L2：L2 把段数作为形参传给 `write_segments`，能正确拆成三支。

初步定位：`isla-lib/src/ir/regions/loop_control.rs` 的 `Term::source`、`source_for`，以及 `executor/region_merge/loop_control.rs` 的 `call`。普通加一计数的上界来源追踪只识别形参，以及形参加减常量；H5 的上界来自调用结果的元组字段，没有被识别。

真实指令 `vmem_write_addr`／`vmem_read_addr` 同样由 `split_misaligned` 返回 `(n, bytes)`，因此这一修复要做成通用的。

## 目标与技术路径

1. 工作树：`.worktree/isla-h5-split20-20261129`，分支 `perf/h5-split20-20261129`。基于集成分支 `perf/pin-integrate-20261129` 的最新提交。该分支含运行器判据，以及 A–L 各组写死的期望，H5 的期望已写好。
2. 扩展循环控制量的来源追踪：上界或计数初值来自以下几种情况时，与形参同等对待，即识别为"已证明有限值域、且决定展开结构的控制量"，在循环入口按具体值拆片：
   - 调用返回值，含元组和结构体的字段投影；
   - 经 `let` 解构得到的局部变量；
   - 以上两者再加减常量。

   复用现有的有限域判定和拆片入口，不另建平行机制。不按函数名或模型名特判。
3. 不变量：
   - 只在值域已证明有限时拆片；
   - 数据量仍带守卫合并；
   - 拆片后各支的轮数为具体值；
   - 循环出口重新汇合。
4. 先红后绿：
   - H5 的 8 个合并格从 FAIL 转为 PASS：入口 [1,2,4]，符号循环判定 0 次，各轮（下标，段数）与期望一致；
   - 补一个 Rust 单测，覆盖"上界来自调用结果的元组字段"。
5. 回归：
   - 在集成分支上跑 `make -C isla test-path-merge`，从上层运行，输出放 `output/h5-split20-20261129/`。除 H5 外逐格一致，原生查询计数也要一致。
   - `cargo test -p isla-lib`，跳过 `i128_to_i64`。
   - `python3 -m unittest discover -s test/path-merge`。
   - `cargo fmt`。
6. 实测：冻结 SD／LOAD（输入见 [seg-account14](result-seg-account14.md)），本机 `-T 32`，限时 600 秒。只看两件事：拆片位置与片数是否不变，墙钟是否不变差。

## 规则

- 源码与构建一律用 git worktree，不复制源码；cargo target 放在 worktree 内；有里程碑才提交，中文提交说明。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型。
- 并行任务：
  - `native-share15`：改 `smt/finite_domain/`；
  - `merge-recheck17`：盘点移植中，可能触及执行器；
  - `seg-scope19`：只读；
  - `clint-load18`、`vec-errors18`、`float-sym18`、`vec-loop18`。

  提交前 rebase 到集成分支最新。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-h5-split20.md`，中文：先写结论（修了什么、H5 是否转 PASS、矩阵与实测结果），再写实现（文件:行号）、测试和提交号。
