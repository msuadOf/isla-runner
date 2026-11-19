# 受测构建与配置

- Isla：`perf/smt-rewrite-20261118`，基线 `220d30c19d6bcae996528cded7ec59f8409bc02c`；本工作树未提交补丁。最终构建比第一轮增加 `Neq` 的内层改写；两次构建使用彼此独立的 target 目录。
- Rust：`rustc 1.93.1 (01f6ddf75 2026-02-11)`。`cargo build --release --locked --bin isarch -j 8`，Z3 官方 `d6c9b4fbb` (5.4.0)，`cargo --config build.rustflags` 配置链接及 RPATH。远端显式携带同一个 loader 和库；命令行不设置环境变量。
- IR：原仓 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，沿用基线探针输入。PMP64 配置来自旧基线新版配置布局的 `b.toml`，只置本轮任务副本；PMP2 使用欠账确认的同一 `pmp2.toml`、基础表和两条输入。具体任务参数见本目录 `batch-final-120.json` 与 `batch-final-judge.json`。
- 短档 120 秒墙钟、逐路径 120 秒、scheduler 150 秒；judge 900 秒墙钟、逐路径 30 秒、scheduler 930 秒。二者 4090／T32／32GiB scope。诊断采样/资源口径见 `analyse.py`。
- 测试保留 TDD 红测（缺失模块）、首版 1 位边界失败、补充 `Neq` 红测与最终绿色结果。区域并行初跑触发了进程全局诊断计数冲突，最终 release 串行通过。
