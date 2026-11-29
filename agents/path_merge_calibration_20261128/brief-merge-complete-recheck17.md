# 简报：PM 合并完备化分支按"能合并就合并"重判并移植（sol high，2026-11-29）

## 背景

私有分支 `perf/merge-complete-20261125`（共 40 个提交，最后一次 11-26）11-26 决定不合入，依据是两条：

- 2 小时里 3 个写根仍卡在 `clint_store`，完成性没有提升；
- 峰值 RSS 从 21 GiB 升到 31 GiB。

现在这两条依据已经变了：

- `clint_store` 卡点已由 isarch `a491b13c`（拆片时具体化段宽）修掉；
- 用户的原则是"能合并就合并"（语义保持、通用的合并增强缺省合入，放行后暴露的慢是下一个要修的问题，不是拒绝合入的理由）。

isarch 此后已前进 115 个提交，其中部分内容可能已被替代或重复实现。分支记录见 [result-merge-complete.md](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete.md) 和 [复审](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete-review.md)。

## 步骤

1. 工作树 `.worktree/isla-merge-recheck17-20261129`，分支 `perf/merge-recheck17-20261129`，基于 isarch 最新（`f41ed31b` 或之后）。
2. **逐提交盘点**（`git log isarch..perf/merge-complete-20261125`），每个提交归入以下一类：
   - (a) isarch 已有同等实现（写明对应提交）；
   - (b) 已被后续设计取代；
   - (c) 仍是新增能力，应移植；
   - (d) 与现行设计冲突。

   (d) 类写明冲突点，不移植。
3. **移植 (c) 类**：按功能拆成清晰的中文提交，不要一个改动一提交，也不要堆成一个大提交。每个功能先红后绿：用该分支已有的 I3、I7、I8、零编码公告等回归，以及 Rust 单测。
4. **回归**：
   - `make -C isla test-path-merge`，从上层运行，输出放 `output/merge-recheck17-20261129/`。与 isarch 基线逐格对比，基线另开 `.worktree/isla-merge-recheck17-baseline-20261129`。含原生查询计数，差异逐项解释。
   - `cargo test -p isla-lib`，跳过 `i128_to_i64`。
   - `python3 -m unittest discover -s test/path-merge`。
   - `cargo fmt`。
5. **实测**：冻结 SD／LOAD 本机 `-T 32`、600 秒。输入复用 [seg-account14](result-seg-account14.md) 的冻结输入，即 SD `0x0020b023`、LOAD `0x0000b103`。在同一窗口对比基线与候选：
   - 各片各段时刻；
   - 有无错误；
   - 峰值 RSS。

   判据看完成性和墙钟，不看根、路径、叶的数量。

## 规则

- 源码、基线和探针构建都只放 `.worktree/` 下的 git worktree，cargo target 放在 worktree 内。不得把源码复制或 worktree 建到 `/tmp`、`/dev/shm` 等别处；禁止 `/var/tmp`。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型。防御性编程，不做 fallback。
- 并行任务：
  - `native-share15` 改 `smt/finite_domain/`，与本任务可能冲突，盘点时注明重叠文件；
  - `pin-shape13` 和四个 `pin-*16` 改 `test/path-merge/`；
  - `join-2h13` 是长跑，会占机器。

  提交前 rebase 到最新 isarch；短测注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟没有进展就停下汇报。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-merge-recheck17.md`，中文：

- **先写结论**：40 个提交各归哪类、移植了哪些、回归与实测结果、是否建议合入。
- **再写**逐提交表、提交号和证据位置。
