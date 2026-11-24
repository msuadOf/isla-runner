# 续跑：本地 testcase 导出器

这是已授权的 CPU 模型测试工程，只做普通 Rust 程序生成、交叉编译和本地仿真器回归；不涉及安全攻防。上一回合已经完成阅读与现状调查，请从中断处继续，不必重复广泛浏览仓库。

工作目录固定为 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-loop-20261124`。原任务的完整目标与验收要求在 `brief-testcase-loop-codex-20261124.md`；本续跑只聚焦以下局部文件和行为：

1. 在 `src/isarch/fuzz/testcase.rs`、`testcase/`、`options.rs`、`mod.rs` 与现有 CLI 入口中，复用已有 `testcase::generate`、`build`、`Platform`，实现将认证的 JSONL 输入确定性导出为独立 case 目录、元数据、汇编、链接脚本和 ELF 的最小 Rust 入口。
2. 不修改 Python、外部仿真器仓库或其他工作树；不要再读取它们。当前阶段先完成 Rust 导出、编译、单测与报告。若运行资产需要外部目录，只把它作为可选、明确记录的后续验证，不在这里探索其内部。
3. 对不完整输入、保留地址和不可构造样本给出机器可读的拒绝记录，不能悄悄修改语义。输入与输出必须稳定可复现。
4. 先写局部红测，再实现；只运行 `cargo test --release --lib fuzz::testcase`、针对新入口的测试和 `cargo fmt`。不要启动长实验。
5. 写根仓指定的 `result-testcase-loop.md` 与 `status.md` 摘要。报告须如实写明：当前是导出/L1 编译验证；集成仿真运行因本续跑避免再读取外部资产而未声称 PASS。不要提交、合并或 push。

遇到细节取舍，选择复用现有 testcase 抽象的最小、可回退方案，直接完成并记录，不提问。最终回复先给结论和验证，再列出改动与限制。
