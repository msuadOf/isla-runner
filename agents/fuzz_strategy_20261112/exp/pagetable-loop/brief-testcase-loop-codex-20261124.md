# Codex 实施简报：Rust isarch 的正式 Test Case 与差分测试循环

原始目标、边界和交付以同目录 [brief-testcase-loop.md](brief-testcase-loop.md) 为准；本文件补齐本轮工作树、已知源码入口和实施约束。

## 工作目录与范围

- 只在 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-loop-20261124` 工作；分支 `feat/rust-testcase-loop-20261124`，起点 `b73f8539`（本地 `fuzz/main`）。不得向 `isla/` 主工作树、任何其他 `.worktree/` 或 `tools/fuzz/*.py`、`difftest-xiangshan/` 的 Python 文件写入。
- 根仓的报告可写到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/pagetable-loop/result-testcase-loop.md`，并只更新该目录的 `status.md` 摘要。不要改根 `STATUS.md`、`specs/TODOs.md` 或 `docs/RESULTS.md`，它们当前已有其他未提交修改。
- 开始前阅读当前工作树的 `AGENTS.md`，根仓 `AGENTS.md`，原简报，以及 `agents/fuzz_strategy_20261112/exp/pagetable-loop/result-block1.md`、`result-block2.md`、`design.md` 与 `status.md`。文档和注释均用中文；“corpus”和“corpus entry”保持英文。

## 已核实的现状（先复查，勿盲目重写）

- 本分支已经有 `src/isarch/fuzz/testcase.rs` 和 `testcase/{sample.rs,layout.rs,program.S}`。`testcase::generate(sample, platform, mode)` 已生成确定性汇编、链接脚本、`Generated`（包括 `writes`、`pte_addresses`、`construction`）；`testcase::build` 只做 L1 编译。应在此抽象上扩展，不复制一套页表遍历、PTE 布局或汇编骨架。
- `src/isarch/fuzz/ablation/{eligibility.rs,emu.rs}` 现有生成、编译和 emu 调用的成熟路径；复用其 `Runtime`、`testcase::Platform`、`TestcaseOptions`、运行命令和布局检查。不得为新入口调用 Python worker。
- 当前普通 campaign 的 `src/isarch/fuzz/difftest.rs` 仍通过 Python `paging_worker.py`，只可读来记录历史链路。`src/isarch/fuzz/options.rs` 的 `--executor difftest` 也只作历史参考；新循环不可依赖它。
- CLI 参数目前由 `src/isarch/fuzz/options.rs` 解析，并由 `src/isarch/fuzz/mod.rs`／`src/isarch/samples.rs` 接入。查明本分支实际命令入口后，加入最小、明确的正式子模式；若真正的程序形态只能提供 `isarch --fuzz-...`，则用与现有 CLI 风格一致的 flag，而不是另造未接线的二进制。报告中写出实际命令。

## 实施路径和不变量

1. 先完成只读调查：把旧 Python worker 如何组织输入、页表、汇编、期望判断写入最终报告的“历史参考”小节；再记录 Rust corpus JSONL / `Sample`、共同输入域 JSON、现有 testcase 输出之间的映射和缺口。
2. 实现可用的 Rust 导出入口。它读取指定 corpus JSONL 与共同输入域／运行时配置，逐条反序列化 corpus entry，调用现有 testcase 生成器；为每条产生隔离目录，至少有 `.S`、链接脚本、ELF（在可用交叉编译器时）、结构化元数据 JSON。元数据必须显式记录 sample id、入口/出口、目标指令、期望访存地址或 trap/rd、PTE 清单、构造停止原因、编译命令和版本/输入路径。目录命名稳定，输入顺序稳定；重复导出同一输入必须逐字节相同。
3. 页表不得“重新求一个看似相同的表”或重定位成新 PPN。复用 `Generated::writes` 与 `Construction::walk` 中已具体化的原地址/PTE；只接纳 `Platform` 的 allowed DRAM 范围内且不碰 reserved 区的完整字。输入不满足构造约束时，产生可机器读取的 reject 记录，命令以非零或明确摘要失败退出，绝不能悄悄改地址、PTE、CSR 或期望值让其通过。
4. 复用 `testcase::build` 和现有 emu 调用，补一个 Rust 的运行入口（可为同一 CLI 的 `--run` 等最小选项）。它只运行已导出的 ELF 和现有 XiangShan 构建，不重建 emu，不调用 Python。必须区分“到统一出口”、“编译/启动失败”、“DUT 与参考模型差异”；将原始 stdout/stderr 和每 case JSON 结果保存在 `--out` 下。
5. 不把现有 ablation 的 MPRV 骨架说成完整恢复全部微架构前态。直接以已有 trap、rd、memory 检查与 difftest 观测的实际字段陈述；找不到可靠的期望访存地址时如实写 null/reject，不要编造。
6. 先写红色单测，再实现。最小测试集：
   - 一个小型 Sample 的 golden：PTE/writes/元数据和汇编关键片段；
   - 相同 corpus entry 两次导出的目录文件哈希/字节相同；
   - reserved 区或非完整页表条目拒绝且不生成 ELF；
   - CLI 导出两个 fixture，文件清单、稳定 case 名和 summary 正确。
   复用 `fuzz::testcase` 已有 fixture 与 sample 构造器，避免复制模型样例。

## 验证与停止条件

- 先运行局部 `cargo test --release --lib fuzz::testcase` 和新增 CLI/导出测试，使用本工作树现有可用 target 目录；然后 `cargo fmt`。不要做无关的全库长期回归。
- 发现编译器、IR、corpus 或 XiangShan 资产缺失时，先做不超过 3–5 个 LOAD 和 3–5 个 STORE 的可用样本导出和 L1 编译；emu 单 case 先给 30 秒程序限时、约 35 秒外限，`-T 32`。数据足够判断即停止。长于此的命令用项目的 detached/scheduler 入口，绝不使用 `&`、`nohup` 或自行后台化；优先 4090，禁止把本任务派到 preston。
- 不能端到端运行时，不要伪造 PASS：把实际缺失资源、已完成的导出/编译证据、可复现命令和下一步写清即可。无人值守；设计细节无法判断时选最保守且可回退的做法，写入报告，不提问。

## 交付与 Git

- 不合并、不 push、不删除证据目录。Git 提交由主 agent 处理；你只保留干净、可审查的工作树改动并报告 `git diff --stat`。
- 完成后写 `result-testcase-loop.md`（开头直接列出：生成 case 数、编译数、实际到出口数、difftest 差异数；未完成也列 0 和原因），更新 `status.md` 一段摘要。报告要给出真实命令、退出码、输出目录、受测 corpus、工具/版本和限制。
- 最终回复先结论，再给改动文件、验证结果、已知限制；不要以问题句收尾。
