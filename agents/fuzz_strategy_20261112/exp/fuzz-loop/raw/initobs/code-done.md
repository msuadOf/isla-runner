# 初始观察缓存代码交付

已在 `.worktree/fuzz-feat-initobs-20261119` 完成初始观察的落盘、校验和断点恢复。单臂热启动在单测中启动 0 次初始重放。少一条时，准备进程只补该条。15 项消融单测及 `isarch` release 构建通过。本轮仅做代码和构建验证，未提交 Git，未运行硬件实验或提交 scheduler 任务。

## 运行方式

- 在 ablation 的 `runtime.json` 设置 `"prepare_only": true`，默认缓存目录为 `<fuzz-output>/initial-cache`。恢复时使用新的 `--fuzz-output`，同时将 `reuse_initial` 指向原缓存目录，准备进程会继续补写。每次运行的日志单独保存，已完成观察可以留在原位。
- 单臂运行只设 `reuse_initial` 指向该缓存，逐条校验并按 corpus 原顺序载入。缺项时写出 `initial-hardware-summary.json` 后退出。相对缓存路径以 `runtime.json` 所在目录为基准。两个选项均省略时，仍在本进程内重放初始 corpus。
- 启用缓存时，在 `initial_components` 声明 `simulator`、`comparison_simulator`、`reference`、`observer` 和 `toolchain` 的行为版本。准备和复用使用相同声明，组件行为改变后更新对应值。每条记录还核对 judge 确认的前态、指令和期望，以及平台配置、生成的测试骨架、观察协议和所需计数器。校验依据是输入与观察条件，二进制哈希可用于记录来源。

## 改动文件

以下路径相对于指定 Isla 工作树。

- `src/isarch/fuzz/ablation.rs` 接入运行选项、共同信号并集和初始流程，复用正式消融的首请求选择来验证三种启动方式。
- `src/isarch/fuzz/ablation/baseline.rs` 校验每条缓存、控制单写者、按输入顺序恢复第 0 例状态，并在摘要中分别统计已有观察、可复用观察和实际初始重放。
- `src/isarch/fuzz/ablation/emu.rs`、`src/isarch/fuzz/ablation/observe.rs` 保留完整的主观察和必要确认，修正三方分歧分类，记录编译、各次重放和确认耗时。并行度保持现有批次调度，摘要记录批尾等待。
- `src/isarch/fuzz/classifier.rs` 传入模型 judge 耗时。`src/isarch/fuzz/io.rs` 将完整条目先写入同目录临时文件，再原子重命名提交。

## 验证

受测版本为 `fuzz/feat/initial-observation-reuse-20261119` 的 `7cc31eb8` 加该工作树未提交改动。Rust 1.93.1，独立构建目录 `../target-fuzz-initobs-20261119`。第一次消融套件加载系统 Z3 4.13.3，两个已有输入域测试未通过。按仓库 Make 构建约定链接官方 Z3 5.4.0（`d6c9b4fbb`）后，测试和构建均退出 0。

```bash
cargo fmt
cargo fmt --check
export CARGO_TARGET_DIR=../target-fuzz-initobs-20261119
z3_lib_dir="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
export RUSTFLAGS="-L native=$z3_lib_dir -C link-arg=-Wl,-rpath,$z3_lib_dir"
cargo test --release --lib fuzz::ablation
cargo build --release --bin isarch -j 12
```

- 格式检查和 `git diff --check` 通过。消融单测 15 项全部通过。缓存用例以两条模拟观察验证冷启动重放两条、热启动重放零条、缺一条只补一条，三轮的顺序、第 0 例覆盖、已知例、确认的分歧集合和首请求参数一致。也验证了读端拒绝残缺记录且保留原缓存。
- release 构建耗时 54.88 秒。生成的 `isarch` 依赖 `libz3.so.5.4`，并带有该 Z3 安装目录的运行时搜索路径。有现存编译警告。
