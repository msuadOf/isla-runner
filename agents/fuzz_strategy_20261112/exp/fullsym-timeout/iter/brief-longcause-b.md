# 查因 B：内存 52 GiB、延后证明回退与枚举计数回绕


## 共同背景
smt-long3（带 SMT，LOAD/STORE 各 -T 32，2 小时，isla `isarch@5af7617e`，还原版 IR，父仓 `a3ba3310`）未生成完整 DAG。报告在 `result.md` 章节"带 SMT 长跑第三轮（含错误叶认证优化）"（约 13762 行起），原始数据在 `.worktree/isla-smt-long3-20261121/artifacts/`（raw.log、progress.tsv、comparison.md、log-evidence.json、scenario.toml、load/、store/）。用户要求：**每一个现象都要查清"是什么原因"，不是只描述现象**。给出因果链和证据（日志行、IR/Sail 位置、小复现、计数），分清"已证实"和"推测"。本简报是**只做诊断**：除非明确写了可改，不改生产源码，不改默认配置，不为让数据好看而放宽限制（不具体化前态、不关 PMP/misaligned、不改 Sail 标准行为）。
## 规矩
中文；实验走 scheduler 或本机 `-T 32`、预算由小到大（30 秒/1–2 分钟起，够判断即停）；本机另有其他任务，不要碰别人的进程和文件；不留脱离会话的进程，长任务在本回合内等结果；不 push、不动 T2（fuzz*）；git 只在自己的 `.worktree/` 分支；报告写绝对路径 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节（写前重读、局部编辑），原始数据放 `raw/<名字>-20261121/`；汇报先结论后例子，白话。每个现象的结论格式：现象 → 直接原因 → 根因 → 证据 → 建议的修法（不实施）。

## 要查清的现象（逐条给根因）
1. RSS 从 smt-long2 的 28–29 GiB 升到 52 GiB（匿名内存）。已知 Z3 分配估计 24.6/15.3 GiB、存活 Z3 context 33 个、驻留路径 6,656/9,334 条（多为错误叶）。问：52 GiB 的**实际构成**：用 `/proc/<pid>/smaps` 分组、jemalloc/glibc malloc 统计（可在 120–300 秒短跑里复现，同配置 `-T 32`，观察 RSS 随时间的增长曲线并按阶段采样）、Z3 `memory_high_watermark`/`Z3_get_statistics`、Rust 逻辑载荷（`--memory-stats`）逐项对账，给出每一块占多少 GiB、**增长是否随错误叶数线性**、每个错误叶保留多少字节、每个存活 Z3 context 平均持有多少。解释**为什么错误叶改共用求解器后内存反而高 2.8–4.3 GiB**（选择器字面量/临时 solver 未释放？还是更多路径活到了更晚？）。找出可释放的部分（例如错误叶保留的 checkpoint/定义是否可共享）。
2. `core/regs.sail:280:24` 范围证明被延后，7/12 次"首例带零出口义务且尚未验证便退出区域尝试"：为什么零义务还会回退？是哪条检查（`finish_region` 的哪个分支，给 `文件:行号`）触发？用 120 秒小窗口加日志复现并给出最小触发条件。
3. 枚举内置 check 计数回绕（出现 `18446744073709551592` 等值，12/18 次枚举完成时）：找到计数器的加减位置（`文件:行号`），说明为什么会出现"退出时小于进入时"（回滚恢复计数？线程间共享？），用小复现证明。该项**允许最小修复**：在独立分支 `fix/enum-counter-20261121`（基于当前 isla `isarch`，worktree `.worktree/isla-enum-counter-20261121`）先写红测再修，不改行为只改计数口径，通过相关单测后提交，不合并。
## 交付
章节"smt-long3 查因 B"：内存构成表（GiB）与增长曲线、因果链、可释放项清单与估算收益；两个机制问题的根因与触发条件。
