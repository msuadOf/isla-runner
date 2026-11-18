# RISC-V IR 生成与来源记录

项目目标见 [GOAL.md](GOAL.md)，当前版本与验证状态见 [TODOs.md](TODOs.md)。

- RISC-V Sail 模型来自 `sail-riscv/`，Isla 工具来自 `isla/`。在生成清单中记录两个仓库的实际 commit、生成配置、IR 文件哈希及编译命令。
- `isla/scripts/run.mk` 定义求解命令和默认取值。`make solve-<clause>` 默认使用 `-C` 的 `execution_limits`。显式指定 `--execution-limits-config` 或 Make 的 `EXECUTION_LIMITS_CONFIG` 时，独立 TOML 整体替换该表。
- 正式验收记录实际采用的 IR、配置、指令集合和求解退出情况。IR 哈希用于追溯来源。样本的语义有效性通过 `--check-samples` 或 judge 重新确认。

历史哈希、性能数字和逐次结果见 [RESULTS.md](../docs/RESULTS.md) 及对应专题记录。
