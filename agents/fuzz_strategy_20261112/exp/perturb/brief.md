# 任务：本机 emu 耗时测量 + 变异算子对 [PERF] 计数的敏感度表

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。写目录：`agents/fuzz_strategy_20261112/exp/perturb/`（报告、脚本、日志）。只读：`.worktree/isla-randfill-20261112/output/pathid-free-x1/`（全符号 x1 的 Sv39 LOAD/STORE corpus 与各 50 个 mutant，`corpus-after.jsonl`、`corpus-store-after.jsonl`、`after/`、`after-store/`）、`agents/fuzz_strategy_20261112/exp/e2/`（E2 的 `emu_cases.py`、`stream_emu.py`、`l1_builder.rs`、`raw/` 可复用，E2 已因卡死被取消，不要再动它）。不改 Rust 主线、不动 scheduler/、T1、其他 `.worktree/`、emu 源码；不做 git 写操作。不过度测试。同一步 30 分钟无进展停下写报告。**不得使用 `--prestate` / `--instruction-bits`**。

## 目标一：本机 emu 耗时（不走 remote）
用现有 Rust L1 把上述 corpus entry / mutant 生成 testcase（复用 E2 的做法；L1 在 `.worktree/isla-testcase-20261112`，未提交但可用，只读使用），用本机 `difftest-xiangshan/xiangshan/build/emu`（修复版，EMU_THREADS=4 构建）原生执行。给出：单个 case 的 wall time（含 ELF 构建、emu 启动、仿真周期数）、并行 4 个时的吞吐（cases/分钟）、耗时构成（哪一段占大头）。样本：LOAD 与 STORE 各 ≥30 个，混合 corpus entry 与 mutant。结论要能回答"fuzz 循环里 emu 是不是瓶颈，每小时本机能跑多少 case"。

## 目标二：算子对 [PERF] 的敏感度表
对每个被测 mutant，找到它的父 corpus entry（形态 A=同类，B=邻类；`after/` 里有记录），用 `-W N` 预热清零 + `--force-dump-result` 取 `[PERF ]` 计数（E2 的 `emu_cases.py` 已有取法与 W 计算，复用）。对每个计数器统计：父 vs mutant 是否变化、变化的 mutant 比例；只保留脉冲型计数器（level/latency 型是噪声，剔除并写明判据）。再按算子类别（A/B 形态；mutant 与父在哪类字段上不同：页内偏移/宽度、叶 PTE 位、PPN、数据）汇总"哪类变化会引起哪些计数器变化"。同一父的重复执行取 2 次，确认计数器确定性（非确定的剔除）。输出：每个计数器的 响应率表 + 不确定性说明，按"信息量"（对不同 corpus entry 有区分度）排序前 20。

## 交付
`result.md`：结论段（耗时数字、能否支撑 fuzz 循环、前 20 计数器）→ 方法 → 局限。每个数字注明样本数。
