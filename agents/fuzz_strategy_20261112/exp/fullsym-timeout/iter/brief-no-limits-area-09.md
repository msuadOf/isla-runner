# 只读审计：找出 Isla 符号执行/path merge 里的"探索限制"，列清单并给出去除方案（不改代码）

## 用户的要求（2026-11-18，三令五申）
**不要限制，不要限制，不要限制。** 符号执行与 path merge 里所有**探索类限制**一律默认不设：区域步数预算、嵌套深度、片段数上限、`max_forks_per_branch`、`max_forks_per_path`、`max_backjumps_per_loop`、`max_path_depth`、`max_fork_pct_per_branch`/`max_fork_pct_check_delay`、`on_limit_reached`（truncate 等）、分支/循环限制区域、`case_quota`、有限域大小上限（`finite_domain_max`，默认 64）、各种写死的数值常量/截断/采样上限等。目标是 path merge 之后尽量完整地把信息带进 DAG。**只保留与 Isla 符号执行无关的外层硬限制**：时间限制（程序/路径超时、scheduler 外限）、内存限制（RSS/scope 上限）。`Workaround` 目录（`sail-riscv/configs/isla/workarounds/*.toml`）里关于执行限制的条目全部关闭/失效/注释都可以。另：默认忽略寄存器与变量的读写次序（见另一个任务，这里不处理）。已写入 `isla/agents/guides.md`「探索限制一律默认不限制」。

## 本审计的范围
只审计你负责的**区域**（下面「你的区域」）。其它区域另有审计员并行在做（共 10 个），不要越界，也不要修改任何文件（只读，不跑 cargo/isarch；可以用 rg/sed/git 读源码与配置）。

## 判定标准
- **探索限制**：任何会截断、拒绝、停止、采样、丢弃或限定符号执行探索的上限/阈值/开关，包括：数值常量（`const MAX_*`、`LIMIT`、`CAP`）、配置字段及其缺省值、校验器里的上界、CLI 选项缺省值、`take(N)`/截断/采样、预算、深度、嵌套、片段数、fork 数、回跳数、枚举候选数上限、查询/求解资源上限（`rlimit`、`bool_proof_rlimit`）、策略性 `Off` 模式（`merge_policy` 的 `Off`/`Adaptive` 阈值）等。
- **保留（外层硬限制）**：时间限制、内存限制。
- **诊断类上限**（日志/事件缓冲/导出份数，如 probe 事件 250,000 条、慢查询导出份数）**不影响探索结果**：列出来标注"诊断，不动"。
- 拿不准的，列出并写明不确定在哪。

## 每一项必须给出（表格）
| 文件:行号 | 名称/键 | 现在的缺省值或写死值 | 它如何限制探索（会截断/拒绝什么，影响 DAG 的哪部分） | 去除方案（删除 / 缺省改为不限 / 配置项保留但缺省不限 / 保留（硬限制或诊断）及理由） |
并回答：**"这个限制现在还在不在、缺省是否生效？"**（用 git/源码核对，不要凭记忆；用户之前说过要去掉的，要确认有没有真的去掉）。

## 报告
写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/<你的区域文件名>`（绝对路径，新文件；不要改 result.md、不要改源码）。中文，先结论（本区域共几项探索限制、几项缺省生效、几项已去除、几项诊断/硬限制），再逐项表格，最后"建议的改动清单"（可直接交给实现者逐条执行，写清文件:行号和改成什么）。检索方法也写上（你 grep 了什么），便于复核漏项。

## 规则
只读；单步 30 分钟无进展停下汇报；术语：fuzzing 语境写 corpus / corpus entry。

## 你的区域：全仓写死数值上限扫描
范围与关注点：在 `isla/isla-lib/src/`（排除 area-01 至 area-04 已覆盖的文件，也可交叉核对）与 `isla/src/` 内做**通用模式扫描**：`rg -n "const [A-Z_]*(MAX|LIMIT|CAP|BUDGET|DEPTH|QUOTA|BOUND|THRESHOLD)[A-Z_]*"`、`rg -n "\.take\(|truncate\(|min\(.*[0-9]{3,}|> *[0-9]{3,}|>= *[0-9]{3,}"`、`rg -n "unwrap_or\([0-9]{2,}\)|default.*[0-9]{3,}"`、`rg -n "usize::MAX|u64::MAX|u32::MAX"`（带"哨兵=无限"含义的要核对是否真无限）、`rg -n "retries|retry|attempt"` 里的重试上限、`rg -n "sample|sampling|stride"` 等。逐项判断是否是探索限制，给出清单；也核对**"哨兵值其实是限制"**的情形（如 `0` 表示关闭或 `-1` 表示无限，是否被某处当成真实上限使用）。

报告文件名：`area-09-hardcoded-caps.md`
