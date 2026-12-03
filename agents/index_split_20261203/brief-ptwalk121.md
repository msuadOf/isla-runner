# 递归函数首次入口按有限取值拆片（pt_walk 式）ptwalk121（astra high，2026-12-04）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-ptwalk121-20261204`，分支 `perf/ptwalk121-20261204`，基于 isarch `394bbf5d`。

计划（必读）：`/data2/baiyifan/workplace/isla-runner/agents/index_split_20261203/plan.md`（方向 2 与场景 S3）。摸底报告（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-index-survey111-20261203/codex-out/result-index-survey111.md` 第 2 节。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志放工作树内，不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。`codex-out/` 不进提交。共享 scheduler daemon home `scheduler/runtime/shared-20261203`，条目 id 前缀 `pw121-`，提交前 `validate`，每作业 32 GiB，探针 `-T 32`，节点优先 4090，不指定 preston；调度器停摆超过 15 分钟就停下汇报。中文。**总时长上限 6 小时**。

## 问题

`sail-riscv/model/sys/vmem.sail`：
- 约 294 行 `let initial_level = if 'v == 32 then 1 else (if 'v == 39 then 2 else …)`，随后 `pt_walk(sv_width, vpn, …, base_ppn, initial_level, …)`。冻结配置只允许 Bare／Sv39／Sv48，所以到这里 `sv_width` 与 `initial_level` 都是带守卫的二选一（探针看到 `(ite vN (_ bv2 64) (_ bv3 64))`）。
- `pt_walk` 在约 126–128 行以 `level - 1` 递归；约 88、140、157 行用 `level`、`sv_width` 算 VPN／PPN 切片端点，于是端点全是符号值，后续页表读、PMP 检查、超页对齐都在符号切片上做。
- 这一处覆盖全部 13 项 600 秒仍到限的标量／压缩访存（C_FLD、C_FLDSP、C_FSD、C_FSDSP、C_LD、C_LDSP、C_LH、C_LHU、C_SD、C_SDSP、LOAD_FP、STORE_FP、LOADRES）。
- 现有递归控制（`isla-lib/src/executor/region_merge/loop_control.rs` 及 `isla-lib/src/ir/regions/loop_control*.rs`）只处理**直接自调用**的递减参数；首次**外部**调用传入的参数不走这条规则。已有的“按具体起点拆片”（`228a74b2`，`register_index.rs`）只认寄存器组选槽。

## 目标

通用机制（不写 `pt_walk`、`sv_width` 等模型名，Isla 必须对 Sail 模型通用）：在调用一个函数时，如果某个实参
- 在被调函数里作为递归的递减参数，或作为切片／下标／移位量的来源（可复用 `register_index.rs` 的 `Flow`／`index_inputs` 一类摘要，扩展到切片端点和普通数组下标），且
- 在调用点是**有限个具体值的带守卫选择**（如 `ite` 链，或有限域前缀索引能枚举出的小域；域大小上限按现有拆片机制的口径，不新增探索限制），

就在调用前按每个具体值拆片执行（与现有按入口取值拆片同一套 fork／join 设施），调用返回后照常汇合。拆片后被调函数里的递归层数、切片端点都是具体的。

先在报告里写一页设计（摘要怎么算、触发条件、与现有直接自调用规则怎么统一、汇合点在哪），然后直接实现，不必等确认。

## 测试（先写红测）

1. 计划里的 S3 场景 `test/path-merge/scenarios/loops/recursive-level-first-entry.sail` 与 `.shape.kdl`：Sail 草图与期望值见计划；`mode merged` 下 `out_value` 写死 `ite-depth`（期望 1，实测确认结构是“按初始层数分两片、出口一层合并”后写死）。期望写确切值（根 `AGENTS.md`“回归测试期望一律写死”）。
2. Rust 定向测试：符号二选一实参进入递归函数，拆片后每片切片端点具体；实参是三选一时同样成立；实参不是有限具体值时行为与现状一致；被调函数不用该参数做递减或下标时不拆。
3. 全库测试、path-merge 全矩阵 0 FAIL、`cargo fmt --all --check`。

## 对照

基线 `394bbf5d` 对候选，同机同时启动，`-T 32`：
- 先 120 秒短探针看 LOAD、C_LH：首次进入 `pt_walk` 是否拆成具体层数、VPN 切片端点是否具体（沿用摸底的 `--probe` 做法）。
- 再 600 秒跑上面 13 项：完成数、剩余路径、墙钟、CPU、RSS。
- 冻结 SD、LOAD 600 秒：不得有一致的超过 1.5 倍的变慢或 RSS 增长；冻结 LOAD 的路径集合与基线语义等价（沿用既有冻结语义对照）。

## 停止条件与报告

- 单步 30 分钟没有进展就停下汇报。
- 提交格式 `perf(executor): 中文描述`、`test(path-merge): …`。不合并到 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告 `codex-out/result-ptwalk121.md`：先结论（13 项完成数变化、关键数字），再设计与细节。
