# 带守卫的具体递归层级保持合并

**候选把冻结 SD 首片的 PTE 读从历史基点的 10 笔恢复为 5 笔。同节点短档中，候选写侧 PMP 在 185.07 秒结束，旧快版为 78.99 秒，约 80 秒的目标未达。** SD 长档中，`n=1` 首段 203.87 秒抵达单片出口。`n=2` 已回边并用首段写后的 RAM 版本读取第二段的 5 笔 PTE，到限时第二段写侧 PMP 和整组 `@298` 汇合均未观测到，第二段比值待证。LOAD 首段用 210.81 秒抵达单片 `@277`。L14 保留拆片，12 格通过。

## 冻结 SD 短档

在 `public-4090server` 同时运行旧快版 `f5e11553` 与基于 `9287f43d` 的候选 `c3306a2b`。两版用 Rust 1.93.1、Z3 `d6c9b4fbb`、`-T 32`，执行冻结 SD `0x0020b023`。程序限时 300 秒，调度外限 330 秒。沿用历史探针及对应的适配脚本，复用冻结 TOML 和 RV64D IR。IR 来源记录为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。计时从各进程第一条探针起算，共享节点负载会影响单次计时。 [冻结场景](../../.worktree/isla-loop-split-20261128/artifacts/sd-120/scenario.toml) · [对照队列](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/queue-short.json)

| 版本 | 首段入口 `@72` | PTE 笔数 | 最后一笔 PTE → `pt_walk` 返回 | 写侧 PMP 起止／耗时 | 首段入口 → PMP 结束 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `f5e11553` | 8.26 秒 | 5 | 43.64 → 59.48 秒 | 69.19–78.99／9.80 秒 | 70.73 秒 |
| 候选 | 10.49 秒 | 5 | 59.60 → 165.76 秒 | 175.57–185.07／9.50 秒 | 174.58 秒 |

两版首片从入口到写侧 PMP 结束都没有实际 SMT check。候选首次进入 `pt_walk` 时层级仍是带守卫的 2／3／4，四次自调用保留由这些具体值推导的符号定义，期间没有 `pt_walk` 拆片。候选从最后一笔 PTE 到返回用了 106.16 秒，旧快版用了 15.84 秒，这一段占写侧 PMP 结束时间差的约 85%。写侧 PMP 本身分别用 9.50／9.80 秒。站点探针可以界定额外耗时所在的阶段，尚无法把它归到某项合并或求解器内部操作。 [旧版逐段](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-sd300-fast-summary.json) · [候选逐段](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-sd300-current-summary.json) · [候选执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-sd300-current-sites.jsonl)

两版均采到写侧 PMP 后主动取消。调度器记录退出 143、`execution_confirmed=true`，执行错误和 OOM 均为零。 [调度终态](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/short-termination.jsonl)

## SD 长档

同一候选、冻结 SD 输入、节点及 `-T 32`。程序限时 1200 秒，调度外限 1260 秒。调度器确认实跑 1202.75 秒，程序限时退出 124，错误和 OOM 均为零。写侧 PMP 沿用 `translateDataAddr@35 → phys_access_check → pmpCheck` 的入口到返回计时。 [队列](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/queue-sd.json) · [调度终态](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/sd-termination.jsonl)

| SD 分片与段 | 段入口 `@72` | PTE 笔数 | 写侧 PMP 起止／耗时 | 段入口 → PMP 结束 |
| --- | ---: | ---: | ---: | ---: |
| `n=1` 首段 | 10.40 秒 | 5 | 173.29–181.70／8.41 秒 | 171.30 秒 |
| `n=2` 首段 | 214.27 秒 | 5 | 494.43–505.00／10.57 秒 | 290.73 秒 |
| `n=2` 第二段 | 555.88 秒 | 5 | 到限时未开始 | 待证 |

`n=1` 在 213.49 秒实际写入，214.27 秒抵达单片 `@298`，入口到出口用时 203.87 秒。历史 `9287f43d` 同一段用时 365.03 秒。`n=2` 在 554.67 秒写入 RAM 版本 111251，回边 `@292 → @72` 在 555.88 秒跨过。第二段入口和首笔 PTE 同为 RAM 版本 111252，这是首段写成功后传出的版本。第二段最后一笔 PTE 在 833.83 秒，1139.02 秒仍在向上返回 `pt_walk@559`。三段均记录 0 次实际 SMT check，期间无 `pt_walk` 拆片。整组 `@298` 交付与第二段写侧 PMP 的比值待证。 [逐段与 RAM](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-sd1200-current-summary.json) · [执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-sd1200-current-sites.jsonl) · [历史基点](result-l14-query-regression.md#sd-长档与-load)

## LOAD

候选 `c3306a2b` 用相同 IR 和冻结 LOAD 场景执行 `0x0000b103`。节点和线程数与 SD 相同，程序限时 600 秒，调度外限 630 秒。SD 程序限时后调度器结束了原队列，LOAD 使用独立队列提交。 [冻结场景](../../.worktree/isla-loop-split-20261128/artifacts/pending-build/load/scenario-B-retry.toml) · [队列](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/queue-load.json)

首片 10.82 秒到 `@115`，完成 5 笔 PTE，段内实际 SMT check 为零。读侧 PMP 在 178.63–188.11 秒执行，用时 9.48 秒。221.62 秒抵达单片 `@277`，首段用时 210.81 秒，历史 `9287f43d` 为 363.02 秒。取到首段数据后取消，调度器确认实跑 256.64 秒、退出 143，错误和 OOM 均为零。整组 `@277` 待证。 [逐段与执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/rec-guarded-load600-current-summary.json) · [调度终态](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/load-termination.jsonl)

## 实现

延后区域中的直接自调用先检查已证明递减的控制形参。显式 `Val::Guarded` 逐臂检查，SMT 表示沿定义检查 ITE 的取值臂和算术操作数。其守卫可以取符号条件。判别只读当前表达式，不查询可满足性，也不借用位宽或路径断言认证候选。通过时保留合并，并在区域准入和分支可行性处继续延后查询。自由位向量仍交给原有有限候选和按位拆片入口。 [调用与查询](../../.worktree/isla-slice-cost-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L365) · [SMT 定义判别](../../.worktree/isla-slice-cost-20261129/isla-lib/src/smt/finite_domain/ground.rs#L495)

## 回归与交付

- 新增 Rust 表遍历场景。初始层级为 2、3、4，基点实际产生 10 笔读。候选在递归组织者和两种平铺配置下都只产生 5 笔读，按输入投影分别得到 3、4、5 个地址，顺序一致。基例处无实际分支查询。另核对 `Val::Guarded` 的全具体值及混有自由符号值的两种形态。 [测试](../../.worktree/isla-slice-cost-20261129/isla-lib/src/executor/tests/region_any_depth_tests.rs#L526) · [红测](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/red-final.log) · [绿测](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/lib-final.log)
- L14 的 B64、B129 缺省与长跑配置共 12 格通过。首次 `descend` 入参是自由的 2 位符号值。八个合并格的自调用入参均为具体两位值，四种输入的返回值、写地址和次序符合场景定义。 [矩阵](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/l14-matrix.json) · [递归实参](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/l14-recursive-args.json)
- 从隔离工作树的上层运行 `make -C isla test-path-merge`。首跑 29 格受 30 秒外限影响，其中 24 格来自 Sail 生成 IR 到限，4 格来自 property 进程到限，1 格因关闭合并的基线到限而无法比较。以原命令和限时复跑受影响的 5 个场景，60 格均通过。合用首跑和复跑结果，1,260 格的状态、错误和形状与 `9287f43d` 逐格一致，计 1,240 PASS、8 XFAIL、12 TODO。 [首跑](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/matrix.log) · [复跑](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/matrix-rerun.log) · [逐格对照](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/matrix-comparison.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过 1,545 项库单测、52 项集成测试和 3 项文档测试，27 项忽略、1 项跳过。`python3 -m unittest discover -s test/path-merge` 通过 22 项。`cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。 [Rust](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/lib-final.log) · [Python](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/guarded-keep/python.log)

Isla 私有分支 `perf/slice-cost-20261129` 提交 `c3306a2b 优化：合并推进带守卫具体值的递归调用`。冻结实测使用该生产代码的临时构建副本，探针仅在副本中使用。
