# 简报：3.1 有限域锚点扫描拿到首个上界即停（sol high）

工作树：`.worktree/isla-anchor-first-bound-20261128`，分支 `perf/anchor-first-bound-20261128`，基点 isarch `e9cec8de`。

## 依据（Claude 已定方案）

[锚点测量](result-anchor-scan-measure.md)：LOAD 600 秒里最慢的 5 次 `compute_finite_domain` 入口（`vmem_utils.sail:193`，各 52–66 秒）都是**第 1 个锚点（目标符号本身，BFS 0 层）就给出最终值集**，其余约 1,265 个锚点全部返回 `Unknown`，占入口 99.9% 时间。24 次完整入口中 21 次第 1 个锚点即命中；延后模式的交集只缩小过 2 次，都在不足 1 秒的入口。

## 改法

`isla-lib/src/smt/finite_domain.rs` 的 `compute_finite_domain`（约 619 行）：锚点循环里第一次拿到 `Bounded` 就立即返回该值集（`Known` 已是立即返回），删掉“取更小上界／取交集”的后续扫描逻辑及其注释。末尾无任何锚点上界时的 `exact` 分支保持不变。

正确性：每个锚点的投影结果都是全部可行值的超集（现有注释“各锚点都覆盖全部可行值”）。提前停下只可能让上界比原来大，仍然是超集；调用方按候选拆分后会逐个检查，多出的不可行值被排除，最终路径集合不变。先核对所有调用方（`concrete_length`、`sym_bits.rs:13` 等，`rg compute_finite_domain\|finite_domain(` 找全）确实只把结果当“可能取值的超集”使用，没有调用方依赖“最小上界”或“交集”来保证正确性；若发现依赖，停下写进报告，不要硬改。

## 测试

- TDD：先加一个单测，构造目标符号本身有 bounds、其上游有大量带 bounds 的锚点的前缀，断言入口只投影 1 个锚点（用现有测试计数手段或 `#[cfg(test)]` 计数器，参照 `SPLIT_RECOMPUTATIONS` 的写法），结果值集正确。
- 现有依赖“交集”或“取更小上界”的单测若失败：判断它断言的是语义（最终路径／取值正确）还是实现细节（值集最小），实现细节类的按新行为改期望并在提交说明里逐个写明，语义类失败则停下汇报。
- `cargo fmt --check`；`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`；`cargo test -p isla -- --test-threads=8`（工作树根链接 `rv64d.ir`：`ln -s /data1/baiyifan/workplace/isla-runner/.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir rv64d.ir`，不提交该链接）；`make -o build-isarch solve-MRET -j 8 THREADS=8`。

## 测量

- LOAD 600 秒同窗对照：基线 isarch `e9cec8de` vs 候选，同一 `merge2h-load` 冻结输入与配置（来源同 [锚点测量](result-anchor-scan-measure.md)），release，`-T 64`，程序限时 600 秒，外限 690 秒，走 scheduler 同时起跑。报：成功根数、未完成路径数、整场 CPU、峰值 RSS、`compute_finite_domain` 入口墙钟分布（最慢 5 次前后对比）、共同收尾根逐根结果是否一致、发布签名。
- 若最慢入口降到 1 秒以内，接着跑 LOAD 7200 秒（程序限时 7200 秒，外限 7290 秒），只跑候选，看能否在 2 小时内完成完整 DAG（无错误、无 panic、无未完成路径）；完成后对发布的每个叶各导出一个样本跑 `--check-samples`。
- STORE 不必跑长测；跑一次 300 秒短测确认无回退（成功根数不少于基线同窗）。

## 硬性规则

- 中文提交、中文注释；TDD；`cargo fmt`；防御性编程，不加 fallback；不新增开关、不用环境变量做配置（内部优化原生合入）。
- 只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针；可在本私有分支按功能提交。
- `TMPDIR=/data1/baiyifan/tmp-codex`；产物全放 `/data1`；`CARGO_TARGET_DIR` 用本工作树 `target`；建议 `CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1` 省空间。/data1 用户配额紧，遇 `Disk quota exceeded` 先清本工作树可重建产物再重试，不删别处文件。
- Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler 提交，在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息里写明还有哪些进程在跑、结果写到哪。节点选择全交给 scheduler。
- 单步 30 分钟无进展就停下写明卡点。不要过度测试。报告控制在 300 行以内，原始大表放 artifacts 只给链接。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-anchor-first-bound.md`：先结论（改了什么、调用方核对结论、600 秒对照表、2 小时结果），再给遗留问题。
