# 验证命令与版本

受测源码为指定工作树 `exp/pure-summary-20261117@516b4608` 加本轮未提交修改，起始树干净。构建目录为数据盘独立 `build/isla-summary-reuse-target`，不是主工作树 target。官方 Z3 5.4.0，构建标识 d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f；动态链接回读确认使用官方库。

从父仓库根目录执行（下列相对路径对应本轮布局）：

```sh
task_runner_root="$PWD"
export RUST_MIN_STACK=67108864
export CARGO_TARGET_DIR="$task_runner_root/../../build/isla-summary-reuse-target"
task_summary_z3="$HOME/.local/opt/z3-official-d6c9b4fbb"
export LIBRARY_PATH="$task_summary_z3/lib"
export LD_LIBRARY_PATH="$task_summary_z3/lib"
cd .worktree/isla-summary-reuse-20261117
cargo test -p isla-lib --lib pure -- --test-threads=1
ISLA_PURE_IR="$task_runner_root/agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir" \
ISLA_PURE_CONFIG="$task_runner_root/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/merge-iterate-20261116/inputs/current.toml" \
ISLA_PURE_FUNCTION=pmpCheck \
ISLA_PURE_EXPECT_READS=pmpcfg_n,pmpaddr_n,sys_pmp_count,sys_pmp_grain,xlen \
cargo test -p isla-lib --lib ir::pure::tests::analyze_external_ir -- --ignored --nocapture --test-threads=1
cargo test -p isla-lib --lib executor::tests::region_merge_tests -- --test-threads=1
cargo test -p isla-lib --lib smt::dedup -- --test-threads=1
cargo fmt --all -- --check
git diff --check
```

[处理后的逐函数分析](analysis.json) 含各函数的全量外部原语与拒绝原因；[测试结果摘要](verification.json) 包括五项初始红测、原型红测、两项安全红测及最终验证。summary-*.log 是本轮现场日志，不把编译夹具失败计作语义红测。两次全模型扫描已主动终止，最终验证只分析指定入口的完整调用闭包，未完成全模型资源验证。

回归区域套件 111 通过／5 忽略，查询去重／义务 14 通过；定向 24 通过／1 默认忽略（该外部 IR 项另行执行通过）。无真实 64 轮任务、性能或 judge 结论，无 release 构建结论，不继承其他分支的 PASS。
