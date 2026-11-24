# 简报：符号标量统一入口与 P-F 改为缺省开

工作树：从 Isla `isarch`（当前 `3db6b6bf`）新建 `.worktree/isla-defaults-20261124`，分支 `perf/defaults-on-20261124`。

## 为什么
1. STORE 同等配置重比（`result-store-600-same-config.md`）发现：当前版在**没带** `--symbolic-scalar-resolver=true` 时，约 275 秒就在页表遍历阶段耗尽线程栈（退出 134）。现场抓取（`.worktree/isla-load2h-20261124/artifacts/store-trace/trace.log`）：调用环为 `execute_region → concrete_consumer → retry_region → concrete_values::retry → run_loop → advance_arm → execute_region`，嵌套 74 层、共 1548 帧，走的是旧的“具体化重试”路径。带上符号标量统一入口（`symbolic_scalar_resolver = true`）后 LOAD、STORE 的 600 秒和 2 小时运行都没有这个问题。
2. 项目原则是“能合并的都合并，缺省开，不按短测指标关”。符号标量统一入口（阶段 1）已经过整库、Sail I1–I5 和 LOAD 2 小时验证。P-F（循环折叠 `loop_fold_shapes` + 历史释放 `prefix_compact`）在 LOAD 600 秒四臂对照里与基线持平（`result-load-pfpg-600.md`：合并尝试相同，PMP 循环记录约 20 万降到 648，内存略低）。

## 要做的
1. 把 `symbolic_scalar_resolver`、`loop_fold_shapes`、`prefix_compact` 三个配置项的**缺省值改为 true**（`isla-lib/src/config/path_merge.rs` 默认实现约第 175 行一带、`isla-lib/src/config.rs:2892` 的构造；CLI `--symbolic-scalar-resolver`、`--region-loop-fold-shapes`、`--region-prefix-compact` 的帮助文字“默认关闭”同步改为“默认开启”，`src/isarch/region_options.rs:27` 一带）。**不要改** `partial_commit_prefix`、`arms_as_tasks`（P-G）的缺省值，它们继续关闭。
2. 更新说明文档：`isla/README.md:824`、`specs/isarch-cli.md:579` 以及 P-F 的配置说明里“默认关闭”的字句；历史结论不静默改写（在原处注明“截至 2026-11-24 起缺省为开”即可）。
3. 先写测试（TDD）：加默认值测试，断言三个项默认 true，`partial_commit_prefix`、`arms_as_tasks` 默认 false；CLI 显式 `=false` 仍可关掉。
4. 因缺省变化而失败的现有测试：逐个判断，是测试本来想测“关闭路径”的就在测试里显式设 false；是想测默认行为的就更新期望。不要为了通过而放宽断言。

## 验收
1. `cargo fmt`；isla-lib 与 isla 整库测试全绿（已知失败 `primop i128_to_i64` 除外）；Sail I1–I5 全绿（常规配置）。
2. 默认配置下 STORE 复现：用 `.worktree/isla-load2h-20261124/artifacts/load2h-defchain/` 的 `rv64d.ir`、`scenario-B-retry.toml`，参数照 `.worktree/store-600-same-config-20261124/current-dead/argv.json`（**不带** `--symbolic-scalar-resolver`，不带 P-F 开关，使用新缺省），本机 `-T 64`，程序限时 400 秒：不得在 280 秒左右退出 134；记录退出码、峰值 RSS、各翻译根进度。
3. 默认配置下 LOAD 600 秒一次（同样不带上述开关），与 `result-load-pfpg-600.md` 的基线（Super-Server 完成 7 个翻译根、4090 完成 2 个）比较：本机上完成的根数不应明显退步；记录。

## 规则
中文；遵循 `isla/AGENTS.md`；TDD；不 git 提交；不编辑 `STATUS.md`；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on-1124.md`，先结论后例子。
