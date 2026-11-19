# 块 3 代码收尾：初始观察缓存的读取、校验、断点恢复

这是一个 Rust 开发任务。工作树 `.worktree/fuzz-feat-initobs-20261119`（分支 `fuzz/feat/initial-observation-reuse-20261119`，isla 子模块，已有未提交的改动，约 570 行，在 `src/isarch/fuzz/ablation.rs`、`ablation/baseline.rs`、`ablation/emu.rs`、`classifier.rs`、`io.rs` 等）。先读 `exp/fuzz-loop/brief-initobs.md` 的"做什么"一节第 1 到 6 点，再看 `git diff` 了解已完成的部分，把剩下的补完：

1. 写一个落盘缓存：每条初始观察用临时文件加原子重命名保存；启动时逐条校验（前态、指令、期望、观察条件摘要），只补缺失或不完整的条目；单臂进程可只读复用。
2. 新增可选运行选项 `prepare-only` 与 `reuse-initial <目录>`，未指定时行为与现有一致。
3. 单元测试覆盖冷启动、热启动、故意缺一条三种情况，热启动不应再启动任何硬件重放，缺一条只补一条。
4. `cargo fmt`，`cargo test --release --lib fuzz::ablation`，`cargo build --release --bin isarch -j 12`，使用独立 `CARGO_TARGET_DIR`（沿用 `../target-fuzz-initobs-20261119`）。

范围：只改上述源码和测试，不提交 git，不运行任何实验，不提交 scheduler 任务。Isla 代码里不要出现具体指令集的名字。写好后在 `exp/fuzz-loop/raw/initobs/code-done.md` 简要记录改动文件、测试结果和构建结果，中文，先结论后细节。
