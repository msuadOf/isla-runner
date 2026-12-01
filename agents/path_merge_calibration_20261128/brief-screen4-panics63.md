# 简报：screen4 暴露的 panic 与执行错误（sol high，2026-12-01）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen4-panics-20261201`，分支 `fix/screen4-panics-20261201`，Claude 已建好，基于 isarch `e91f33ee`。
- **可写范围**：只能写这个工作树、它的分支和 `scheduler/runtime/`，其他位置都是只读，不要设法绕过。
- **报告与产物**：一律写进工作树的 `codex-out/`。
- **构建或运行前**：在同一条命令里先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 shell 的 here-document；建工作树、rebase、合并。

## 背景

[clause-screen4](result-clause-screen4.md) 在最新主线上暴露了以下崩溃和错误。上一轮 screen3 里，这些 clause 要么完成，要么只是到限。复现用 `python3 output/clause-screen4-20261201/scripts/repro.py <clause> 120`，脚本在主仓库，可读，输出改写到 `codex-out/`。

| clause | 错误 | 位置 |
| --- | --- | --- |
| MVVCOMPRESS | panic：`entered unreachable code: 汇合只定义值、守卫和连接` | `isla-lib/src/primop_util/merge_terms.rs:35:18`（`MergeTerms::expression_sort`；join-relocate51 曾在组合场景中见到同类崩溃） |
| MASKTYPEI | panic：缓存路径签名重复 | `isla-lib/src/executor/path_cache/validate.rs:823:9` |
| VXTYPE | panic：`no entry found for key` | `isla-lib/src/smt/no_smt.rs:425:37` |
| VIOTA_M | 执行错误：`prefix_popcount output width Symbolic(...)` | `extensions/V/vext_mask_insts.sail:333:15` |
| VFUNARY0 | 执行错误：`Error: push canceled` | `execute@26223`，`extensions/V/vext_fp_insts.sail:418:2` |
| NITYPE、NVTYPE、NXTYPE | 不支持：`Symbolic (bit)vector length in get_slice_int` | `prelude/prelude.sail:139:32` |

## 要做的

逐项完成以下步骤：

1. 用最小复现定位根因，给出文件:行号，判断是不是近期合入引起的，例如符号位宽承载、内层汇合提前、断言分流、抽象事件带守卫等改动。
2. 修复必须保持语义，并符合"全部能合并"原则：
   - 原语遇到符号位宽或符号值，按已有的"带守卫宽度承载"或"按值局部拆分"机制处理，不能退回拒绝合并；
   - 内部一致性错误（unreachable、重复签名、缺 key）要找出真正的根因，不能吞掉错误。
3. 每项先写 Rust 红测，能用 Sail 最小场景复现的，补一个带 `join_probes` 和逐输入期望的场景。
4. 验收：
   - 以上 8 个 clause 跑 120 秒档不再报这些错误；与 isarch 同机同时对照，按多指标比较（同工作量耗时、完成性、RSS、原生查询）；
   - 全矩阵（6–8 片并行，只构建一次）不得新增 FAIL；
   - 库测试通过。

## 规则

- 一个修复一个提交，实现和测试放在同一个提交里，说明用 `fix(<英文模块>): 中文描述`。交付前把中间提交整理好。
- 不加开关、环境变量；不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- 长任务交给 scheduler，节点优先 4090，不指定 preston，`-T 32`。不留脱离会话的进程，结束前确认 controller 都已退出。单步 30 分钟没有进展就停下汇报。
- 并行任务 stack-overflow63 也在改执行器，修复方向不同。
- 报告写到 `codex-out/result-screen4-panics63.md`，中文，专业词汇保留英文。先写结论，再逐项写根因、修法、测试、证据和提交号。
