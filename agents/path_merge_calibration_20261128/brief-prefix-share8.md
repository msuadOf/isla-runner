# 简报：后续段译址增长的两项修复——义务前缀共享未化简合取、进度诊断按事件计数（sol high，2026-11-29）

## 背景

[translate-growth7 分账](result-translate-growth7.md)（isarch `734a5699`，冻结 SD，本机 `-T 32`）：译址墙钟共享首段／`n=2` 第二段／`n=4` 第二段为 44.75／121.07／175.20 秒。三窗做的事一样（5 层页表、5 笔 PTE、6 次 PMP、Z3 check 都为 0），原生化简次数只增 2–7%，**平均单次用时增到 2.45／4.07 倍**。前五名增量：

1. `pmaCheck@9`（`sys/mem.sail:86`，取 `Some(region).attributes` 时登记出口义务）：+12.52／+37.68 秒；原生化简 600／2,690／4,742 次，均值 2.26／5.12／8.18 ms。
2. `pmpCheck@119`（`foreach` 回边）：+12.47／+26.24 秒，详细进度诊断扫描事务定义和断言。
3. `pt_walk@411`、`pt_walk@294`、`neq_int@1`（`pte_has_reserved_encoding`）：表达式遍历与前缀化简增长。

## 目标与技术路径（两项都做，分开提交）

1. **义务前缀共享未化简的合取**（主修）：在 `isla-lib/src/smt/deferred_assertions.rs` 的 `preceding_prefix` 与 `define_deferred_const` 给历史前缀 `PrefixStep` 保留原始绑定：每步把上一锚点与本条既有断言接成合取，实时绑定用未化简的布尔 DAG，避免 `ConstBinding::ast` 在后继读取时对越来越大的前缀逐步做原生化简。继续发布原始 `DefineConst`，保留每项义务的事件边界、互斥片过滤、活动臂守卫、出口标记和保存点恢复；`check_deferred_assertions_from` 继续用原反例和依赖锥重放；远端义务导入继续重映射 `prefix`、`bad`。公式与检查顺序不变，只改合取／化简时机。
2. **进度诊断按事件维护计数**：`executor/stats/region_progress.rs:step` 在同一 PMP 回边反复调用 `region_definition_footprint`，遍历当前事务全部定义和断言并数节点。改为在追加、守卫包装、截断、回滚、压缩与导入时增量维护每个事件的计数，快照直接读计数。统计只读事务，不参与判死、准入、合并或断言发布。不要靠降低快照频率代替增量计数。

## 步骤

1. 工作树 `.worktree/isla-prefix-share8-20261129`、分支 `perf/prefix-share8-20261129`，基于 isarch 最新（`734a5699` 或之后）。复用 translate-growth7 的探针与冻结输入（见其报告的证据链接）。
2. **先红后绿**：
   - 第 1 项：Rust 单测构造多段前缀义务，断言后继读取不再对前缀逐步原生化简（计数），出口重放的反例与修前一致；认证、回滚、远端导入不变。
   - 第 2 项：Rust 单测：事件追加／截断／回滚后计数与全量遍历结果一致（可在测试里调用全量遍历做对照）。
3. **复验**（本机 `-T 32`）：冻结 SD 程序限时 600 秒起步、必要时 1200 秒，记录共享首段与后续段译址墙钟、`pmaCheck@9`／`pmpCheck@119` 站点墙钟、原生化简次数与单次代价；门槛后续段 ≤ 首段 × 1.5。冻结 LOAD 600／630 秒同样记录。数据够判断即取消。
4. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型。防御性编程，不做 fallback。
- 判据不看成功根、路径、终态、叶数量本身，看墙钟、单次代价、完成性。
- 并行任务：`seg-width7`（改 `region_merge/loop_control.rs`、`primop/sym_bits.rs`、`primop.rs`）、`result-branch6`（改区域外分支判定／witness，可能在 `executor.rs`）、`clause-screen2`（scheduler 批量）。本任务尽量不碰这些位置，必须改时报告写明；提交前 rebase 到最新 isarch。短测用本机，注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-prefix-share8.md`，中文：先结论（两项各省多少、后续段译址比值），再写实现（文件:行号）、测试、提交号。
