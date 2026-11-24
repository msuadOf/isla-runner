# 简报：必死错误叶与 `ArmErrorReplay` 重放放大（Carbon 点子 5）

## 依据（先核实，再做）
[agy/carbon-ideas-2.md](../agy/carbon-ideas-2.md) Insight 5 与「点子 5」：
- `isla-lib/src/smt/arm_error_replay.rs:19-24` 创建 `verifier` 时没有设 `replaying_arm_entry = true`，重放逐叶调 `Z3_simplify`（Carbon 说每叶 check 仅 0.2 ms 却花 40 ms 重放）；`executor/region_merge/parallel_errors.rs:29-63` 每个线程新建 Context、重译 23 万步前缀。需核实：对照 `smt.rs:3349–3353、3435–3438` 的注释与 `arm_error_replay.rs:74` 单测（单测 122 行用 `assert_eq!` 比较 `Z3_ast` 指针，改后需改为语义等价断言）。
- 64 项 PMP 初态约束 `not (= ((_ extract 4 3) pmpcfg_n[i].bits) #b10)`（`scenario-B-retry.toml:146–210`）没有被有限域索引识别，每次 `pmpCheck` 的 `NA4` 分支都产生错误叶（每轮 320–448 个，8 轮 3,584 个），`arm_error_snapshot` 占内存最高约 19.76 GiB；另有 `vmem_pte.sail:143` 的 `pte_W ==> pte_R` 叶，提交期单叶 7.2–9.2 秒。
- 实测依据：`exp2-store-90s` 里 `SB` 的 `translateAddrWithPBMT@13` 提交期约 50 秒（占该根一半）；Sv39 探针提交期约 21 秒。

## 要做
1. 逐条核实上面三点（代码位置、数字能否复现；探针命令见 carbon-ideas-2.md 第 3 节，本机 `-T 64` 短测 60–120 秒即可）；与描述不符的，写明差异。
2. 实现（核实成立的才做）：
   a. `ArmErrorReplay` 补设 `replaying_arm_entry = true` 并避免重放期 `ConstBinding` 的 `Z3_simplify`；单测由指针相等改为语义等价；
   b. 在 `PrefixIndex` 登记初态断言时识别窄 `Extract` 的否定约束（`(not (= (extract hi lo sym) const))` 且宽度 ≤ 4），注册为有限域排除值，使 `NA4` 分支由 `finite_domain_bool` 当场判 Unsat 剪掉，不再产生错误叶快照；
   c. 入队前用活动守卫做轻量局部矛盾消解（`region_engine.rs:76–86` 在调昂贵的 `arm_error_snapshot` 前，检查失败条件是否已被外层守卫子句直接否定；只做结构上的小规模布尔传播，不增加 SMT 调用）。
3. 不加开关；不加探索限制；不改外部契约（缓存、迹、样本、错误行为）——若有改变，停下写报告；错误叶认证语义不得放宽（不能把真正可达的错误叶丢掉：要有红测，构造一个可达的 `pmpcfg` 值确认其错误叶仍在）。
4. TDD；验收（数量级目标）：Sv39 短探针与 LOAD／STORE 本机 `-T 64` 600／400 秒，对比根提交期耗时（目标降到 1/10）、错误叶数（`NA4` 叶目标降到 0）、`arm_error_snapshot` 内存峰值；isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6、路径合并夹具、区域臂组、MRET 冒烟、`cargo fmt`。1 倍级差异也如实记录。

## 规矩
工作树 `.worktree/isla-errleaf-pmp-20261125`（分支 `perf/errleaf-pmp-20261125`，基于 isarch `e900dacf`）。注意与另外两个任务（Path Merge 补完在 `executor/region_*`，入口查询改动在 `executor.rs`）交叉；你主要动 `smt/arm_error_replay.rs`、`smt/finite_domain/prefix_index.rs`、`executor/region_merge/parallel_errors.rs`、`region_engine.rs` 的错误叶入队处。中文；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。被内容过滤误报打断时原样续跑，用尽就新开会话。报告 `result-errleaf-pmp.md`（先结论后例子）。
