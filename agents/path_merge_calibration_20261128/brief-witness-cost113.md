# 字段试值：降低猜错成本并扩展到更多量 witness-cost113（astra high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-witness-cost113-20261203`，分支 `perf/witness-cost113-20261203`，基于 isarch `2999b588`。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志一律放工作树内（`codex-out/`、`.tmp/`），不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。共享 scheduler daemon home `scheduler/runtime/shared-20261203`，条目 id 以 `wit113-` 开头，提交前用 `scheduler/native/commands.py` 的 `validate` 校验；每作业 32 GiB；探针 `-T 32`，节点优先 4090，不指定 preston。注意：`codex-out/` 已从 isarch 版本库移出并加入 `.gitignore`，**不要把 `codex-out/` 下的文件 git add 进提交**。

## 背景

上一轮 AMO（`7a02cf45`，报告 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-amo-queries106-20261203/codex-out/result-amo-queries106.md`）加了“重复字段整组取零”的见证：在 `isla-lib/src/smt/witness_shadow.rs` 的 `repeated_field_witness`（约 820–905 行）里，把 `finite_prefix.repeated_field_inputs()` 给出的同类字段全部代成 0，化简后让 Z3 解一个小得多的子问题，得到的模型再代回**完整前提**核验（`install_verified_query_model`，约 683 行），全部成立才回答 Sat；否则返回 None，调用方照常完整求解。调用点：`isla-lib/src/smt.rs` 约 4373 行（`EntryBranchFeasibility`／`PrefixGroupFeasibility` 分支查询）和约 4530 行（深度 0 的普通路径 check_sat）。另有 `small_premise_field_witness`（约 738 行）只拿和除数相关的小前提选除数值。AMO 第 222 行那类查询累计从 2,380 降到约 41 线程秒。

**正确性不变量（必须保持）：** 见证只能产生 Sat，不能产生 Unsat；Sat 必须由代回完整前提（含目标）核验成立的模型支撑；猜错一律返回 None 回到原完整求解。任何新改动都不得破坏这一点。

## 用户关心的问题

1. **猜错的成本。** 现在一次猜错最坏要花：整组取零子问题 4 秒 + 小前提除数 3 秒 + “前两个字段放开”的第二档 15 秒，约 22 秒，然后才开始完整求解。用户希望猜错时付出的代价尽量小。
2. **能不能扩展到更多量**，不只是“同类字段全取 0”和“除数”。

用户的原话要点：如果降成本只能做到改改函数、细枝末节，没有根本性的改进，那就不做，保持现状。**所以先量化，再决定做不做。**

## 要做的

### 1. 先量化（短探针起步）

用 AMO（`--clause` 按冻结配置，参考上一轮报告的命令）和 vmem-pmp108 名单里 2–3 个仍到限的标量访存（如 C_LH、C_LD、LOAD_FP；名单见 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-vmem-pmp108-20261203/codex-out/vmem108/grid-summary.json`），在 isarch `2999b588` 上跑带 `--probe` 的短探针（先 120 秒，看不到数据再放宽到 600 秒）。统计，按 Sail 位置 × 查询用途分组：

- 见证尝试次数、命中（Sat）次数、猜错次数；
- 猜错时三档（`repeated_field_zero_witness`、`divisor_witness_completion`、`repeated_field_witness`、`complete_path_field_witness`）各自耗时，以及猜错之后完整求解的结果（Sat／Unsat／Unknown）和耗时；
- 猜错总耗时占该指令总 CPU 的比例。

如果现有 `QueryScope` 统计不够，可以在探针模式下加计数（只在 `--probe` 下输出，不影响正常运行）。

**判断：** 如果猜错总耗时占比很小（例如 < 5% CPU），降成本这件事就不做，在报告里写清数字，直接进入第 3 步。

### 2. 降低猜错成本（量化显示值得时才做）

优先找能让猜错耗时降一个数量级的通用办法。候选方向（按你的数据选，不必全做）：

- **按站点自适应：** 同一 Sail 位置 × 用途连续猜错多次后，后续不再尝试或降档；命中后恢复。注意多线程下的共享状态与确定性。
- **猜错的子问题先判 Unsat 的便宜信号：** 例如代零后化简已经得到 false 时直接跳过（已有），扩展为用已有见证池模型（`shadow_witnesses`）先评估代零后的式子，评估为 false 的不再起 Z3。
- **时限按该站点历史完整求解耗时取比例**，而不是固定 4／3／15 秒。
- **用猜错子问题的 unsat core 决定下一档放开哪些字段**，替代固定的“放开前两个字段”。

每个改动先写红测，再实现。不得加开关（内部优化不加开关），不得加探索限制。

### 3. 扩展到更多量

在探针数据里找“完整求解慢、但存在简单可行解”的查询，看能否把同一思路推广。候选：

- 整组字段取**其他代表值**（例如配置里登记的合法复位值或已有见证池里同组字段出现过的值），而不只是 0；
- 除数之外的其他非线性运算的小前提选值（符号乘数、符号移位量等）；
- 字段组以外的其他重复结构（例如 `pmpaddr` 这类与 `pmpcfg` 同步出现的数组）。

**禁止硬编码 Sail 函数名、寄存器名或 PMP 等模型细节**；字段组的识别仍走 `finite_prefix` 这类通用机制（Isla 必须对 Sail 模型通用）。

### 4. 验收

- isla-lib 全库测试、`make -C <工作树> test-path-merge` 全矩阵 0 FAIL，`cargo fmt --all --check`。
- 正确性：新增或改动的见证路径，对 AMO 与 1 个标量访存的冻结语义对照（沿用上一轮 `divisor-validation.json` 的做法）结果一致。
- 性能：AMO 与选定标量访存，基线 `2999b588` 与候选 600 秒同机对照（同 `-T 32`）。按指令报告完成数、未完成路径数、CPU 秒、RSS 峰值，以及目标查询类的累计线程秒。

## 停止条件与报告

- 总时长上限 6 小时；单步 30 分钟没有进展就停下汇报；提交作业后在回合内等结果。
- 第 1 步结论如果是“不值得做”，第 2 步跳过；第 3 步也找不到数量级收益的候选，就只交量化报告，不提交代码。
- 按功能提交，提交说明格式 `perf(smt): 中文描述`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告写到 `codex-out/result-witness-cost113.md`：先写结论（猜错占比多少、做了什么、对照数字、扩展到了哪些量），再写细节和例子。
