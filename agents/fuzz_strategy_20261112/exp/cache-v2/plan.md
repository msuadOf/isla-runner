# LOAD / STORE 缓存 v2 执行计划

2026-11-12。**准备阶段已停止：现行缓存只能带已有 corpus 进入 fuzz，不能从缓存枚举初始 corpus；补齐需要修改 Rust，触发 [brief](brief.md) 的停止条件。** 本页命令均重新依据现行源码与实际帮助核对，没有读取旧 export-command.json 或 done.json 拼装命令。

## 二进制和实际命令

实际检查六个程序的 `--help`，完整帮助和能力表见 [inputs/cli-audit.json](inputs/cli-audit.json)。testcase、randfill 没有缓存选项；集成 R9、旧缓存冻结版和两个原语程序均有双格式读写。所查程序中构建时间最新的是 `.worktree/primop-bin-20261112/isarch-primop34-deps`，但最新议题记录已将其重放／依赖投影实验退役，不能选作现行主线；已验收的集成程序是 `.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`。两树 HEAD 均为 `31a36d2f` 加未提交修改，缓存相关六份源码逐文件相同，不能仅凭 HEAD 认定整个程序同版。

从仓库根执行，以下是已执行的有效负例全文；分别把 `CACHE_V2_BIN` 设为上述 R9 和 deps 程序，各执行一次：

```sh
CACHE_V2_BIN=.worktree/integration-bin-loopregion-20261111/isarch-integration-round9
LD_LIBRARY_PATH="$HOME/.local/opt/z3-official-d6c9b4fbb/lib" \
  "$CACHE_V2_BIN" \
  -A agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir \
  --path-cache-read agents/fuzz_strategy_20261112/exp/cache-v2/inputs/absent-cache \
  --path-cache-encoding bin \
  --fuzz-mode judge-only --fuzz-scenario sv39-load-symbolic-v2 \
  --fuzz-inputs agents/fuzz_strategy_20261112/exp/cache-v2/inputs/absent-inputs.jsonl \
  --fuzz-output "$PWD/agents/fuzz_strategy_20261112/exp/cache-v2/inputs/must-not-be-created" \
  fuzz --clause=LOAD
```

`-A` 满足全局必需参数；read/encoding 选择二进制恢复；judge-only、scenario、inputs、绝对 output 满足只判定模式其余接口；LOAD 只选择 clause。缺失的 corpus 刻意不补，用于确认是否能以缓存独立启动。两程序均退出 1，输出 `fuzz 需要 --fuzz-corpus`，尚未打开 IR、缓存或样本。首次漏写必需 `-A` 的无效负例另保留，不计为这一结论的证据。

## 后续探索方案（未执行）

若修复入口后继续，顺序使用 `--path-merging solve-state --clause=LOAD`、`--clause=STORE`，配 `--path-cache-write <各自新目录> --path-cache-format both`；探索 1 线程、枚举 7 线程，`enabled=true, mode="samples", class_cap=1, path_cap=1000000, sample_stride=1`，输出同次样本和可读 DAG。2h 是单 clause 探索外限，30 分钟无进展才按停滞停止；新增磁盘上限 10GB。这里没有给出伪称可完整验收的探索命令：场景文件尚未完成审计，读缓存独立导出也没有现行命令。

Sv39 可通过 ISA 配置的 `[symbolic_registers.satp]` 设置 `pin_mask="0xf000000000000000"`、`pin_value="0x8000000000000000"`，仅固定 MODE，ASID 和根 PPN 保留符号；须删去同名 registers.defaults。不需要 CLI 具体前态。`page_table_config.mode` 只用于构建页表预设，不能当作执行器 satp 的替代。GPR 索引和值来自 clause 字段与 x1–x31 符号化；特权级不沿用旧 U/S 限定，mstatus 不沿用旧掩码；其他 CSR、PMP/PMA、设备、初始化和内存域仍需逐项审计。该片段只作源码支持的方向，不是已验证的全符号配置；没有建立 Sv39/Sv48 运行目录。

## 验证与停止边界

恢复后应直接用既有守卫枚举与 `SamplePath::materialize` 生成 corpus，再比较 `(scenario_config_id,path_signature,guard_vector)` 集合，抽样 judge，分别记录探索、读盘、重建与枚举耗时。远端仅 public-4090server，使用 scheduler 或 remote-run skill；本轮因 Rust 缺口提前停止，没有远端操作。修复文件、量级及最小验收见 [result.md](result.md)。
