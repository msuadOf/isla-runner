# 版本与口径

- Isla 起点 `ddddefc8`，整合 `aac06dcc` 后为 `7f04c9a9`。本轮代码提交 `c92f9079`。release 在提交前以同一份执行源码构建，`target/probe-release/release/isarch` 用于本轮开关两侧。预备关闭侧使用 `aac06dcc` 的冻结 release。
- IR 复用 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`。任务配置复制自第二轮掩码切片对照，当前开关两侧唯一配置差异是显式过滤列表。
- 构建命令为 `cargo build -j 8 --release --bin isarch --target-dir target/probe-release`，链接使用同一份官方 Z3 5.4 动态库。运行在 public-Super-Server，复用第二轮的 loader 和程序限时 wrapper。
- 通过 `scheduler/scripts/append_queue.py` 提交，控制器位于 `.worktree/isla-ctor-unpack-20261118/output/ctor-unpack-20261118/scheduler`，启用了 `--continue-on-timeout --continue-on-error`。任务逐项核对退出。
