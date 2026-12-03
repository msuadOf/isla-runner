# 被过滤的模型异常：遇到即杀路径，不记录、不认证 filter-kill116（sol high，2026-12-04）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-filter-kill116-20261204`，分支 `perf/filter-kill116-20261204`，基于 isarch `394bbf5d`。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志一律放工作树内，不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。`codex-out/` 不进提交。中文。

## 用户要求（2026-11-18 已说过，12-04 再次强调）

符号执行执行到抛出被过滤的模型异常（配置 `filter_model_exceptions`，如 `Error_internal_error`、`Error_reserved_behavior`）的那一刻，**这条路径直接杀掉**：不再执行、不记录、不统计、不做任何 Z3 判定，也不在区域出口补做“这条臂是否可达”的认证。被过滤的匹配失败（`filter_match_failures`）同样处理：直接杀，不记录。

理由：看到 `internal_error` 就知道这条路已经废了，后续的过滤、记账、认证都是浪费。被杀的路径不输出，所以对保留下来的路径、样本和守卫没有影响。

## 现状（要删的东西）

- `isla-lib/src/executor.rs` 约 3123–3138 行：写 `have_exception` 时调用 `model_exception::discard_throw`，返回 true 就 `Run::Dead`。**杀路径这一步已经是对的，保留**。
- `isla-lib/src/executor/model_exception.rs`：
  - `discard_throw`（约 84 行）在杀之前生成诊断 `merge_diagnostics::filtered_path`，区域内调用 `solver.record_filtered_model_exception`，区域外 `publish` 记统计。改成：匹配上被过滤构造子就直接返回 `Ok(true)`，什么都不记。签名里不再需要 `solver`。
  - `discard_match_failure`（约 111 行）记 `record_filtered_match_failure` 和诊断。改成直接返回 `Run::Dead`。
  - 删除 `FilteredModelException` 及 `publish`、`exception_site` 等只为记账存在的代码。`filtered_constructor`／`filtered_exception` 的匹配逻辑保留。
- `isla-lib/src/smt/deferred_assertions.rs`：删除 `record_filtered_model_exception`（约 467 行，含立即 `check_sat_for_arm`）、`certify_filtered_model_exceptions`（约 712 行）、`take_/import_filtered_model_exceptions`、`DeferredObligation::filtered` 字段及所有 `item.filtered` 分支、`filtered_model_exceptions` 存储。
- `isla-lib/src/executor/region_merge.rs` 约 1397、3554 行对 `certify_filtered_model_exceptions` 的调用，以及 `region_merge/delivery.rs`、`parallel_arms.rs`、`loop_control.rs`、`smt/transaction.rs`、`smt.rs` 里搬运／导入过滤记录的代码，全部删除。
- 统计：`executor/stats.rs` 的 `record_filtered_model_exception`、`record_filtered_match_failure` 及对应计数，`stats/merge_diagnostics.rs` 的 `filtered_path`。
- isarch：`src/isarch/solve_summary.rs`、`src/isarch/exec.rs`、`src/isarch/path_cache.rs` 里的 `filtered-model-exception-arms`／`-unproven-arms`／`-paths`／`-sites` 等字段。路径缓存 manifest schema 从 9 升到 10，**旧 schema 直接拒绝，不留兼容**（按“配置布局不兼容”的规矩）；README 相应段落（约 824 行 schema 说明）同步。

用 `rg -n "filtered_model_exception|filtered_match_failure|FilteredModelException|unproven" isla-lib/src src` 确认删干净（`unproven` 只删与过滤相关的）。

## 不许做

- 不改“杀”的判定条件（只对配置里列出的构造子，空列表行为不变）。
- 不给存活路径加“被杀臂守卫的否定”之类约束；不新增开关、环境变量、探索限制。
- 不改未被过滤的异常、真实架构异常的处理。

## 测试（先写红测）

1. 区域内：符号 `if` 一臂 `throw Error_internal_error`、另一臂正常返回，配置过滤。断言：区域成功，只剩正常臂；**整个执行期间与该异常相关的 Z3 查询为 0**（用 `test_query_count` 写死确切的查询次数，与“没有异常臂”的同构 IR 相同）；没有过滤记录产生。
2. 区域外同上。
3. 深层调用里 throw：throw 之后的指令一条都不执行（用副作用／事件写死确切计数）。
4. 匹配失败过滤：同样直接死亡、不记录。
5. 未被过滤的异常：行为与现状一致（写死原有结果）。
6. 旧 schema 9 的路径缓存被拒绝，报错信息写明需要重新生成。
7. 删除原有断言“过滤计数／未证数”的测试（如 `deferred_assertions/tests.rs` 约 97、132 行，`region_filtered_exception_tests.rs`，`path_cache.rs` 约 396–404 行），改为上面的确切断言。所有新断言写确切值，不写区间（见根 `AGENTS.md`“回归测试期望一律写死”）。

## 验收

- `cargo test -p isla-lib --release`、`cargo test --release` 全过；`cargo fmt --all --check`；`make -C <工作树> test-path-merge` 全矩阵 0 FAIL（本机跑）。
- 性能对照（共享 scheduler daemon home `scheduler/runtime/shared-20261203`，条目 id 前缀 `fk116-`，提交前 `validate`，32 GiB，`-T 32`，节点优先 4090，不指定 preston）：C_LH、C_LHU、LOADRES、LOAD_FP 与冻结 LOAD，基线 `394bbf5d` 对候选，600 秒同机。报告完成数、剩余路径、CPU、RSS，以及原来花在过滤异常认证上的线程秒（基线）是否归零。冻结 LOAD 的路径集合与基线等价（沿用既有冻结语义对照做法）。
- 调度器停摆超过 15 分钟就停下汇报。

## 停止条件与报告

- 总时长上限 4 小时；单步 30 分钟没有进展就停下汇报。
- 提交：`perf(executor): 被过滤的模型异常遇到即杀，删除记录与可达认证`、`test(executor): …`、`refactor(isarch): 删除过滤统计字段，路径缓存升到 schema 10`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告 `codex-out/result-filter-kill116.md`：先写结论（删了什么、600 秒对照数字），再写细节。
