# 简报：可并行的三项（sol high，2026-11-30）

三个任务共用本简报，每个任务只做启动指令指定的一节。三者互不依赖，也不依赖在跑的合入任务。

## `ir-regen27`：用当前 isla 重新生成全符号 RV64 IR

- **背景**：clause 筛查和冻结 SD／LOAD 用的 IR 来自 Sail `446fb477`、Sail-RISC-V `2edce019`，以及当时的 isla-sail 插件。它缺少后来合入的映射整数域修复 `c7b974156`，导致 VSXSEGTYPE 的 4 个错误叶，以及 VLSEGTYPE 的另 4 个错误叶（见 [vec-errors18](result-vec-errors18.md)）。
- **做法**：
  1. 按 [specs/ir-workflow.md](../../specs/ir-workflow.md) 用当前 isarch（`79d97c83` 或之后）的 isla-sail 插件重新生成同配置的 RV64D IR：VLEN 128，ELEN 64；生成命令与旧 IR 的来源记录一致，只换插件版本。
  2. 记录来源：Sail、Sail-RISC-V、isla 的提交号，生成命令，IR 哈希。哈希只作来源记录，不作为有效性门槛。
  3. 产物放 `output/ir-regen27-20261130/`。
- **验证**：
  - 用新 IR 对 VSXSEGTYPE、VLSEGTYPE 各跑 120 秒短测，确认上述错误叶消失；剩下的应是模型断言可达造成的正确失败叶。
  - 用新 IR 对冻结 SD／LOAD 各跑 120 秒，确认拆片位置和段数与旧 IR 一致：SD `@49→@298`，LOAD `@94→@277`，`n=1/2/4/8`。
  - 有差异就如实报告。
- **不做**：不跑全量 clause 筛查。全量重筛等主线合入后另派。

## `amo-diag27`：AMO 在 600 秒触发 RSS 保护（先诊断）

- **背景**：[clause-screen2](result-clause-screen2.md) 中，AMO 在 120 秒档停在 `phys_access_check`（`sys/mem.sail:182`）；600 秒档跑到 204.5 秒触发 RSS 保护，停在 `pmpCheck`（`pmp/pmp_control.sail:124`）。
- **要回答的**：
  - 内存是被什么吃掉的：路径、片段、事件、表达式 DAG，还是缓存？
  - 在哪个 Sail 站点开始暴涨？
  - 和 LOAD／STORE 的分段访存循环是不是同一问题：读、写各走一次 `vmem_*_addr`？
  - 有没有次数不透明、无法证明有限的循环？若有，**立即停下汇报**。
- **做法**：
  - 基于 isarch 最新；
  - 短测由短到长：30 秒、60 秒、120 秒；
  - 记录 RSS 曲线和热点（文件:行号、次数、耗时）；
  - 只诊断，不实施；给出修法候选，由 Claude 定夺。
- **约定**：原子相关的修复将来走独立分支。本任务只诊断，不提交生产代码。

## `fflags-diag27`：`F_MADD_TYPE_D` 的 `accrue_fflags` 慢查询（先诊断）

- **背景**：[float-sym18](result-float-sym18.md) 与 [vec-fp-fix22](result-vec-fp-fix22.md) 的结论：
  - `accrue_fflags`（`fdext_regs.sail:523`）占已记录 Z3 查询时间的 98.7%；
  - `neq_bits` 为具体化布尔值，查询 `old == (old | flags)` 的两种取值；
  - 基线 9 个慢查询均返回 SAT；
  - 用位域试值复用见证的试改无效，已撤回。
- **要回答的**：
  - 这条查询为什么慢：公式规模多大？是哪类软浮点表达式（`softfloat_symbolic_*.sail`）让 Z3 吃力？
  - 这里为什么需要具体化这个布尔值？Sail 层面是 `if` 分支，还是写 fcsr 时比较？
  - 能否不具体化、让两臂带守卫合并？依据是"能合并就合并"，以及"用循环模拟的运算作原生运算"的原则。
  - 能否通过有限域判定、结构判定，或把相关软浮点原语接成原生原语来避免查询？
- **做法**：
  - 基于 isarch 最新；
  - 30–60 秒短测并加探针，只诊断，不实施；
  - 给出 1–2 个能降一个数量级的修法候选，由 Claude 定夺。

## 通用规则

- 源码、构建一律用 git worktree：`.worktree/isla-<任务名>-20261130`，分支 `perf/<任务名>-20261130`。不复制源码，cargo target 放在 worktree 内。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型。
- 提交说明用 `类型(范围): 中文描述`。计划编号和任务名不进代码、提交说明。
- 节点优先 4090，不指定 preston；`-T 32`。长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。
- 汇报只写 clause 名、Sail 文件与行号、函数、计数、耗时和复现命令，不展开指令语义。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-<任务名>.md`，中文：先写结论，再写证据位置。
