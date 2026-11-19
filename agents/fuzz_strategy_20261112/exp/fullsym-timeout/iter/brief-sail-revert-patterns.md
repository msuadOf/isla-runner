# 把"为符号执行手工改过的模型写法"还原成改动之前的样子（Sail 模型审计与还原）

## 背景与决定（用户 2026-11-18）
历史上用户 `msuad`（git 作者名，邮箱 1445617868@qq.com）为了让 Isla 符号执行能跑，手工改过 Sail 模型，主要两种写法：
1. **复制粘贴多份、岔出很多条路**：例如 `model/extensions/I/base_insts.sail:285` 的 `execute LOAD` 把 `vmem_read(..., width, ...)` 按 `match width { 1 => ... 2 => ... 4 => ... 8 => ... }` 展开成 4 份几乎相同的臂（STORE、LOADRES/AMO（`A/zalrsc_insts.sail`、`A/zaamo_insts.sail`）、FP load/store（`FD/fext_insts.sail`）等同类，提交 `aad1e554` "解决因为sail-riscv过度泛型导致符号执行探索空间爆炸" 动过 7 个文件）。每个臂里都有一整份页表遍历/PMP/PMA，重的部分被执行 4 遍，顶层多出 4 条路，路径合并（path merge）更复杂。
2. **包一个以 `assert_` 开头的"空函数"做 dispatch**：函数里 `match` 一个整数/枚举值，每个取值一条（几乎）空的臂，用来把符号值的取值域告诉符号执行（例如 `model/extensions/V/vext_control.sail` 里的 `assert_sew`、`assert_lmul_pow`、`assert_widened_sew`、`assert_sew_32`、`assert_nfields`、`assert_vector_num_elem_upto_*` 等；提交 `0a6375a5` "V扩展assert限制取值范围" 动了 vext_arith_insts、vext_control、vext_utils_insts、vext_vm_insts、zvbb、zvkg 等文件及 `model/core/arithmetic.sail`）。

用户的判断：现在 isarch 已通过**符号执行编码映射 `encdec_forwards` 得到合法编码的路径条件**来确定字段取值范围（见 isla `src/isarch/encoding.rs`；Sail 映射里的 `when ...` 守卫与 `width_enc` 等映射把非法值剔除），输入字段的取值域因此已确定，这类 dispatch 空函数应已不再必要；复制粘贴的展开也应还原，**交给路径合并去合**。用户记得改过"好多地方"，要求：这两类改动一律还原为改动之前的原始写法；其它不属于这两类的改动保持不动。

## 工作树
`.worktree/sail-revert-patterns-20261118`（Sail-RISC-V 子模块的工作树），分支 `fix/sail-revert-symbolic-patterns-20261118`，基于子模块 `isarch` 分支 `d877550e`。只改这个工作树。**不要碰**另一个未合入的 Sail 工作树 `.worktree/sail-reserved-classify-20261117`（分支 `fix/sail-reserved-classify-20261117`，等用户审核）。Isla 仓库在 `/data1/baiyifan/workplace/isla-runner/isla`（当前 isarch 最新），生成 IR 要用它。

## 步骤（详细）
1. **审计（先写进报告，后改代码）**
   a. 列出 `msuad` 对 `model/` 的全部提交与改动：`git log --author=msuad -p --follow -- model/`（逐提交 `git show <hash> -- model/`）。对每个 hunk 分类：**P1** 复制/展开成多份（按常量逐臂展开）；**P2** `assert_*`（或 `Assert*`）空 dispatch 函数及其调用点；**P3** 为符号执行替换原语（循环模拟的运算改原生运算符、全域查表等，如 `perf(symbolic)` 系列 `e1e4f089`、`da73b441`、`b88854b1`、`bc5aa9a2`、`12ce9bba`）——**用户已决定保留，不还原**；**P4** 真正的功能/标准行为修改（Svnapot、Svpbmt、x0 直接为零、vstart 策略、segment 寄存器组检查、非对齐/PBMT 检查等）——**不还原**；**P5** 其它。
   b. 对每个 P1/P2 点，找出改动之前的原始写法（该提交的父版本对应文件，或上游 `master` 对应函数）。用表格写：文件:行号、函数、改动提交、类别、原始写法摘要、是否可无损还原。
   c. **P2 的必要性判断**：对每个 `assert_*` 函数及调用点，说明被约束的值（SEW、LMUL_pow、nfields、num_elem、width 等）的取值域是否已被 `encdec_forwards`（或 `decode`/编码映射的 `when` 守卫、`mapping clause encdec` 的字段格式）确定。用 Isla 实际验证，不要只靠阅读：重新生成 IR 后，对每个受影响 clause 用 isarch 做**短跑**（30–60 秒、无 SMT 或默认配置均可），看初始约束里该字段的取值范围是否已经是原先 assert 所写的集合，以及去掉 assert 后是否出现新的错误（panic、`No possible value for constructor`、类型错误、`unknown_extern`）。确认不再必要才还原；仍必要的保留并写明理由，原样列在报告里。
2. **还原**：对确认的 P1/P2 点，把写法改回改动之前的样子：P1 复原成对 `width` 等泛型值的单次调用（如 `vmem_read(rs1, offset, width, ...)`；注意 Isla 需要具体位宽——若还原后 Isla 因 `bits('n)` 宽度非具体而无法执行，**不要硬还原**，写明原因并列入"必须保留"，由用户决定方案）；P2 删除 `assert_*` 空函数及其调用。每次改动保持**标准行为不变**（不得改变任何已实现的标准行为；不得改变 PMP/PMA/页表语义）。逐文件逐函数提交（每个文件或每类一个提交），提交说明写清还原的是哪一类、对应原提交。
3. **重新生成 IR**：按 `/data1/baiyifan/workplace/isla-runner/specs/ir-workflow.md` 的流程（包括严格 workaround 与 IR 来源校验）生成还原后的完整 IR（rv64d 或当前使用的 `rv64d.ir` 同口径），输出放 `.../raw/sail-revert-20261118/` 之下，不要覆盖现有 `exp/cache/inputs/rv64d.ir`。
4. **行为验证**（有限、不过度测试）：(a) Sail 模型自带的单元测试（`model/unit_tests` 等，按 sail-riscv 自带构建方式）在受影响的文件上通过，数量写清；(b) 对至少这些 clause，用 isarch **默认配置**与还原前的 IR 对照：`LOAD`、`STORE`、`AMO`/`LOADRES`、一个 V 扩展算术指令（如 `VVTYPE`/`vadd`）、一个 V 扩展访存（如 `VLE`）——同一固定编码、同一前态，两侧 `solve-state` 的 `--check-samples`/judge 或样本输出**语义一致**（按字段比较，不是哈希；与之前签收口径相同，见 `raw/owed-verify-20261118`）；(c) 记录还原后各 clause 的路径数/终态数、短跑时间与还原前的对比（定位类，先 30 秒/1–2 分钟）。
5. **报告**：审计表、还原清单、必须保留清单（含理由）、IR 位置、验证结果、未验证项。**不合入**，由用户审核后再合。

## 规则
- 先检索再改，复用已有写法；Sail 代码保持标准行为；中文注释与文档；git 提交在本分支内由你完成（不 push、不动别的分支）；不得修改未列入还原范围的模型文件。
- 实验走 scheduler（本机优先、4090 辅助，不指定 preston；有 SMT 的短跑注意 4090 内存 62.46 GiB），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务也在跑，由 scheduler 调度，不自行改 -T；预算由小到大（30 秒/1–2 分钟起）；不过度测试。
- **报告写入路径必须用绝对路径** `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「Sail 模型符号写法还原」，写前重读、局部编辑），原始数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/sail-revert-20261118/`。**不要写进 Sail 子模块工作树里的 `agents/` 目录**（上一次有 Codex 把报告误写进了工作树内的相对路径）。
- 停止判据：单步 30 分钟无进展；还原会改变任何标准行为（先报告）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加说明（用户 2026-11-18，更正上文"必须保留"的悲观判断）
用户指出：isarch 已通过符号执行编码映射求出输入字段的取值范围（例如 `width ∈ {1,2,4,8}`），后续符号执行里它只会取这几个值，需要具体值的消费者应该能处理有限取值的符号量。**Isla 里已经有这个机制**：`isla-lib/src/executor/symbolic_length.rs` 的 `retry_symbolic_length` / `fork_symbolic_value`（约 :396 起）——当原语需要具体长度/整数而收到符号值（`ExecError::SymbolicLength` / `IntegerConversion` / `RetryCondition`，见 `executor.rs` :704、:1985 附近），执行器用 Z3 取模型候选值，按 `sym == 候选` / `sym != 候选` 分叉，直到取值穷尽（区域内走 `region_merge::feasible`）。因此原先按 `width` 手工展开 4 份很可能已不必要（当初展开的原因很可能是那时输入取值域还没有从编码映射得到，符号宽度不受约束导致枚举爆炸——请你在审计里核对 `aad1e554` 之前的提交说明/`isla-changelog.md` 的说法）。
请据此调整：**还原 P1 时，不要因为"位宽必须具体"就放弃**；还原后若某处触发 `SymbolicLength` 等错误，应观察执行器是否通过 `fork_symbolic_value` 自行按有限取值域拆分并最终成功；只有当它确实失败（panic、枚举不收敛、取值域不是有限小集合）时才列入"必须保留"，并给出失败证据（日志、IR 位置、Sail 行号）。另请在报告里记录：还原后各 clause 里 `fork_symbolic_value` 被触发的位置、次数与候选数（用已有诊断或加一个默认关闭的计数输出），以及无 SMT 模式下它是否能工作（它需要 Z3 模型枚举；无 SMT 时应不可用——如实记录，另有 Isla 任务在做不依赖 Z3 的有限域枚举）。
