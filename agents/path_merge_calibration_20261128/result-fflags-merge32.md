# 可合并的符号位向量比较延后到区域认证

冻结 `F_MADD_TYPE_D` 的 `accrue_fflags` 比较站点原生查询由 **15 次降到 0 次**。两版都完成 20 次该区域汇合、24 条正常路径，探索耗时从 **54.78 秒降到 2.54 秒**。交付提交为 `94718ea0`，位于 `perf/fflags-merge32-20261130`，基于 isarch `918de317`。 [短测汇总][perf] · [基线日志][base] · [交付日志][candidate]

## 实现

- `isla-lib/src/ir/regions.rs:633` 复用控制流图，检查比较写入已声明的本地槽、全函数只有一个读者、结果沿直线到达直接以该槽为条件的 `Jump`。直线中间允许无副作用的局部声明，另有来边、额外读取或地址引用即排除。 [静态分析][ir]
- `isla-lib/src/executor/region_merge.rs:731` 复用区域候选、调用效应和现有策略，准入可延后认证的无环根区域。仅两个定宽符号位向量走这条路径。含具体操作数的比较以及有一臂直接写布尔常量后汇合的短路分支继续按原边界证明。首轮矩阵用 `C16` 和 `E6` 的逐站点日志定位到短路右项的查询时序变化，据此收紧准入，保留旧场景的查询判据。 [区域准入][admit] · [逐站点日志][counter]
- `isla-lib/src/primop.rs:1180` 共用位宽校验及比较表达式。`isla-lib/src/executor.rs:2813` 让合格的符号条件及其否定直接进入原区域事务，由既有出口认证续接。区域推演拒绝后先恢复逐臂可行性检查，再进入普通分支。条件事件、寄存器写入、回调和断言继续由原区域执行与守卫交付处理。 [比较原语][primop] · [分支执行][jump]

## 冻结指令短测

两版使用诊断同一冻结 RV64D IR、TOML、Z3 5.4.0.0 `d6c9b4fbb` 及 `-T 32`。程序限时 60 秒，外限 85 秒。4090 的 scheduler 节点被另一控制器占用，本轮采用本机 `public-Super-Server` 同配置对照。计时受共享机负载影响，原生查询累计为各线程之和。 [诊断复现与冻结输入][diag] · [节点预检][preflight] · [实际参数][argv]

| 指标 | `918de317` | `94718ea0` |
| --- | ---: | ---: |
| `fdext_regs.sail:523:6` 比较原语查询 | 15 次，392.03 线程秒 | 0 次 |
| 同一 `Jump` 入口逐臂原生查询 | 0 次 | 0 次 |
| `accrue_fflags` 成功汇合 | 20 次 | 20 次 |
| 该区域出口义务认证耗时合计 | 0.119 秒 | 0.211 秒 |
| 该区域出口可行性认证耗时合计 | 0.008 秒 | 0.013 秒 |
| 正常路径，执行错误路径 | 24，0 | 24，0 |
| 探索墙钟 | 54.78 秒 | 2.54 秒 |
| 程序墙钟，含初始化和缓存写出 | 60.94 秒 | 7.96 秒 |

两版路径缓存均为 `complete`，退出码均为 0。另用同一限时启用具体结果生成。两版均取得 24 个终态见证，终态求值累计 20.65／12.30 毫秒，新增原生查询均为 0。两版的完整样例生成均触发 85 秒外限，因此当前测量覆盖终态见证求值，完整导出耗时仍待验证。 [基线见证日志][sample-base] · [交付见证日志][sample-candidate]

## 回归

- 从上层运行 `make -C isla test-path-merge`，覆盖缺省和长跑配置以及 B64、B129。交付版 1332 格全部通过。原有 1320 格在状态、路径数和判据结果上逐格一致，1308 格正向和 24 格反向运行记录的原生查询计数均相同。 [矩阵][matrix] · [逐格比对][matrix-diff]
- 新场景 `comparison-guarded-merge.sail` 固定 `old != (old | flags)` 的四组输入及期望结果。关闭合并时按 `.off.shape` 产生 2 条路径，合并时只保留 1 条。基线的 8 个合并格各触发 2 次站点查询，交付版各为 0 次。 [场景][scene] · [Sail 红测][sail-red]
- Rust 单测在基线观察到 3 次原生查询，交付版只在区域出口认证查询 1 次。`cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` 主库 1588 通过、27 忽略、3 筛除，集成与文档测试通过。`cargo fmt --all --check` 和 `git diff --check` 通过，运行器单测 33 项通过。 [Rust 红测][rust-red] · [库测试][lib] · [运行器测试][runner]

[perf]: ../../output/fflags-merge32-20261130/perf-delivery.json
[base]: ../../output/fflags-merge32-20261130/final-baseline/observed.log
[candidate]: ../../output/fflags-merge32-20261130/probe-delivery/observed.log
[ir]: ../../.worktree/isla-fflags-merge32-20261130/isla-lib/src/ir/regions.rs#L633
[admit]: ../../.worktree/isla-fflags-merge32-20261130/isla-lib/src/executor/region_merge.rs#L731
[counter]: ../../output/fflags-merge32-20261130/counter-probe/
[primop]: ../../.worktree/isla-fflags-merge32-20261130/isla-lib/src/primop.rs#L1180
[jump]: ../../.worktree/isla-fflags-merge32-20261130/isla-lib/src/executor.rs#L2813
[diag]: result-fflags-diag27.md#复现
[preflight]: ../../output/fflags-merge32-20261130/scheduler-candidate/preflight.json
[argv]: ../../output/fflags-merge32-20261130/probe-delivery/argv.json
[sample-base]: ../../output/fflags-merge32-20261130/samples-baseline/observed.log
[sample-candidate]: ../../output/fflags-merge32-20261130/samples-delivery/observed.log
[matrix]: ../../output/fflags-merge32-20261130/matrix-delivery/scenarios.md
[matrix-diff]: ../../output/fflags-merge32-20261130/matrix-delivery-comparison.json
[scene]: ../../.worktree/isla-fflags-merge32-20261130/test/path-merge/scenarios/comparison-guarded-merge.sail
[sail-red]: ../../output/fflags-merge32-20261130/sail-red.log
[rust-red]: ../../output/fflags-merge32-20261130/red-rust-current.log
[lib]: ../../output/fflags-merge32-20261130/lib-delivery.log
[runner]: ../../output/fflags-merge32-20261130/runner-tests.log
