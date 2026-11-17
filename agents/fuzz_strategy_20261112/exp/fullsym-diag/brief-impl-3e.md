# 第 3e 块：3c 对 3a 的语义等价人工抽检（只读，不改源码，不提交）

先读 `.claude/skills/use-codex/SKILL.md`、`impl-3d-result.md`、`impl-3d-evidence/`。语言：中文，先结论后细节，用白话。

## 背景
3c（工作树 `.worktree/isla-genmerge-20261114/`，`target/release/isarch`）全符号 LOAD/STORE 已在 2 小时内跑完。3a（`impl-3b-evidence/isarch-before`）STORE 84 分钟完整，LOAD 内存超限。3d 只做了每边 3 份样本的 judge，3a 交叉 judge 超时。现在要更大范围地确认 3c 没有改变语义。

## 做法（以人工查看为主，不写通用验证脚本；一次性的小提取命令可以用）
1. **多样本一次 judge**：加载 3a STORE 缓存很贵（约 27 GiB RSS、>25 分钟），所以把尽量多（目标 ≥30，覆盖不同守卫类：正常、各类异常、跨页、各种 PTE 位组合）的 3c 新代表放进**同一次** 3a STORE judge；3a 外限放到 90 分钟。3c STORE/LOAD 同样批量 judge。通过 scheduler 的 append_queue 提交，回合内等结果，不留脱离进程。
2. **反向**：3a STORE 缓存导出的代表（class_cap=1），放进 3c STORE 缓存 judge。
3. **人工看**：逐条看返回记录里 result、前后寄存器、前后内存、isa_state、terminal 类型是否一致；对不一致或缺失的逐项追到原因。
4. **读改动**：读 3b（`isla-lib/src/ir/regions.rs` 的同步常量剪枝）与 3c（`executor/region_merge.rs` 的读条件共享）的 diff，人工判断有无可能改变语义的地方，写出你的判断依据（不是测试通过即可）。
5. **mip 字段缺失**：3d 里 3a STORE 返回的 pre/post_registers 缺新代表带的 `mip=0`。查清这是 (a) 两个版本记录的寄存器集合不同（记录/导出问题），还是 (b) 3a 在该路径上实际没读写 mip（语义问题）。给出证据：两版对同一输入的寄存器记录逐项对照，并看导出与 judge 里寄存器集合是怎么来的。结论必须明确归类为正确性问题还是记录差异。

## 边界
- 不改源码、IR、T1 目录、其他工作树；不提交。
- 机器：走 scheduler，不另起 controller、不停 daemon。
- 不要为"核对"算哈希。
- 总预算约 2 小时；超过就把未完成项如实标出。

## 交付
`impl-3e-result.md`（同目录），顶部一段白话结论：抽了多少、覆盖哪些类、有没有发现不一致、mip 的归类。证据放 `impl-3e-evidence/`。
