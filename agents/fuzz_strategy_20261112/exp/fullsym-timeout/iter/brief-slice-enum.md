# 简报：让 pt_walk 的符号切片边界在延后模式下也能用结构化有限域枚举（消除首个未判定查询）

## 背景（已有证据，别重复调查）

- 诊断探针（`.worktree/isla-diag-20261122/artifacts/B-retry/`，Isla `fdaf5b6a`，long11 B-retry 同场景、LOAD、T32、600 秒）里，被拒根区域的 `first_unknown` 汇总见 `raw.log` 最后一条 `region_first_unknown_summary`：`pt_walk` 根 pc167／220／236（合计 22 个根，根墙钟合计约 4,850 秒，占被拒根墙钟的大头）的首个未判定查询全部是 **`model_or_general`，位置 `sys/vmem.sail:88:14–69`**。冻结模型（Sail-RISC-V `2edce019`，`git -C sail-riscv show 2edce019:model/sys/vmem.sail`）第 88 行正是：
  `let vpn_i = vpn[(level + 1) * vpn_i_size - 1 .. level * vpn_i_size];`
  `translateAddrWithPBMT` 根的首个未判定在 `vmem.sail:402`（`svAddr = bits_of(vAddr)[sv_width - 1 .. 0]`）和 `:416`（`svAddr[sv_width - 1 .. pagesize_bits]`）；`checked_mem_read` 根在 file 14 line 90（先确认是哪个文件，见 `rv64d.ir` 最后一行 `files` 表，编号从 0 起）。它们共同点：**切片上下界是符号表达式**（`level`、`sv_width`、`pagesize_bits` 随分页模式变化，前态全符号）。
- 延后模式下强制查询（模型或一般查询）不调用 Z3，直接返回 Unknown（`isla-lib/src/smt.rs:3630`、`:3766`、`:3458`），整个区域被拒（`SpeculativeRejectReason::SolverUnknown`）后回退重来，造成大量回滚。
- 符号切片边界的值枚举在 `isla-lib/src/executor/symbolic_length.rs` 的符号值枚举函数里（约 640–750 行）：先问 `solver.finite_domain(sym)`，得到 `FiniteDomain::Known(values)`／`Bounded(values)` 时**纯结构化**产生候选（不调用 Z3、也不要模型）；只有拿不到有限域时才走第 725 行起的 `check_candidate_sat` 和 `Model::new`——延后模式下这就返回 Unknown。

## 目标

找出为什么上述 `level`／`sv_width`／`pagesize_bits` 相关的边界值（或 `level + 1`、`(level+1)*9-1`、`level*9` 这类派生值）拿不到 `FiniteDomain::Known/Bounded`，并扩展结构化有限域推导，使这些边界不再走模型查询。预期效果：同样的 10 分钟探针里，`pt_walk` 根的 `first_unknown` 不再出现在 `vmem.sail:88`，被拒的 solver_unknown 根数量显著下降（基线：`root_outcomes` solver_unknown=65、all_outcomes solver_unknown=311，见 `B-retry/summary.json`）。

## 技术路径

1. 读 `Solver::finite_domain`（在 `isla-lib/src/smt.rs` 附近，grep `fn finite_domain` 与 `FiniteDomain`，及 `smt/dedup.rs` 相关）弄清它支持哪些表达式形态（常量、ite 叶、已知变量、算术？）。用最小用例复现：构造一个符号 `level`（取值来自对符号 `sv_width` 的 `ite`），算 `(level + 1) * 9 - 1`，看 `finite_domain` 返回什么。
2. 找出缺口并扩展：对 `bvadd/bvsub/bvmul`（含乘以常数）、`zero_extend/extract`、`ite`、符号变量自身已知有限域（如分页模式 satp.MODE 的有限取值，若前态约束或 `sys_*` 取值能给出）等形态，做**精确**的有限域推导：只有当结果集合确实覆盖所有可能值时才返回 `Known`（过近似必须返回 `Bounded` 并带原有上界语义，不得假装精确）；不确定就返回 None，保持原行为。
3. 不要改变延后模式的 Unknown 语义，也不要引入限制或 workaround（团队原则：不限制探索，改进 path merge 能力）。不新增 env 变量或 CLI 开关；复用既有 `finite_domain_enabled()` 开关。
4. 若发现 `level` 的有限域本来就能推出但被某处（如区域内回滚后失去、或 `Bounded` 与 `OperandBounds` 的组合）丢弃，修的是丢弃处。

## 测试（TDD，先写）

在 `isla-lib/src/executor/tests/` 或现有的有限域测试文件（先 grep `FiniteDomain` 的测试）新增：
- `ite(sv_width==32, 1, ite(..., 2, 3))`、`level+1`、`(level+1)*9-1`、`level*9` 的有限域为精确集合；
- 含一个不可推导的任意符号变量时返回 None／不过度精确；
- 延后模式下对 `vpn[(level+1)*9-1 .. level*9]` 形态的符号切片，枚举走结构化路径、不触发 `note_deferred_mandatory_query`（可参照 `merge_diagnostics_tests.rs` 里新增的 `first_unknown` 测试构造延后区域）。
`cargo fmt`；只跑相关测试（`cargo test -p isla-lib finite_domain`、`merge_diagnostics`），不要跑全量。

## 工作区与探针

- 工作树：`.worktree/isla-slice-enum-20261122`（分支 `perf/symbolic-slice-enum-20261122`，起点含诊断提交 `fdaf5b6a`）。只在这里改；git 写操作（add/commit/merge）由 Claude 做。
- 实现并通过测试后 `cargo build --release`（参考 `.worktree/isla-long11-20261121/artifacts/build-command.txt`），然后跑与基线完全相同的 10 分钟探针。**探针做法（已验证可用，不要自搭符号链接）**：把 `.worktree/isla-diag-20261122/artifacts/` 下的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md` 复制到 `.worktree/isla-slice-enum-20261122/artifacts/`，`rv64d.ir` 用指向 long11 `rv64d.ir` 的符号链接，`isla-version.txt` 写当前 `git rev-parse HEAD`，再写 `task-diag.json`（参照 `.worktree/isla-diag-20261122/artifacts/task-diag.json`，路径改成新工作树）和 `batch-diag.json`（节点固定 `"nodes": ["public-Super-Server"]`，timeout 780s，id 用新的唯一 id）；用 `python3 scheduler/scripts/append_queue.py --batch <batch-diag.json>` 提交（此入口只写队列），然后在本回合内轮询 `scheduler/runtime/daemon/run/results.jsonl` 里是否出现该 id，每次间隔约 5 分钟（`sleep` 超过一分钟的命令用后台方式，不得留下脱离会话的进程），最长等 40 分钟。
- 跑完后从 `artifacts/B-retry/summary.json` 与 `raw.log` 统计：`root_outcomes`／`all_outcomes` 的 solver_unknown 数、`region_first_unknown_summary` 里 `vmem.sail:88`／`:402`／`:416` 是否还在、normal 终态数、被拒根墙钟。与基线对比写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-slice-enum.md`（中文，先结论后例子；基线数字见上，别重算哈希）。

## 硬性规则

中文；输出放数据盘；不删除任何文件；不要过度测试；单步 30 分钟无进展就停下并写明卡点；若发现原假设不成立（例如 `level` 本就有有限域、Unknown 另有来源），如实写明并停止，不要硬改。

## 汇报格式

先给结论（改了哪些文件、测试结果、探针前后 solver_unknown 与首个未判定位置对比），再给证据与例子。
