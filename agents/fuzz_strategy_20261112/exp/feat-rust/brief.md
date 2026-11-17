# 任务：把 corpus 反馈特征提取从 Python 迁到 Rust

中文，先结论再数字；术语 corpus / corpus entry / mutant。只在 `.worktree/isla-randfill-20261112` 里改（空闲；有未提交的变异器简化与 pathid 修复，保留，不要回退）；不动主工作区、其他 `.worktree/`、scheduler/、emu。不做 git 写操作。TDD（`isla/AGENTS.md`）、相关单测即可，不过度测试。

## 背景
`isla/src/isarch/fuzz/feedback.rs` 的 `extract()` 现在 spawn `python3 tools/fuzz/value_features.py`，后者依赖旧 Python 的 `paging_fuzz.Coverage` / `paging_replay.decode_sample` 和 pt_decode 目录。这违反"fuzz 主线只在 Rust isarch 内"。`value_features.py` 实际做的事：用样本解码出页表各级 PTE 字段，产生字段桶 `[level, field, value]`（PPN 九个区域）和 `potential`（各字段位宽之和）。

## 要做
1. 读 `tools/fuzz/value_features.py`、它调用的 `paging_fuzz.Coverage.observe` / `decode_sample`（路径见脚本，位于 replay-p0 / isla-enumerate 工作树）、`feedback.rs` 及其测试，弄清桶的精确定义。
2. 用 Rust 实现同样的特征：输入 `Sample`（isla-lib 的样本结构，页表前态在其中），输出与现有 `Feature.buckets` / `potential` 同格式，**不依赖 Python、不 spawn 外部进程**。不得硬编码模型函数名（通用性：页表格式/级数从配置或样本里读，Sv39/Sv48 都要覆盖）。
3. 对比验证：用 `output/pathid-free-x1/` 下的 corpus（`corpus-after.jsonl`、`corpus-store-after.jsonl` 和 mutant 样本）各 ≥100 个样本，新 Rust 实现与旧 Python 的桶集合逐个相等（旧 Python 仅此一次作对照）。不等的要查明原因，是旧实现的 bug 就按正确语义并在报告注明。
4. 删除 `extract()` 里的 python 调用；`tools/fuzz/value_features.py` 保留不动（历史备份）。fuzz 流程冒烟一次（≤50 mutant，沿用 pathid-free-x1 的 `run.py` 命令形态，无 `--prestate`）确认反馈仍工作。

## 交付
`agents/fuzz_strategy_20261112/exp/feat-rust/result.md`：结论（对照是否一致、冒烟结果）→ 改动文件 → 局限。
