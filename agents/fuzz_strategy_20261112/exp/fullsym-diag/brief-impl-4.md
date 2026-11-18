# 第 4 块：逐区域耗时诊断，并按数据优化剩余合并拒绝

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`、`impl-merge-3-result.md`、`impl-3d-result.md`、`plan-generic.md`（§4 查询复用 A/B/C）。中文，先结论后细节，白话。

## 背景
通用合并改动已合入 isla 主线（`isarch@4c3557c4`，父仓库 `cef87a61`）。全符号 LOAD 46 分钟、STORE 17 分钟完整跑完。剩余合并拒绝（3c，LOAD／STORE）：region_escaped 3402／1512，step_budget 3321／1476，直接槽 `pt_walk@345/$13` init_mismatch 504／224；state_effect、register_sequence 是保护性拒绝，**不放宽**。目前只有次数，没有耗时，不知道先优化哪项。

## 原则
- Isla 通用能力：不得在代码、日志、测试里出现 RISC-V 具体名字（函数、寄存器、CSR、PMP/PMA/TLB/CLINT 特例）。模型相关的发现单列为"模型侧建议"，不改模型标准行为。
- 诊断由 flag 控制（沿用 `--merge-diagnostics`，可新增级别），关闭时零开销。
- 工作放进新的独立工作树 `.worktree/isla-timing-20261114`（从 isla 主线 4c3557c4 起，沿用上一块 genmerge 工作树的建法），不动主工作区已有未提交内容，不动 `.worktree/isla-genmerge-20261114/`（3e 在用其二进制）。构建用单独的 `CARGO_TARGET_DIR`。
- 不要过度测试；不为"核对"算哈希。

## 步骤
1. **加诊断**：每个区域尝试的墙钟耗时与其中 SMT 求解耗时、查询数，按结果（成功／各拒绝类别）和区域位置汇总；输出沿用周期快照；平均、最大、总和都要。目标：能回答"每类拒绝总共浪费了多少秒，成功区域总共占多少秒，除区域外的求解占多少"。加单测，flag 关闭时观测一致性测试。
2. **取数据**：用新二进制对全符号 LOAD、STORE 各跑一次（场景与 3d 相同：`inputs/fullsym.toml`、`exp/cache/inputs/rv64d.ir`，T32、path merging、DAG-only、`--merge-diagnostics`），走 scheduler 的 append_queue（全局唯一 id，如 `fullsym4-load-diag`），回合内等结果，不留脱离进程。给出每类拒绝的耗时占比和总耗时构成，并指出最大的一块。
3. **按数据优化**：对耗时占比最大且通用可解的一项（region_escaped／step_budget／init_mismatch／查询复用之一）做通用改进。写清为什么是它、预期收益、是否会影响正确性。若数据表明最大块是保护性拒绝或模型侧问题，就只写结论与模型侧建议，不硬改。
4. **效果与语义**：同场景重跑，对比耗时构成与工作量计数（尝试数、分叉数、SMT 查询数；节点不同时不要拿墙钟硬除）；语义用既有 judge 小规模检查（新代表 ≥6 份 → 新 DAG，另用旧 DAG 的代表 → 新 DAG），写明范围限制。
5. 评审只限本块改动；发现问题当轮直接修。

## 边界与交付
- 不提交（由 Claude 之后统一 review 合并）；不动 T1 运行目录、sail-riscv、其他工作树。
- 交付 `impl-4-result.md`（同目录）：顶部白话结论（耗时都花在哪、优化了什么、效果、遗留与模型侧建议），证据放 `impl-4-evidence/`。
