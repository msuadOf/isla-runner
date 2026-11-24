# 2026-11-25 合入后全符号 LOAD 与 STORE 两小时长测

## 当前进度

两项已进入探索。STORE 于北京时间 04:59:08.798 在本机启动，LOAD 于 05:06:24.140 在 4090 启动。远端输入分发造成约 7 分钟启动差，各项预算从自己的程序启动计时。首轮 STORE 地址翻译根用时 39.5–43.4 秒，上一轮为 112.4–211.0 秒。LOAD 的两个短读根用时 46.5 和 48.0 秒，上一轮为 99.6 和 111.5 秒。缓存和剩余根在两项结束后核对。 [简报](brief-long-test-1125b.md) · [上一轮](result-long-1125.md) · [调度监控][batch-watch]

## 受测版本与命令

- Isla `4a98d3cecea996abc680cdb16e31c5007211cb03`。工作树为 `.worktree/isla-long-1125b-20261125`，分支为 `perf/long-1125b`。提交已包含 W 的原生增量重写、小式缓存、构造期折叠和 Jump 判定合并。启动前执行 `git merge isarch`，结果为 `Already up to date`，HEAD 仍为上述提交。用 Rust 1.93.1、`CARGO_TARGET_DIR=/data1/baiyifan/target-long-1125b`、`cargo build --locked -j 16 --release --bin isarch` 构建含调试符号的 release，合并检查后再执行同一构建命令。ELF Build ID 为 `43d5e49b92a575bf5ffec5fef29226e7fd644e51`，两项实际复制的 isarch SHA-256 均为 `f4c43a59023d219a32a2c3d61157172a03697e9526cc7a4dcd1f6415579376eb`。 [首次构建][build] · [合并后构建][build-after] · [来源记录][provenance]
- LOAD 使用 `public-4090server`／T48，STORE 使用 `public-Super-Server`／T64。两项使用完全相同的 `rv64d.ir` 和 `scenario-B-retry.toml`，SHA-256 前缀分别为 `94c807fab1ef`、`3642f7aad24e`。本机使用官方 Z3 `d6c9b4fbb`，4090 按上一轮用显式 glibc loader 加载随任务分发的同一 Z3 和 ELF 依赖。 [LOAD argv][load-argv] · [STORE argv][store-argv] · [场景配置][load-config] · [调度参数][batch]
- 两项保留逐路径 `--timeout 7200s`，加 `--program-timeout 7200s`。共享 scheduler 外限为 7800 秒。包装器让 isarch 自己发起整场停止，并监测 manifest 出现的时刻，给分片同步和发布留出 600 秒。路径缓存采用 `--path-cache-only --path-cache-write cache/<CLAUSE> --path-cache-format bin`。沿用每 600 秒目录及 GDB 采样、120 GB 产物上限、3 GiB 文件系统余量及探索期间 30 分钟无日志增长保护。STORE 在四个指定时点用 `cpu-clock:u`、49 Hz、DWARF 采样 60 秒。GDB 在同档 perf 采样后附着。 [包装器][wrapper] · [调度参数][batch]

[build]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/build.log
[build-after]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/build-after-merge.log
[provenance]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt
[batch]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/batch.json
[batch-watch]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/batch-watch.jsonl
[wrapper]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/run-long.py
[load-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/argv.json
[store-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/argv.json
[load-config]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/scenario-B-retry.toml
