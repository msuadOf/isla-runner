# 简报：向量／浮点 clause 的四个与循环拆片无关的热点（sol high，2026-11-29）

## 背景

[vec-loop18](result-vec-loop18.md) 与 [float-sym18](result-float-sym18.md) 的诊断各给出了候选修法。循环入口按控制量拆片由 `h5-split20` 统一做，本任务**不管**。本任务只做下面四项与拆片无关的修复，每项一个提交，实现与测试放在同一提交里。

1. **`MVVMATYPE` 的 `mult_to_bits_half` Low 臂**（`core/arithmetic.sail:93`）：短档 819 次范围证明，合计 100 秒。低半乘积在同宽下等价于原生位向量乘法。用已有的 `const_primops` 或原语替换设施（`cbceeaab` 已支持用配置替换 Sail 函数），把它接成原生运算，接法写进 `isla/configs/riscv64_xiangshan_fullsym.toml`。不得在 Isla 里硬编码模型函数名。若该函数还有 High 臂等其他调用，要保证语义不变。
2. **`RIVVTYPE` 的 `init_masked_source`**（`vext_utils_insts.sail:434–438`）：逐元素合并掩码 550 次，合计 104 秒。`init_masked_result:394` 已用 `isla_init_mask` 原语一次构造整个掩码，可作参照。同样用配置替换的方式让 `init_masked_source` 一次构造，保留每位的 `vl`、`vstart`、实际元素数和原掩码条件。**不改 Sail 模型源码。**
3. **`VAESDM` 的 `set_V_bits` 写回拒绝**（`vext_regs.sail:244`，`write_register_from_vector`）：循环区域被拒 32 次，合计 38 秒。这里的 5 位索引经无符号扩展后，32 项寄存器向量正好覆盖它的完整值域。让 `write_register_from_vector` 沿索引的窄位向量来源证明下标范围，从而允许带守卫写回、不必拒绝。其他索引的越界行为保持不变。目标是同站点拒绝从 32 次降到 3 次以内。
4. **`F_MADD_TYPE_D` 的 `accrue_fflags`**（`fdext_regs.sail:523`）：该站点占已记录 Z3 查询时间的 98.7%。先查清这些查询问的是什么。若是"延后 fflags 更新条件是否可满足"一类问题，优先用已有的结构判定或见证代替原生查询，并说明语义为什么不变。不值得改的，写明原因后停下。

## 步骤

1. 工作树 `.worktree/isla-vec-fp-fix22-20261129`，分支 `perf/vec-fp-fix22-20261129`，基于 isarch 最新（`bf1a85fa`）。用 git worktree 方式，不复制源码。
2. 每项先红后绿：Rust 单测，或最小 Sail 场景（放 `test/path-merge/scenarios/`，新编号接 E7、H8 之后，按集成分支 `perf/pin-integrate-20261129` 的运行器格式写死划分与逐输入结果）。然后各做一次 30–60 秒短测，复现方式见两份诊断报告，报告同站点的次数和耗时变化。
3. 回归：
   - `make -C isla test-path-merge`，从上层运行，输出放 `output/vec-fp-fix22-20261129/`，逐格一致；
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`）、`python3 -m unittest discover -s test/path-merge`、`cargo fmt`；
   - 改了配置的，另跑全符号配置下冻结 SD／LOAD 各 120 秒，确认没有变差。

## 规则

- 提交说明用 `类型(范围): 中文描述`。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型源码，模型相关的替换只能写在配置里。
- 并行任务：
  - `h5-split20`：改循环拆片来源追踪，范围扩到向量循环；
  - `seg-scope20`：改 `smt/finite_domain`、回边；
  - `native-share15`：改 `arithmetic.rs`；
  - `merge-recheck17b`：改执行器。

  提交前 rebase 到最新 isarch。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。
- 汇报只写 clause 名、Sail 文件与行号、函数、计数、耗时和复现命令，不展开指令语义。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-vec-fp-fix22.md`，中文：先写结论（四项各修了什么、同站点降了几倍），再写实现（文件:行号）、测试和提交号。
