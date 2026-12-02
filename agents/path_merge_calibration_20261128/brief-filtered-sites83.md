# 简报：冻结 SD/LOAD 中被过滤的模型异常从哪来，补齐 TOML 约束（sol high，2026-12-02）

- **工作树**：自己在 isla 仓库新建 `git worktree add -b check/filtered-sites-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-filtered-sites-20261202 isarch`（isarch 当前为 `69d0691d`，已含 manifest 过滤臂记录）。只做调查和配置，不改 Rust 源码。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。构建目录用 `/var/tmp/codex-scratch/isla-filtered-sites-20261202/target`。

## 背景

`filter_model_exceptions` 会把 Sail 模型内部错误（`internal_error`）的分支丢掉。新基线 `output/sdload-2h81-20261202/` 的 SD 跑完后，日志记录 177 条过滤臂；当时的 manifest 还不记录这个数。

旧输入的 120 秒探针显示，位置分布在：

- `sys/vmem.sail:214`：satp 保留模式，新输入已用 satp 约束排除；
- `sys/vmem_pte.sail:151–153`：PTE 权限检查时特权级为 Machine 或 Virtual*。

我们的口径：

- **硬件可达**的前态落进 `internal_error`，属于模型缺口，要汇报，不能被静默过滤；
- **硬件不可达**的前态，说明 TOML 少了约束，应在 TOML 里排除，就像 satp 的约束那样。

目标是：冻结 SD/LOAD 跑完后 manifest 为 `complete`，过滤臂为 0；排除的每个前态都要有香山源码依据。

## 要做的

1. **拿到位置分布**：用本工作树 release 构建的 isarch，加上 `output/frozen-v3-atomic-20261202/` 的 IR、`sd.toml`、`load.toml`，交 scheduler 跑 SD、LOAD 各 600 秒，`-T 32`，读 manifest 和 summary 中的 `filtered-model-exception-sites`。
2. **逐个位置追查**：沿 Sail 源码倒推，弄清是哪些前态值走到了这个 `internal_error`，例如：
   - `cur_privilege` 的取值；
   - `mstatus.MPP` / `MPRV` 的组合，让有效特权级成为 Machine 却仍然做了地址翻译；
   - 保留编码。
3. **对照香山判断可达性**（香山源码在 `difftest-xiangshan/xiangshan/`，MinimalConfig）：
   - 例如 MPP 是否 WARL，写入保留值会怎样；
   - 有效特权为 M 时，是否根本不走翻译。

   每个结论都要给出香山源码的文件和行号。
4. **补约束**：
   - 对硬件不可达的前态，在 `sd.toml`、`load.toml` 的 `constraints.initial` 中加最小约束排除它们，写法参照已有的 satp 约束；
   - 新 TOML 放到工作树 `codex-out/frozen-v4/`；
   - 不改 Sail，不改 Rust；
   - 若发现硬件可达却落进 `internal_error` 的，不要约束掉，写进报告。
5. **复验**：用 `frozen-v4` 重跑 SD、LOAD 各 600 秒，确认过滤臂为 0，并且与 frozen-v3 同机同时对照耗时。
6. **报告**：写到 `codex-out/result-filtered-sites83.md`，中文，先写结论；内容为每个位置的成因、可达性依据、所加约束。
