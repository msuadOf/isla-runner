# 简报：全量重筛暴露的三类问题（sol high，2026-12-01）

依据 [clause-screen3](result-clause-screen3.md)：在 isarch `9a5aebd3` 加新 IR 上，345 项 clause 中 217 项完成、98 项到限、7 项出错、23 项无编码。三个任务共用本简报，每个任务只做启动指令指定的那一节。复现脚本是 `output/clause-screen3-20261201/resume-home/scripts/repro.py <clause> <秒>`。

## `crypto-regress50`：向量密码类 clause 变慢定位

- **现象**：
  - 上一轮在 `d995a40c` 加旧 IR 上，VAESEM 用 106.81 秒、VAESKF1_VI 60.13 秒、VAESKF2_VI 81.69 秒、VSHA2MS_VV 68.35 秒、ZVKSHA2TYPE 73.64 秒完成；
  - 本轮都在 120 秒到限；
  - 放宽到 600 秒后，VAESKF1_VI 283 秒、VAESKF2_VI 205 秒、VSHA2MS_VV 456 秒完成，VAESEM 仍到限。
- **先分清是 IR 还是 Isla**：
  - 同一新 IR 下对照 `d995a40c`、`7c61e199` 和 `d77c384c`（isarch 最新头）；
  - 再用 `d77c384c` 对照新旧两份 IR；
  - 每个配对同机、同时启动，`-T 32`，程序限时 300 秒起步。
- **若是 Isla 回退**：沿 isarch 的第一父链二分到具体合入（`git log --first-parent 7c61e199..isarch`）。说明多做了什么工作：在哪个站点（文件:行号）、次数、耗时。给出不放弃合并能力的修法，并实施，先写红绿测试。
- **若是 IR 变化**：说明是哪处 Sail 或 IR 的差异导致的。给出 Isla 侧的通用修法并实施；如果没有合适的修法，就只报告。
- **验收**：
  - 五个 clause 在 120 秒档恢复完成，或不慢于上一轮；
  - RIVVTYPE、MVVMATYPE、VAESDM 不回退；
  - 冻结 SD／LOAD 跑 600 秒不变慢；
  - 全矩阵和库测试通过。

## `loop-domain50`：30 个循环控制量站点未证成有限域

- **现象**：
  - 30 个站点判为 `finite_domain_unproven`，逐一核对 Sail 源码，循环都有迭代上界；
  - 主要在 `read_vreg_seg`（`vext_utils_insts.sail:591/594/596`，涉及 5–7 个 clause）、`process_vl*seg`／`process_vs*seg`／`process_vlre`／`process_vsre` 系列（`vext_mem_insts.sail`），以及 `vmem_read_addr:198`、`vmem_write_addr:272`（`vmem_utils.sail`）；
  - 全表见 screen3 报告的"符号循环控制量"一节。
- **要做的**：
  - 每类挑一个代表，查清上界在 Sail 里来自哪里，例如 `nf`、`EMUL`、`num_elem`，或分段数 n∈{1,2,4,8}；
  - 查清执行器为什么证不出来：上界经过了什么运算、`finite_domain.rs` 缺哪种构图或上界规则，还是缺可枚举的来源；
  - 冻结 SD 上同一个分段循环能拆片，查清这里不同在哪；
  - 用通用的有限域规则补上，不按函数名硬编码；
  - 先写红绿测试，加一个最小 Sail 回归场景，放进合适的子目录。
- **不变量**：
  - 推出的候选集合必须是真实取值的超集；
  - 精确枚举的结论不变；
  - 符号循环判定只能减少，不能增多。
- **验收**：
  - 30 个站点里大部分转为可拆片；
  - 涉及的 clause 在 120 秒档跑一遍，报告完成、到限的变化；
  - 冻结 SD／LOAD 跑 600 秒不变慢；
  - 全矩阵和库测试通过。

## `pmp-rss50`：PMP 地址寄存器附近内存超限（先诊断）

- **现象**：
  - STORECON、VLXSEGTYPE 在 `pmpReadAddrReg@42`（`pmp/pmp_regs.sail:75:2`）触及 16 GiB 上限；
  - VSXSEGTYPE 在 `clint_store@250`（`sys/platform.sail:169`）触及 16 GiB 上限；
  - VLRETYPE 在 `pt_walk@14`（`sys/vmem.sail:87`）OOM；
  - 都是 600 秒档的结果。
- **要回答**：
  - 内存涨在哪：路径数、区域臂数、SMT 表达式、事件、缓存中的哪一项；
  - 为什么在 `pmpReadAddrReg` 这里涨：PMP 地址寄存器数组在符号下标下展开？读出的值被复制到每个臂？
  - 与冻结 SD／LOAD 的 PMP 路径有什么不同。后者峰值 RSS 只有 14.5 GiB，但跑了一小时。
- **做法**：
  - 先用 30 秒、120 秒档采样 RSS 曲线和诊断计数，拿到数据就迭代；
  - 给出 1–2 个修法候选，标明文件:行号、语义为什么不变、预计收益；
  - 修法明确、改动不大时，可以直接实施，先写红绿测试；否则只报告。
- **验收**（实施时）：
  - 四个 clause 在 600 秒档不再触及内存上限；
  - 冻结 SD／LOAD 跑 600 秒不变慢；
  - 全矩阵和库测试通过。

## 通用规则

- **工作树**：用 git worktree 建在 `.worktree/isla-<任务名>-20261201`，分支 `perf/<任务名>-20261201`，基于 isarch 最新头（`d77c384c` 或之后）。不复制源码，cargo target 放在 worktree 内。
- **提交**：一个功能一个提交，实现和测试放在同一个提交里。提交说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。
- **禁止事项**：
  - 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；只写本任务报告；
  - 不加开关、白名单、探索限制、环境变量；
  - 不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- **库测试**：缺省并发，`--skip i128_to_i64`。
- **节点**：优先用 4090，不指定 preston，`-T 32`。三个任务并行，注意内存。交付前 rebase 到 isarch 最新头。
- **长任务**：交给 scheduler，不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-<任务名>.md`，中文，先写结论，再写实现（文件:行号）、测试、证据和提交号。
