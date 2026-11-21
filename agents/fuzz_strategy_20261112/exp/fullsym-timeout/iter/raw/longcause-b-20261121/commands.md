# smt-long3 查因 B 的复现记录

本机 public-Super-Server，glibc 2.43。父仓 `a3ba3310`，冻结二进制 `f61bd2dc`、`5af7617e`，直接链接官方 Z3 5.4.0（`d6c9b4fbb`）。均复用第三轮已登记的还原版 IR 和原 TOML，第二、三轮原 TOML 经 `cmp` 核对一致。每项 T32，逐路径 1,200 秒，单次 SMT 限时和前态取原配置。每个子目录的 `argv.txt` 记实际程序、原环境覆盖和短窗外限。 [冻结输入来源](../../../../../../../.worktree/isla-smt-long3-20261121/artifacts/commands.md) · [最短窗口](long3-load-120s/argv.txt) · [堆采样窗口](long3-load-300s-jemalloc/argv.txt)

从父仓根目录运行。各次命令的输出目录必须尚不存在。首批两次 LOAD 120 秒用同一 glibc 观测器，之后为 300 秒观测器补上认证批次和 jemalloc，故首批 `allocator.tsv` 没有选择器和批次三列。

```sh
probe=agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/longcause-b-20261121
gcc -shared -fPIC -O2 -Wall -Wextra -Werror -o "$probe/allocator.so" "$probe/allocator.c" \
  -I /home/baiyifan/.local/opt/z3-official-d6c9b4fbb/include -ldl -pthread
timeout --kill-after=5s 135s python3 "$probe/probe.py" long3 LOAD 120
timeout --kill-after=5s 135s python3 "$probe/probe.py" long2 LOAD 120
timeout --kill-after=5s 315s python3 "$probe/probe.py" long3 LOAD 300 jemalloc
timeout --kill-after=5s 315s python3 "$probe/probe.py" long3 STORE 300
timeout --kill-after=5s 315s python3 "$probe/probe.py" long2 LOAD 300 jemalloc
timeout --kill-after=5s 315s python3 "$probe/probe.py" long2 STORE 300
python3 "$probe/summarize.py"
python3 "$probe/heap_groups.py" "$probe/long2-load-300s-jemalloc/"*.heap > "$probe/heap-groups-long2.json"
python3 "$probe/heap_groups.py" "$probe/long3-load-300s-jemalloc/"*.heap > "$probe/heap-groups-long3.json"
uv run --no-project --with matplotlib python "$probe/plot.py"
```

第一、第二行短探针相隔约 12 秒启动，之后同版的 LOAD／STORE 几乎同批运行。版间错峰。采样间隔为进程状态 5 秒、`smaps` 15 秒另加末点、glibc 或 jemalloc 10 秒。每 32 次已返回原生 check 采一次 solver 统计，另保留最初四次。glibc 同时用 `mallinfo2` 和 `malloc_info`。jemalloc 使用 512 KiB 的平均抽样间隔，调用栈按发生分配时的入口归属。执行 `ArmErrorQueries::check` 时的堆样本可能含共享 context 对象，请按占用量级理解。所有采样时钟用 `CLOCK_MONOTONIC`。 [采集器](allocator.c) · [采样合并](summarize.py) · [堆归属](heap_groups.py)

库红绿测试在 `.worktree/isla-enum-counter-20261121` 中使用相同的官方 Z3。TDD 红测在未替换路径计数的版本执行，绿测在 `da2fbccc` 等价工作树执行。

```sh
export ISLA_Z3_PREFIX=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb
cargo test --locked -p isla-lib --lib enumeration_counts_checks_across_savepoint_rollback -- --nocapture
cargo test --locked -p isla-lib --lib enumeration -- --test-threads=1
cargo test --locked -p isla-lib --lib region_util_defer_range_obligation_preserves_error_domain -- --test-threads=1
cargo test --locked -p isla-lib --lib deferred_exit_queries_never_publish_sat_and_restore_after_error -- --test-threads=1
cargo fmt --all --check
git diff --check
```
