# 简报：把两次 DAG 审计用过的工具整理成固定的调试工具（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-dag-tools-20261202`，分支 `feat/dag-tools-20261202`，基于 isarch `1fcdba53`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。其中包括 32 GiB 内存上限、`/var/tmp/codex-scratch` 构建目录。

## 背景

用户要求，把审计 DAG 时用到的工具（形状判断、结果是否等价、是否符合预期）整理成固定的调试工具，方便以后的模型直接复用，加快检验速度。

两次审计各自写了一套工具，都只读，不要改动原目录：

1. **Opus 审计**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-dag-audit-opus-20261202/`
   - **Rust（未提交改动）**：
     - `src/isarch/exec.rs` 中的 `audit_dump()`：配合 `--path-cache-read … --path-cache-encoding bin --path-cache-export-dag` 使用，跳过 Z3 重放，直接写出 `dag-0.json`、`trace-0.smt2`、`events-0.tsv`、`segments-0.json`。每份约 2 分钟、约 8 GiB；原有读回路径要先在 Z3 里重放，50 分钟以上都没跑完。
     - `isla-lib/src/executor/sample_dag.rs` 中的 `export_dag_events`。
     - `isla-lib/src/smt.rs` 中的 `Trace::audit_segment_lengths`。
   - **Python**（在 `audit-out/` 下）：
     - `dag/shape.py`：形状摘要与两版对照；
     - `cover/classify.py`、`taint.py`、`mkq2.py`、`perassert.py`：覆盖查询；
     - `ref/gen.py`、`configs.py`、`run_ref.sh`、`select.py`：关闭 path merge 的参照运行与分层选样；
     - `check/evaldag.py`：在导出的 SMT 上做具体求值和等价比较，不经过 Isla 和 Z3。
   - 报告：`audit-out/result-dag-audit-opus.md`，其中“工具”一节有说明。
2. **Astra 审计**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-dag-audit-20261201/codex-out/`
   - `audit-tool/`：Rust 小工具，用 isla-lib 类型反序列化 `paths.bin`、`segments.bin`，并调用 `PathValidator::validate_read`；
   - `equiv.py`：两版语义对照，按声明顺序对齐自由变量，展开 SSA 后归一化比较；
   - `coverage.py`、`dag_eval.py`、`judge.py`、`native_leaves.py`：被局部判死的叶子用原生 Z3 复核；
   - `cases.py`、`tables66.py` 等，以及报告 `result-dag-audit66.md`。

## 要做的

1. **对比两套工具**，先在报告里写清以下几点：
   - 各自用什么看的、用什么方式看的；
   - 怎么把 DAG 转成 JSON 或 SMT-LIB2；
   - 参照结果的来源是否独立于 DAG；
   - 哪套更快、更可靠。

   每项功能只保留一个实现，优先选更快、更通用的。
2. **Rust 部分**：把 DAG 快速导出（跳过 Z3 重放）做成 isarch 的正式功能，作为 `--path-cache-export-dag` 的实现，或者加一个子命令。
   - 复用已有的缓存读取和 `PathValidator`；
   - 导出格式要稳定：DAG 结构 JSON、SMT-LIB2（含枚举的 `declare-datatypes`）、事件表、段信息；
   - 写 golden 单测：用一份小的 DAG 缓存，期望输出固定、写全（按"序列化验证用 golden 单测"的约定）；
   - 不加开关，不加环境变量。
3. **Python 部分**：放进根仓库的 `tools/dag-audit/`，写一份 `README.md` 说明用法。至少提供以下能力：
   - 形状摘要和两版对照；
   - 两版语义等价比较；
   - 在导出的 SMT 上做具体前态求值，与参照比较；
   - 覆盖性查询生成（整体式和逐条蕴含式）；
   - 被局部判死叶子的原生 Z3 复核；
   - 关闭 path merge 的参照运行与分层选样。

   去掉两份审计中写死的路径和一次性逻辑，输入统一从命令行参数传。这一部分在根仓库，不在 isla 工作树里：先在 isla 工作树的 `codex-out/dag-audit/` 下写好，由 Claude 移入根仓库的 `tools/dag-audit/`。
4. **验收**：
   - 用新工具在 `output/sdload-2h65-20261202/`（`e91f33ee` 正式验收产出）的 SD、LOAD DAG 上完整跑一遍：快速导出 → 形状摘要 → 抽样 30 个前态求值并与参照比较 → 与 `output/seg-growth54-20261201/formal` 做等价对照；
   - 记录每一步的耗时；
   - 结果应与两次审计一致：形状正确；唯一缺口是 S/U 态下 satp 保留模式被过滤。
5. **提交**：Rust 部分一个提交，说明写 `feat(isarch): 中文描述`。报告写到 `codex-out/result-dag-tools78.md`。
