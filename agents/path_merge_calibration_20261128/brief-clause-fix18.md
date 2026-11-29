# 简报：clause 续筛暴露问题按类诊断与修复（2026-11-29）

本简报由四个并行任务共用，每个任务只做启动指令指定的那一节。

## 背景

[clause-screen2 报告](result-clause-screen2.md)（120 秒短档，335／345 有结果）：206 完成、98 到限、10 出错、21 无编码。到限中主题 A（分段访存循环）占 7 个，由别的任务处理，这里不管。复现命令见报告，先 `source ../../tmp-codex/clause-screen2-20261129/repro.sh`，冻结输入和配置见 `output/clause-screen2b-20261129/`。

## 各任务

### `vec-errors18`：出错的 10 项（sol high）

- **对象**：
  - `VLSEGTYPE`（共 5 项）：`vext_mem_insts.sail:96`；
  - `VSXSEGTYPE`：`assert_nfields`，`vext_control.sail:82`；
  - `VVTYPE`：`read_vreg_extra`，`vext_control.sail:353`；
  - `VFWMACCBF16_VF`：`zvfbfwma_insts.sail:80`，扩宽 LMUL 断言先于非法指令检查触发；
  - `BITYPE`、`C_BEQZ`、`CSRImm`：这三项的数据来自第一批筛查，那时 `edc514af`、`cbceeaab` 还未合入。用当前 isarch 复测确认是否已消失。
- **要回答的**：每项出错是哪一种？
  - (a) 模型自身的断言在全符号前态下可达。例如 vtype／LMUL／EMUL 的非法组合，Sail 用 assert 而不是非法指令表达。
  - (b) 配置缺口。例如扩展开关、CSR 合法值约束没写进 `isla/configs/riscv64_xiangshan_fullsym.toml`。
  - (c) Isla 缺陷。
- **修法**：
  - (b) 补配置。约束要按 RISC-V 标准与 XiangShan 的合法值来写，不得为了消掉报错而过度收窄前态。
  - (c) 修 Isla，先红后绿。
  - (a) 不改模型，只写清楚可达条件，以及它在 DAG 里是不是正确的失败叶。
  - 每类修法单独提交。

### `clint-load18`：CLINT 读写在 600 秒到限（sol high）

- **对象**：
  - `C_FLD` 在 `clint_load`（`sys/platform.sail:76`）到限；
  - `C_FSD` 在 `clint_store`（`sys/platform.sail:174`）到限；
  - 120 秒档的 `LOADRES` 在 `zero_extend`（`prelude.sail:90`）。
- **参照**：[clint-admit6](result-clint-admit6.md) 和 [seg-width7](result-seg-width7.md)。STORE 的 SD／SW 曾卡在 `clint_store` 取 `data[0]`，原因是段宽为符号，已由 `a491b13c` 在拆片时把段宽具体化修掉。
- **要回答的**：浮点读写和保留读走的是不是另一条没有被覆盖的路径？比如段宽或数据宽仍是符号，或者 `clint_load` 侧没有对应处理。
- **修法**：通用、语义保持的修法直接实施，先红后绿；补一个最小 Sail 回归场景，放 `test/path-merge/scenarios/`，用新编号 H7 起，判据写死逐输入结果。
- **原子访存**：`LOADRES` 属于原子相关。原子相关的改动按约定**单独提交到另一条分支** `perf/clint-load18-atomic-20261129`，不合主线，由用户手工 review。

### `float-sym18`：浮点 18 项与待定位 5 项到限（sol high，先诊断）

- **对象**：
  - 代表 `FVFMATYPE`：120 秒停在 `riscv_f64_result_bits`（`softfloat_symbolic_f64.sail:12`），600 秒停在 `riscv_f16MulAdd`（`softfloat_symbolic_f16.sail:43`）；
  - `FVFMTYPE`：600 秒停在 `fp_ge`（`vext_fp_utils_insts.sail:270`）；
  - 待定位的 5 项，代表 `F_MADD_TYPE_D`：停在 `accrue_fflags`（`fdext_regs.sail:523`）。
- **要回答的**：时间花在哪里？
  - 符号浮点原语本身的求解；
  - 向量元素循环乘以每元素一次浮点运算；
  - 舍入模式／fflags 等控制量没有按值拆。

  按"循环展开"的思路判断：向量的 vl、vtype、舍入模式是控制量，应按具体值拆；元素数据才是要合并的数据。再按项目约定判断：用"位运算＋循环"模拟的运算（如 clmul）在 Isla 里应作为原生原语处理，不保留循环实现。
- **交付**：给出前 3 个热点（文件:行号、次数、耗时），以及能降一个数量级的修法候选。先不实施，由 Claude 定夺。

### `vec-loop18`：向量整数 27 项、向量密码／位操作 16 项到限（sol high，先诊断）

- **对象**：
  - 代表 `RIVVTYPE`：`init_masked_source`，`vext_utils_insts.sail:438`；
  - `VAESDM`：`get_V_bits`，`vext_regs.sail:233`，600 秒档 181 秒完成；
  - `MVVMATYPE`：600 秒档 134 秒完成。
- **要回答的**：
  - 向量元素循环的次数是不是符号值（例如 `num_elem` 依赖符号 vtype／vl）？
  - 控制量有没有在循环入口按具体值拆开？
  - 每轮的数据有没有带守卫合并？
  - 最慢的位置在哪里（文件:行号、次数、耗时）？
  - 次数为不透明符号、又无法证明有限的循环，**立即停下汇报**。
- **交付**：能降一个数量级的修法候选。先不实施，由 Claude 定夺。

## 规则（四个任务通用）

- 源码、基线和探针构建一律用 git worktree：
  - 工作树放 `.worktree/isla-<任务名>-20261129`，分支 `perf/<任务名>-20261129`；
  - 也可以在 `/tmp`、`/var/tmp` 下 `git worktree add`，但**不得复制源码**；
  - cargo target 放在工作树内，用完 `git worktree remove`；
  - 有里程碑才提交，中文提交说明。
- 基于 isarch 最新（`f41ed31b` 或之后）；用实际 isarch 的 `-T 32`；节点优先 4090，不指定 preston。
- 定位类实验按规矩由短到长：30 秒、1–2 分钟起步，数据够了就取消，最长 600 秒；程序限时与外限都写进报告。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不在 Isla 里硬编码模型函数名，模型相关的限制做成配置；不改 Sail 模型语义。
- 并行任务很多，本机负载高，注意内存：
  - `join-2h13`；
  - `native-share15`；
  - `merge-recheck17`；
  - `pin-shape13` 与 `pin-*16`。

  长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。
- 汇报只写 clause 名、Sail 文件与行号、函数、计数、耗时和复现命令，不展开指令语义。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-<任务名>.md`，中文：

- **先写结论**：问题是什么、属于哪一类、修了什么，或候选修法与预计收益；
- **再写**证据、提交号和工作树路径。
