# 任务：固定 LOAD、STORE 两个 clause，生成可拷到远程的二进制符号执行缓存

中文，先结论、再数字（见仓库根 GPT_SAY.md）；术语 corpus / corpus entry / mutant。不做 git 写操作，不动 .worktree/ 里 T1 运行目录和 scheduler/，不改 isla/ 与 sail-riscv/ 的已提交内容（Rust 改动只在 .worktree/isla-randfill-20261112 或 .worktree/isla-testcase-20261112 里，且需要改源码时先停下写报告说明要改什么）。本机负载高：求解线程 ≤ 8，磁盘新增 ≤ 10GB。

## 背景
fuzz 主线全在 Rust isarch（isla/src/isarch/fuzz/）。探索（符号执行）结果希望落成“可读 + 二进制”两份缓存，供多次运行、多台机器跳过重复探索。已知 isla 已有：`fuzz/dag.rs` 导出每路径 DAG JSON；`execution_limits.merge_enumeration.outputs` 支持 `format="binary"`（samples.bin，格式见 isla/agents/path_merge_call_support/sample-outputs.md）。

## 要做
1. **先弄清现状**（读代码，不凭记忆）：isarch 现在有没有“把一个 clause 的探索结果（常驻路径/守卫类/DAG）写成二进制缓存、并在后续运行中直接加载以跳过符号执行”的功能？有哪些文件、哪个命令行/配置项。
2. 若已有：对 **LOAD 和 STORE 两个 clause**（场景沿用 campaign：Sv39，IR、config、命令见 agents/rust_testcase_20261112/campaign-20261112/sv39-load/{export-command.json,enumeration.toml,E2-campaign.toml}，STORE 参照 sv39-store 目录；前态仍全符号，不要 pin x1 等字段，不要加 --prestate x1），各生成一份缓存，放 `agents/fuzz_strategy_20261112/exp/cache/{load,store}/`，同时保留可读版。然后**验证**：用缓存加载的运行与现场符号执行，在类数、守卫类身份集合、若干导出 corpus entry 上一致（语义一致即可，不必比哈希），记录加载耗时 vs 探索耗时。再写一份拷贝到远程（public-4090server、baiyifan@192.168.103.89，见 scheduler/nodes.conf）并在远端用缓存启动一次的做法，只验证一台。
3. 若没有加载功能：停下，写报告说明缺什么、最小实现方案（改哪些文件、多少行量级、怎么验证），不要自行实现。
4. 若只有部分（例如能写不能读）：同 3。

## 交付
`exp/cache/result.md`：①一句话结论 ②现状 ③做了什么（命令） ④数据（类数、文件大小、耗时、验证结果） ⑤风险/未测。最终回复不超过 10 行。同一步 30 分钟无进展就停下写报告。
