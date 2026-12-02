# 简报：从旧 float/memory 分支中挑出 Sail 正确性修复，补进主线分支（sol high，2026-12-02）

**本任务只做修补，不合入。** 修补放在私有分支上，由用户 review 后再决定是否合入。

## 工作树

工作树由你自己新建：

- **sail-riscv**：`git -C /data1/baiyifan/workplace/isla-runner/sail-riscv worktree add -b fix/float-semantics90-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/sail-float-fixes90-20261202 isarch`，sail-riscv 的 isarch 当前为 `75a06ab1`。
- **isla**：只用来重新生成 IR 和跑测试，不改 isla 源码：`git -C /data1/baiyifan/workplace/isla-runner/isla worktree add -b check/float-fixes90-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-float-fixes90-20261202 isarch`。

本任务要同时写两个仓库的工作树，所以用全权限模式。正因为是全权限，下面这些禁令必须严格遵守：只写这两个工作树、`/var/tmp/codex-scratch/` 下对应的目录和 `scheduler/runtime/`；不碰主仓库、`output/`，以及其他工作树和分支；不合并，不改子模块指针，不 push。

## 公共规则

`agents/path_merge_calibration_20261128/brief-common-20261202.md` 必须遵守，尤其是：

- 共享 scheduler daemon，会话用 `default`，条目 id 以 `float90-` 开头，滚动提交；
- 32 GiB 内存上限；
- 构建目录放 `/var/tmp/codex-scratch/<工作树名>`。

## 背景

根仓库有两个旧分支 `float`（11-03）和 `memory`（11-07），指向的 sail-riscv 提交分别是 `0f7b8fbc6` 和 `d79d8b320`。相对 sail-riscv 的 isarch，`float` 有 33 个独有提交，可用 `git -C sail-riscv cherry -v isarch 0f7b8fbc6` 列出。`memory` 另有几个独有提交，其中 Svpbmt/PBMTE 已进入主线（`34903a1e`）。

这批提交分两类：

1. **为符号执行做的改写**，不改变语义，例如：
   - 显式区分 NaN 异常；
   - 只在活动 lane 执行；
   - 恢复纯返回数据流；
   - 用 `ite` 表达选择。

   现在的原则是不改 Sail 模型的已实现标准行为，性能问题交给 Isla 解决。所以这类**不要**补。
2. **正确性修复**：主线现在缺、按 RISC-V 规范或香山行为本该如此的修改。这类要补。

Claude 已确认的例子：

- `a6b027e6`、`dc9927e6`：`__isla_vector_vpr` 和 `__isla_vector_fpr` 快速路径写寄存器时，缺 `dirty_v_context()`、`dirty_fd_context()` 以及写回调。正常路径 `wF`/`wV` 会把 `mstatus.FS`/`VS` 置为 Dirty。主线冻结配置里两个开关都开着，所以当前符号执行的浮点、向量指令后态不会置 Dirty。
  - 快速路径是项目自己加的，不是上游代码；
  - 只补副作用，不要把 `ite`、`fregval_from_freg` 等改写一起带进来，除非证明它们是语义修复。
- `189ec45e`：BF16 `VFWMACCBF16_VF` 在没有活动元素时仍累计标量转换异常。
- `fcf7f388`、`4f09b37b`：FLI、BF16 指令的汇编文本错误。会影响 testcase 汇编，要用 GCC/Clang 验证。

## 要做的

1. **逐个分类**：把 `float` 的 33 个提交和 `memory` 的独有提交逐个归类，列成表：提交号、标题、类别（语义修复／符号执行改写／测试或工具／已在主线），附理由。
   - 判定为语义修复的，要写明依据：RISC-V 规范条款，或香山源码文件和行号（香山源码在 `difftest-xiangshan/xiangshan/`），并说明主线当前代码哪里不对。
   - 主线已有等价实现的，标为“已在主线”，例如上游 `5f5f02d3` 修过 `fcvt.s.bf16` 的 NaN-boxing。
2. **只移植语义修复**：
   - 在 sail-riscv 工作树里按功能分组，一个修复一个提交，说明写 `fix(范围): 中文描述`；
   - 优先 cherry-pick 后删掉其中的改写部分；冲突大的就按原意手写最小修改。
   - 每项配一个回归测试：Sail 单测，或 `test/first_party` 汇编测试，参照仓库现有写法。
3. **验证**：
   - Sail 严格类型检查通过；
   - Sail 单测通过；
   - 用修补后的 sail-riscv 和 isla 插件，按 `ir/provenance/rv64d.json` 并开 `--variable ISLA_RESERVATION=true` 重新生成 RV64D IR，生成方式参照 `output/frozen-v3-atomic-20261202/generation.json`；IR 放 `codex-out/ir/`，不覆盖 `output/frozen-v3-*`；
   - 用新 IR 和 isarch：
     - 取一条浮点写指令（如 `FADD.D`）、一条向量写指令（如 `VADD.VV`），用全符号 TOML 各跑 120 秒；全符号 TOML 以 `output/frozen-v3-atomic-20261202/rmvvtype-fullsym.toml` 为模板；
     - 确认后态中 `mstatus.FS`/`VS` 在写寄存器的路径上为 Dirty；
     - 再与旧 IR 对比，旧 IR 上应看不到置 Dirty。
   - 冻结 SD/LOAD 各跑 600 秒，用新 IR 和 frozen-v3 TOML，与旧 IR 同机对照，确认 SD/LOAD 不受影响。
4. **不合入、不改子模块指针、不改 `output/frozen-v3-*`。** 分支停在 `fix/float-semantics90-20261202`。
5. **报告**：写到 isla 工作树的 `codex-out/result-sail-float-fixes90.md`，中文，先写结论：补了哪些、没补哪些及原因。附分类全表。报告要方便用户 review，每项修复写清修改前后的行为差别，并给一个具体例子。
