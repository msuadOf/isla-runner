# 阶段 3 增量选择图与根出口约束切片

**功能验证和四场 4090 对照已完成。** 开启后，LOAD 600 秒完成的根从 33 增到 34，其中翻译长根从 2 增到 3。STORE 400 秒两组各完成 22 个根，四个翻译长根都在途。两种负载的原生分支检查次数都下降，累计耗时都增加。两项开关缺省关闭。 [逐场汇总][comparison] · [退出核对][exit-audit]

## 实现

- 当前臂内的选择图共享符号定义、输入候选与已完整遍历的组合结果。重复查询可以直接读取候选。自由布尔守卫已有当前臂事实时只建存活值臂，认证仍使用对应字面量。候选上界保留原有认证步骤。该版预剪枝覆盖已有事实的自由布尔守卫，派生比较及区间推断仍沿用既有求值。新增普通断言会使当前臂的组合缓存换代。 [选择图][dag] · [前缀索引][prefix]
- 普通断言和活动守卫持有各自的 AST 和改写缓存。守卫变化只更新对应作用域。附带条件的提交重译被改写的后缀，回滚按前缀版本与守卫身份恢复。Context 内的 AST 由持有方保活，远端帧只传递 Rust 表达式和符号。 [断言索引][prefix] · [改写缓存][rewrites] · [事务][transactions]
- 合并前收集已计算的修改槽位候选，经 `SymRemap` 重命名后用于 ITE 值臂。只有 ITE 选择器与到达守卫对应、查询时祖先条件仍成立，才使用臂内上界。复杂分组按原定义推导。远端 Context 通过事件重放建立前缀，重新按需构造本地选择图。 [到达与合并][join] · [远端帧重命名][frame]
- COI 沿已展开的定义和声明依赖扩展目标集合。独立分量已有可满足见证时可直接省略，否则另做可满足性检查。分支、根正常出口及只保存 DAG 的终态使用该入口。完整执行迹、义务认证与取模型操作仍使用原公式。当前切片覆盖布尔、位向量、枚举与可显式追踪的未解释声明，含未识别理论时走完整查询。 [切片与认证][coi]

配置位于 `[execution_limits.path_merge]`。两个开关为 `incremental_choice_dag` 和 `coi_query_slicing`，CLI 分别为 `--region-incremental-choice-dag=true` 和 `--region-coi-query-slicing=true`。

## 功能验证

受测 Isla 基线为 `isarch@d861e248f5ffd20179312319afe3b20efb02476d`，候选保存在独立工作树分支 `perf/stage3-choicedag-20261124`。使用 Rust 1.93.1、官方 Z3 5.4.0，Sail 夹具使用现有 Sail 0.20.1 插件。 [候选工作树][src] · [release 构建][build]

| 验收 | 结果 |
| --- | --- |
| TDD | 首次运行退出 101，缺少新开关和切片接口。新增四项定向测试通过。 |
| 选择图差分 | 守卫推入、提交、死臂和回滚后与原枚举一致。另一个用例验证到达候选重命名、组合缓存命中及父层回滚后的清理。 |
| COI 差分 | 128 组随机断言与完整 Z3 查询一致。覆盖不相交分量的矛盾、定义链依赖以及完整模型接口。 |
| Rust 库 | `isla` 301 项通过。`isla-lib` 1387 项通过、24 项既有忽略。已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 在首轮复现，最后一轮显式跳过该测试。 |
| 并行臂 | 两层和三层带一般断言的 P-G 夹具使用相同用例比较开关两组，强制导入后与串行逐项核对合并记录、事件和返回值。 [定向日志][parallel] |
| Sail I1–I5 | B64 off、recursive、flat 共 15 项通过。 |
| Sail I6 | 三种模式完成路径数为 2／1／1。递归和平铺各有 3 次实际切片，每次从 2 条断言中省略 1 条。 |
| Make 冒烟 | `make -o build-isarch solve-MRET THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s SOLVE_TOTAL=1` 产出两条用例。 |
| 格式 | `cargo fmt --all -- --check` 与 `git diff --check` 通过。 |

首轮整库还因新工作树缺少 `rv64d.ir` 发生七项读取失败，另有一项 CLI 测试把新字段误归到诊断表。给工作树链接冻结的 RV64D IR 并修正测试后，复验得到上表结果。 [红测][red] · [首轮整库][rust-first] · [最终整库][rust] · [Sail 逐项结果][sail] · [MRET 日志][mret]

## 4090 性能对照

两组使用同一 release 二进制和 RV64D IR。沿用 B-retry 场景、default tactic、逐路径 3600 秒与 bincode，IR 来源为 Sail-RISC-V `2edce019`、VLEN128／ELEN64，沿用来源记录 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。按仓库的探针线程口径使用 `-T 32`，scheduler 在 `public-4090server` 预约该机 48 核，每次只提交一项。STORE 采用 `--solver-on-unknown dead`，LOAD 采用 `panic`，同负载两侧参数仅有两个增量开关的布尔值不同。 [来源与基线](result-store-600-retest.md#运行与退出) · [实验计划][scheduler-plan]

共享 daemon 首次拒绝了带连字符的 command task clause，改用下划线后接收。该 daemon 随后退出，STORE 关闭组收到 125、未分配节点、无执行确认。采用独立 scheduler 批次继续，`--queue-depth 1` 逐项派发；同节点被占用时等待预约。四项的组序是 STORE 关、STORE 开、LOAD 关、LOAD 开。程序／外限分别为 400／430 和 600／630 秒。 [共享队列退出][shared-exit] · [独立批次][scheduler-run]

四场均在 `public-4090server` 按程序限时退出 124，无 OOM、panic 或栈溢出，调度器确认四项均已结束。原生检查按查询用途统计已返回调用的线程累计墙钟耗时，尚未返回的调用未计入。已完成根使用结束事件的 `elapsed_seconds`，在途根使用最后一次快照的已运行时间。逐场 CSV 列出每个根，包括短根。 [逐场汇总][comparison] · [退出核对][exit-audit]

### STORE 400 秒

| 开关 | 程序退出 | 完成根／在途根 | 翻译根完成／启动 | 原生分支检查 次／秒 | 合并拒绝 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 关 | 124 | 22／4 | 0／4 | 37／0.924 | 0 |
| 开 | 124 | 22／4 | 0／4 | 33／2.285 | 0 |

开启组做了 11 次实际分支切片，累计省略 917 条断言次。单次原生分支检查最长 0.276 → 1.795 秒。两组 CPU 时间为 1580.56 → 1582.34 秒，峰值 RSS 为 3.40 → 4.62 GiB。两个窗口均无已认证终态；四个翻译根都没有完成耗时可比。 [关闭组][store-off] · [开启组][store-on]

| task | 关闭组最后快照的根内秒数 | 开启组最后快照的根内秒数 |
| --- | ---: | ---: |
| 273 | 370.00 | 367.32 |
| 274 | 384.78 | 386.18 |
| 275 | 385.11 | 385.85 |
| 276 | 393.30 | 393.77 |

### LOAD 600 秒

| 开关 | 程序退出 | 完成根／在途根 | 翻译根完成／启动 | 原生分支检查 次／秒 | 合并拒绝 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 关 | 124 | 33／5 | 2／7 | 52／2.618 | 0 |
| 开 | 124 | 34／4 | 3／7 | 41／6.843 | 0 |

两组均完成的翻译根中，task 276 缩短 7.58 秒，task 279 缩短 44.22 秒。开启组还完成了 task 278。单次原生分支检查最长 0.263 → 1.943 秒，开启组实际完成 23 次分支切片，累计省略 1621 条断言次。两组 CPU 时间为 4151.73 → 4157.97 秒，峰值 RSS 为 8.26 → 8.19 GiB。两组到限时均未有 `vmem_read_addr` 根启动，也无已认证终态。 [关闭组][load-off] · [开启组][load-on]

| task | 关（根内秒数） | 开（根内秒数） |
| --- | ---: | ---: |
| 274 | 558.46 在途 | 568.99 在途 |
| 275 | 579.77 在途 | 581.74 在途 |
| 276 | 558.36 完成 | 550.79 完成 |
| 277 | 562.07 在途 | 562.28 在途 |
| 278 | 579.00 在途 | 573.50 完成 |
| 279 | 581.61 完成 | 537.39 完成 |
| 280 | 565.95 在途 | 557.31 在途 |

## 实测判断

四个窗口共记录 34 次实际切片，都发生在普通分支检查。根出口切片由 Sail I6 单独证实。STORE 到限仍在翻译，LOAD 只完成部分翻译根，两个窗口都未覆盖历史上根外原生查询最重的阶段。两种负载各只有一次配对，现有数据支持开关对照和逐根观察，整体性能收益尚未证实。候选留在独立工作树供复核。 [Sail 证据][sail] · [四场原始结果][scheduler-results]

[src]: ../../../../../.worktree/isla-stage3-20261124/
[dag]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs
[prefix]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs
[transactions]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/smt/transaction.rs
[rewrites]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/smt/finite_domain/rewrites.rs
[join]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/executor/region_engine.rs
[frame]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/executor/frame.rs
[coi]: ../../../../../.worktree/isla-stage3-20261124/isla-lib/src/smt/coi.rs
[build]: ../../../../../.worktree/isla-stage3-20261124/artifacts/release-final.log
[red]: ../../../../../.worktree/isla-stage3-20261124/artifacts/tdd-red.log
[rust-first]: ../../../../../.worktree/isla-stage3-20261124/artifacts/rust-release.log
[rust]: ../../../../../.worktree/isla-stage3-20261124/artifacts/rust-release-final.log
[sail]: ../../../../../.worktree/isla-stage3-20261124/artifacts/sail-final/scenarios.md
[mret]: ../../../../../.worktree/isla-stage3-20261124/output/log/MRET.log
[scheduler-plan]: ../../../../../.worktree/isla-stage3-20261124/artifacts/plan.json
[parallel]: ../../../../../.worktree/isla-stage3-20261124/artifacts/region-arm-stage3.log
[shared-exit]: ../../../../../.worktree/isla-stage3-20261124/artifacts/shared-queue-exit.json
[scheduler-run]: ../../../../../.worktree/isla-stage3-20261124/artifacts/scheduler-run-4090/queue-status.json
[comparison]: ../../../../../.worktree/isla-stage3-20261124/artifacts/comparison.json
[store-off]: ../../../../../.worktree/isla-stage3-20261124/artifacts/store-400-off/roots.csv
[store-on]: ../../../../../.worktree/isla-stage3-20261124/artifacts/store-400-on/roots.csv

[load-off]: ../../../../../.worktree/isla-stage3-20261124/artifacts/load-600-off/roots.csv
[load-on]: ../../../../../.worktree/isla-stage3-20261124/artifacts/load-600-on/roots.csv
[exit-audit]: ../../../../../.worktree/isla-stage3-20261124/artifacts/exit-audit.json
[scheduler-results]: ../../../../../.worktree/isla-stage3-20261124/artifacts/scheduler-run-4090/results.jsonl
