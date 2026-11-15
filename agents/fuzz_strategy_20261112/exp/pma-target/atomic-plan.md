# 原子相关特性独立实施计划

分支：父仓、Isla、Sail-RISC-V 均为 `feat/atomic-20261115`，工作树 `.worktree/atomic-20261115`。不合并、不 push，不改其他工作树和 scheduler。

起点：父仓 `30f1c50e`，Isla `56bae3f2`（含 `1205968e`），模型 `12ce9bba`。已有 dirty 内容保留在原检出。

1. A：先写权限／编码失败测试，再补 Sail AMO 等级、SC 类型保留和原始宽度对齐；target 解析／编码和香山配置同步。模型固定提交后按既有严格入口生成 IR，定向验证后分别提交。
2. B：先写 reservation 状态回归，再以独立 Isla 项目入口选择普通 Sail 函数；target 主动符号化两个状态，集合大小可配置。生成新 IR，做小规模 SC／LR／AMO 探索与 judge，分别提交。
3. C：核对 Rust testcase 生成器的前置指令能力。安全且范围合理才实现；否则记录缺口、触发风险和最小改法。

热点：模型 `sys/{pma,mem,vmem_utils}.sail`、reservation 独立实现／项目入口；Isla `src/isarch/target/riscv/`、香山 TOML；必要时 Rust `src/isarch/fuzz/`。

验证只限相关测试、fmt、严格生成、最小指令／区域组合及少量旧 corpus entry 的语义复核。不重跑全符号 clause、不整体算哈希。单步 30 分钟无进展即停并记录。IR／构建放数据盘独立输出，所有长进程在会话内等待。

已知不处理：非对齐原子异常先后差异、普通访存拆分前检查、PBMT 按映射区分。交付 `impl-atomic-result.md`。

## 本轮收尾

A／B 已按独立提交实施并完成限定验证；C 按 brief 的允许边界交付缺口方案。旧分页 corpus 的首条90秒未完成，未扩大测试。最终范围和提交见 [交付](impl-atomic-result.md)，没有 merge／push／在途进程。
