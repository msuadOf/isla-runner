# 简报：原子分支并入最新主线并验证（sol high，全权限模式，2026-12-02）

## 工作环境（全权限模式，因为要同时改 sail-riscv 和 isla 两个工作树）

- **sail-riscv 工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/sail-atomic-merge-20261202`，分支 `feat/atomic-merge-20261202`，基于 sail-riscv 主线 `569a6306`（即根仓库 master 的子模块指针）。
- **isla 工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-atomic-merge-20261202`，分支 `feat/atomic-merge-20261202`，基于 isarch `dbd933e4`。
- **可写范围**：只写这两个工作树、它们的分支，以及 `scheduler/runtime/`。不要动根仓库 master、isla 的 isarch、sail-riscv 的 isarch 分支，也不要改子模块指针。合入由 Claude 来做。
- **报告和产物**：放在 isla 工作树的 `codex-out/`。
- **构建或运行前**：先 `export TMPDIR=<isla 工作树>/codex-out/tmp`。
- **禁止**：rebase；push；使用 here-document；使用 `/dev/shm`。

## 背景

11-15 的原子分支一直没有合入，用户已决定合入。分支上的提交：

- **sail-riscv**：
  - `6cd7e818` `fix(atomic): 补全区域 AMO 权限并保留 SC 访问类型`：PMA 新增 `atomic_support` 等级（AMONone…AMOCASQ）；`pmaCheck` 对 `Atomic(op,…)` 按等级和宽度检查；SC 在拆分前检查自然对齐；SC 写回保留原 access 类型，以便检查 reservability。
  - `f84f95a6` `feat(atomic): 为 Isla 顺序模型加入可符号化的 reservation 状态`：项目变量 `ISLA_RESERVATION=true` 时，选用 `sys/isla_reservation.sail`。其中两个寄存器 `reservation_valid`、`reservation_addr`，加上可配置的 `reservation_set_size`，替代 extern 的 `match_reservation`。
- **isla**：
  - `7ffe669d`：PMA 原子等级的配置解析与编码，PMA record 由 10 个字段变为 11 个；香山九段 PMA 的 `atomic`／`atomic_support` 配置。
  - `d0ff6033`：把 reservation 两个寄存器符号化，并列入必输出；`regenerate_ir.py` 新增 `--variable`；`sys_reservation_set_size` 合法性检查。
- **根仓库** `feat/atomic-20261115`：只有设计和验证文档，在 `agents/fuzz_strategy_20261112/exp/pma-target/` 下的 `design.md`、`semantics.md` 等。先读这些文档，了解当时的设计。

试合并显示冲突：

- sail-riscv：`model/riscv.sail_project`；
- isla：`configs/riscv64_xiangshan_fullsym.toml`、`src/isarch/target/riscv/pma/tests.rs`。

## 要做的

1. **合并**：
   - sail-riscv：`git merge --no-ff f84f95a6`（它包含 `6cd7e818`）；
   - isla：`git merge --no-ff feat/atomic-20261115`。

   解决冲突时，以当前主线的结构为准，补入原子相关内容，不丢失主线已有的改动。合并说明写清冲突是怎么处理的。
2. **核对香山原子能力**：香山源码在 `/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan`，配置用 MinimalConfig。确认三件事，并按结果设置 DRAM 段的 `atomic_support`：
   - DRAM 是否支持 Zacas，支持哪些宽度：W／D／Q；
   - LR/SC 的 reservation 粒度是否为 64 字节；
   - MMIO 段是否拒绝 AMO、LR/SC。

   原则是"能配置就对齐香山"。在报告里给出源码依据（文件:行号）。
3. **重新生成 IR**：用合并后的 sail-riscv，执行 `scripts/regenerate_ir.py --variable ISLA_RESERVATION=true`，其余参数照当前 IR 的来源记录（`ir/provenance/rv64d.json`）。生成的新 IR 放在 `codex-out/`。不要覆盖 isla 仓库里已提交的 IR，除非仓库约定要一起提交，届时在报告里说明。
4. **兼容性**：合并后，PMA record 要求 11 个字段，所以旧的冻结 IR（10 个字段，`output/join-2h13-20261129/f41ed31b/sd-run/rv64d.ir`）配上带 `pma_regions` 的 TOML 会报错。
   - 按项目原则"配置布局不兼容，遇到旧格式就报错"，**不加兼容分支**。
   - 为 T1 的冻结 SD／LOAD 准备新 IR 对应的冻结 TOML：去掉 `const_primops` 里已经失效的 `match_reservation`／`cancel_reservation`／`load_reservation`，加入 `sys_reservation_set_size` 和 PMA 原子字段。输出放在 `codex-out/frozen-v2/`。
5. **验证**（不过度测试）：
   - sail-riscv 的 unit test，包括 `test_atomic`、`test_isla_reservation`；
   - isla：`cargo fmt --check`、isla-lib 库单测、isarch 单测，以及 `make -C <isla 工作树> test-path-merge` 全矩阵（6–8 片并行，只构建一次）。全矩阵用的是测试自带的 Sail 场景，不受 IR 影响；不得新增 FAIL。
   - 用新 IR 和新冻结 TOML 跑 SD、LOAD 各 600 秒，与旧 IR 加旧 TOML（isarch `dbd933e4` 构建）同机同时对照：无错误，到同一阶段的时刻不明显变慢。两小时验收另行安排，本任务不做。
   - AMO、STORECON、LOADRES 三个 clause 用新 IR 各跑 120 秒：无错误、无 panic。另外抽查 reservation 寄存器是否作为符号前态出现在输出里。
6. **提交**：两个工作树各自只保留合并提交，加上必要的适配提交。适配提交按功能拆分，说明写成 `类型(范围): 中文描述`。

## 规则

- 长任务交给 scheduler，节点优先 4090，`-T 32`。不留脱离会话的进程，结束前确认 controller 都已退出。
- 单步 30 分钟没有进展就停下汇报。
- 报告写到 isla 工作树的 `codex-out/result-atomic-merge69.md`，中文，专业词汇保留英文。先写结论，再写这几部分：
  - 冲突处理；
  - 香山原子能力的依据；
  - IR 与冻结 TOML 的变化；
  - 验证结果；
  - 两个分支的头提交号。
