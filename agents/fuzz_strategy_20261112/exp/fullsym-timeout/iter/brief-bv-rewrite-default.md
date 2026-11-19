# 把 `bv_rewrite`（SMT 等价改写）缺省改为开启

用户 2026-11-19 决定：缺省打开（它有等价性测试、PMP=2 judge 4,295 条路径逐项一致、PMA 查询中位耗时减半）。
1. 工作树 `.worktree/isla-bvrewrite-default-20261119`（分支 `perf/bv-rewrite-default-20261119`，基于 isarch `c652949e`）。
2. 找到该开关（`isla-lib/src/smt/` 与配置：见 result.md 「SMT 等价改写」章节与 `perf/smt-rewrite-20261118` 提交）。缺省改为开；TOML/CLI 仍可显式关闭（`--no-...` 或 `= false`，沿用现有命名风格，不加环境变量）；有/无 Z3 共用逻辑；更新 `specs/isarch-cli.md`、README 中的缺省说明和所有测试/配置夹具里隐含的缺省假设。
3. 测试：smt 改写测试（`smt::rewrite_tests`，`--test-threads=1`）、配置测试、区域串行（`RUST_MIN_STACK=67108864`）、`nested_merge_` property；PMP=2 judge 签收一次（本机直接运行，不用 scheduler；per-path `--timeout` ≥120 s）。
4. 提交到分支，报告提交号，不合入（Claude 合）。中文、cargo fmt、单步 30 分钟无进展停下。本机重实验共用文件锁：`flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock <命令>`。
