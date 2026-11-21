# 查因 C：Sail 还原收尾、translateAddr/SATP 现状、translationMode 的 solver_unknown


## 共同背景
smt-long3（带 SMT，LOAD/STORE 各 -T 32，2 小时，isla `isarch@5af7617e`，还原版 IR，父仓 `a3ba3310`）未生成完整 DAG。报告在 `result.md` 章节"带 SMT 长跑第三轮（含错误叶认证优化）"（约 13762 行起），原始数据在 `.worktree/isla-smt-long3-20261121/artifacts/`（raw.log、progress.tsv、comparison.md、log-evidence.json、scenario.toml、load/、store/）。用户要求：**每一个现象都要查清"是什么原因"，不是只描述现象**。给出因果链和证据（日志行、IR/Sail 位置、小复现、计数），分清"已证实"和"推测"。本简报是**只做诊断**：除非明确写了可改，不改生产源码，不改默认配置，不为让数据好看而放宽限制（不具体化前态、不关 PMP/misaligned、不改 Sail 标准行为）。
## 规矩
中文；实验走 scheduler 或本机 `-T 32`、预算由小到大（30 秒/1–2 分钟起，够判断即停）；本机另有其他任务，不要碰别人的进程和文件；不留脱离会话的进程，长任务在本回合内等结果；不 push、不动 T2（fuzz*）；git 只在自己的 `.worktree/` 分支；报告写绝对路径 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节（写前重读、局部编辑），原始数据放 `raw/<名字>-20261121/`；汇报先结论后例子，白话。每个现象的结论格式：现象 → 直接原因 → 根因 → 证据 → 建议的修法（不实施）。

## 任务
### 2. translateAddr / SATP 热点是否已解决？
历史：SATP 可取多值，`satp_mode_width_forwards` 的候选宽度 32/39/48/57，汇合处 `return : I64` 具体值不同导致 `concrete_required` 内层拒绝，`translateAddr@13` 长期零结束。后续合入了"具体值合并（Val::Guarded）缺省开"、零扩展位宽有限域、恒假分支修复等。
- 在**当前 isarch 头 + smt-long3 同配方（还原版 IR）**上，统计 translateAddr/translateAddrWithPBMT 实例在 smt-long3 的 raw.log 里的结束/在途/拒绝（按 `satp_mode_width_forwards`、`translationMode@56`、`pt_walk` 站点）；再做 LOAD 全符号 5 分钟无 SMT 探针（本机 `-T 32`）对比。结论必须明确：SATP 模式多值引起的拒绝是否消失；translateAddr 是否已能完整结束；若仍卡，卡在哪个站点、什么原因（因果链）。
### 3. `translationMode@56` 的 solver_unknown（39/53 次含嵌套回退）
查清 Unknown 的 Z3 原因、对应公式（SATP.MODE/MPRV/MPP/特权级的组合）、为什么是 Unknown 不是 SAT/UNSAT，及是否因 SATP 多值（32/39/48/57）枚举造成。给修法建议（不实施）。

2. translateAddr/SATP 必须得出明确结论，查清根因后尝试修复方案（独立 isla 分支，30 秒/1–2 分钟/5 分钟阶梯对比，失败的尝试也保留结果）。用户决策时要看到：原因、方案、每个方案的尝试结果。不合入。
