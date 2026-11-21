# smt-long3 查因 A2 复现实参

Isla 从启动时的 `isarch@5af7617e` 分出 `perf/timeout-account-20261121`，在 `.worktree/isla-timeout-account-20261121` 构建。受测提交见 [isla-version.txt](isla-version.txt)。运行使用冻结长跑的 `rv64d.ir`、`scenario.toml`、Z3 5.4.0 和原原生计数器。IR 由 Sail 0.20.1 和还原模型 `2edce019` 生成。 [IR 来源](../../../../../../../.worktree/isla-smt-long3-20261121/artifacts/commands.md) · [记录中的哈希](ir-sha256.txt) · [Z3](z3-actual-version.txt)

每项本机 T32。LOAD 和 STORE 同批启动。第一列脚本参数为批名，后三列依次是逐路径预算、程序窗口、强停外限，单位是秒。窗口到时向该批进程组发送 SIGTERM，到外限用 SIGKILL。RSS 来自 `wait4` 的峰值和 `/proc` 的窗口采样。只有工况达到停止条件才提前取消；本机可用内存低于 24 GiB 是额外收尾条件。逐进程退出与采样各在批次目录内。

```sh
# 从 Isla 独立工作树构建和验证
z3_prefix="$HOME/.local/opt/z3-official-d6c9b4fbb"
env ISLA_Z3_PREFIX="$z3_prefix" CARGO_TARGET_DIR="$PWD/target" CARGO_BUILD_JOBS=16 \
  cargo test --locked -p isla-lib --lib executor::stats::path_account
env ISLA_Z3_PREFIX="$z3_prefix" CARGO_TARGET_DIR="$PWD/target-release" CARGO_BUILD_JOBS=16 \
  cargo build --locked --release --bin isarch --features smt-thread-interrupt
cargo fmt --all -- --check

# 从父仓根目录运行
raw=agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/longcause-a2-20261121
python3 -u "$raw/run.py" smoke90 90 120 130
python3 -u "$raw/run.py" original1200 1200 1500 1515
python3 -u "$raw/run.py" relaxed2400 2400 300 315
python3 -u "$raw/run.py" relaxed3600 3600 300 315
python3 "$raw/analyze.py" smoke90 original1200 relaxed2400 relaxed3600
```

主轮在 900 秒保存原配方快照。短于 1,200 秒的程序窗口无法让单路径触发原预算。原长跑的首条诊断在运行约 20 分钟后，主轮延长到 25 分钟，以较紧外限采真实到限路径。冻结原始记录保留完整两小时分布。账单按周期地标和逐路径安全点输出，最近八次至少一秒的真实 check 保存断言／假设计数。原始逐行进程日志在独立工作树的 `runs/<批名>/<clause>/raw.log`，可提交证据只保留处理后的账单和表。 [监督脚本](run.py) · [数据处理](analyze.py)
