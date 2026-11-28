# S1 直接原语效应延后检查

## 结论

- 工作树基点为 `a2cecf68`。候选 `35d657f6` 将当前函数内的直接原语效应检查移到可达指令的 `preflight`，并在执行回调前拒绝不可回滚效应。入口负缓存继续保存结构与按配置检查的被调函数摘要。实际执行中的拒绝保留原函数、PC、原语名和逻辑臂，产生阶段记为 `arm_execution`。`71ffd582` 补全写前断言夹具的局部槽初始化。
- C15 的八个合并格从 XFAIL、两叶转为 PASS、一叶，四个 off 对照均为两叶。全矩阵 1,056 格，其余 1,048 格的状态与叶数一致。 [逐格比较](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/matrix-comparison.json)
- 新红测在同一个 `TaskState` 中按可达、不可达、可达、不可达顺序尝试同一分支。基点在不可达轮仍拒绝。候选在可达轮于指令 PC 6 拒绝，两次不可达轮各合并为一叶，负缓存为空。既有不可回滚回调、S2、写前断言的回滚与延后义务夹具均通过。配置原语 `Uninit` 的效应契约继续是 `WritesState`，实际可达时先拒绝推演，普通执行沿用原有新鲜值语义。 [红测](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/s1-red.log) · [库回归](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/isla-lib-final.log)

- STORE 1,800 秒同窗对照中，目标拒绝从 11 降至 0。成功根从 86 降至 32，发布叶从 12 降至 1。候选 SB 的目标根完成，SD、SW、SH 在限时前仍处于臂执行阶段。
- 两组共有 13 个发布叶，10 个导出了样本并接纳且一致。其余三条基线叶在首轮导出时到限，重试等待节点超过 30 分钟后按简报取消。候选唯一发布叶已验证。 [逐叶表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/leaf-validation.md)

## 回归

| 检查 | 结果 |
| --- | --- |
| `cargo fmt --check`、`git diff --check` | 通过 |
| `cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16` | 1,499 项单测、57 项集成及文档测试通过，0 失败，27 忽略，按命令过滤 3 项。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/isla-lib-final.log) |
| `cargo test -p isla -- --test-threads=8` | 372 项通过，0 失败。编码测试链接了简报指定的冻结 IR。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/isla.log) |
| `make -C isla test-path-merge` | 从工作树内的上层入口分别执行基点和候选，包含缺省、长跑、B64、B129。基点 1,016 PASS、24 XFAIL、12 TODO、4 FAIL。候选 1,024 PASS、16 XFAIL、12 TODO、4 FAIL。两个命令均因 H5 的既有长跑失败退出 2，B15、I8 和 D2 的原状态保留。 [基点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/baseline-matrix/results.json) · [候选](../../.worktree/isla-s1-effect-defer-20261128/artifacts/validation/candidate-matrix/results.json) |
| `make -o build-isarch solve-MRET -j 8 THREADS=8` | 退出 0，产出 2 条用例，错误和未完成路径均为 0。 [结果](../../.worktree/isla-s1-effect-defer-20261128/output/rv64_zMRET.json) |

构建产物、场景输出和调度产物都保存在 S1 工作树。构建使用本工作树 `target`，禁用增量编译，测试调试信息为级别 1。上层测试入口使用工作树内指向候选检出的 `isla` 目录链接。

## STORE 1,800 秒同窗对照

两个程序由同一 scheduler 预约派发到 `public-Super-Server`，启动记录相差 1.79 毫秒。调度记录确认退出 124，耗时 1,805.808 秒。两组各用 `-T 64` 和 1,800 秒程序、逐路径限时，调度外限 1,890 秒。使用同一份 `merge2h-store` 冻结 IR、TOML 和 Z3 `d6c9b4fbb`。两组均在程序限时到达后发布部分缓存且执行错误为零。 [A 命令](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/A/command.json) · [B 命令](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/command.json) · [哈希](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/provenance.sha256) · [调度退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/scheduler/results.jsonl)

| 指标 | A 基点 `a2cecf68` | B 候选 `35d657f6` |
| --- | ---: | ---: |
| `vmem_write_addr@135` 的 `static_reset` 事件 | 11 | 0 |
| 成功根 | 86 | 32 |
| 发布正常叶数 | 12 | 1 |
| 未完成路径 | 3 | 3 |
| 已记录的原生 Z3 检查次数 | 130 | 68 |
| 已记录的原生 Z3 检查累计秒 | 4,130.901 | 793.030 |
| 程序墙钟秒 | 1,805.000 | 1,805.318 |
| 用户态 CPU 秒 | 7,480.768 | 5,595.628 |
| 系统态 CPU 秒 | 56.330 | 53.648 |
| 峰值 RSS GiB | 8.814 | 9.448 |

成功根数来自 `merge_root_end.outcome=success`，未完成数来自缓存清单。Z3 检查汇总使用完成并写入探针的 `CheckSat`、`CheckSatAssuming`，两组探针均无截断标记。叶数按缓存实际发布计。A 的 SD、SW、SH、SB 各三叶，B 只有 SB 的一叶。 [结构化汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/summary-s1.json) · [A 缓存](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/A/cache/STORE/manifest.json) · [B 缓存](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/cache/STORE/manifest.json)

| 根位置 | A 的 `@135` 拒绝 | B 的到达与结果 |
| --- | ---: | --- |
| `vmem_write_addr@106` | 4 | 四个根进入执行，SB 在 24.41 秒提交，SD、SW、SH 在限时前一直处于执行阶段 |
| `vmem_write_addr@218` | 4 | 时间窗内无根开始记录 |
| `vmem_write_addr@291` | 3 | 时间窗内无根开始记录 |

A 的 11 次全部来自 `static_admission` 中的配置原语 `match_reservation`。B 对已到达的四个 `@106` 根消除了这类入口拒绝。后两处的到达量随执行前缀变化，零次仅表示本时间窗内的观测。 [A 原日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/A/raw.log) · [B 原日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log)

B 终场记录六次 `IncompatibleState` 局部循环折叠拒绝，明细显示 `vmem_write_addr@106` 的 `$27` 在一臂缺失、另一臂是带守卫的值，执行保留了独立片段。具体化重试从 `write_width` 12、`scalar` 3 次变为 18、6 次。三条未完成根在 `execute_start` 后仍反复出现 `pmpCheck@80` 的循环折叠进度，直到程序限时也没有记录 `execute_end`。因此本轮放宽准入后，主要剩余瓶颈发生在区域臂执行阶段。 [局部折叠明细](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L129774) · [逐根阶段与折叠进度](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/summary-s1.json)

A 最长已完成检查为 `sys/vmem_utils.sail:264` 的臂关闭或通用检查，395.78 秒。B 的分支可行性检查合计 763.67 秒，占已记录原生检查时间 96.30%。最长一次为 `sys/vmem_utils.sail:239` 的 210.03 秒，发生在一个目标根进入推演前。原生查询次数与累计时间降低的同时，候选发布叶数降低。 [A 最慢检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/A/raw.log#L95086) · [B 最慢检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L87568)

## 逐叶样本复核

对全部发布叶分别提取原缓存的叶条目和父段链，只重编号引用。复用 S2 的逐叶读回与复核脚本，选取首份完整样本。样本作业在 scheduler 的 128 核预约内用四个并行槽，每个槽 `-T 32`。首轮单叶导出限时 300 秒，复核限时 180 秒。同一份单叶缓存用同版二进制运行 `--check-samples`。scheduler 确认整批 950.50 秒退出，退出码 0。 [作业参数](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/samples-plan.json) · [调度结果](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/samples-scheduler/results.jsonl)

| 样本指标 | A 基点 | B 候选 |
| --- | ---: | ---: |
| 发布叶 | 12 | 1 |
| 完整样本 | 9 | 1 |
| `--check-samples` 接纳且一致 | 9 | 1 |
| 已复核样本不一致 | 0 | 0 |
| 无完整样本的叶 | 3 | 0 |

10 份样本的复核命令均退出 0，`accepted_paths=1`、`consistent_paths=1`、`inconsistent_paths=0`。两组源缓存来自限时停止，复核报告保留 `completed=false`。逐叶表记录返回、异常号、`mtval`、带守卫的 RAM 写、CLINT 后态和具体样本复核。 [S2 格式逐叶表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/leaf-validation.md) · [机器可读计数](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/leaf-validation.json)

A 的 L04 是 SD 的成功返回叶，L09 和 L12 分别是 SD 和 SW 的访存异常叶。三叶首轮读回均在约 310 秒后由包装器结束，退出码均为 137，样本为空。仅将这三叶提交 600 秒导出、240 秒复核的重试。请求等节点 1,841.8 秒仍处于排队状态，按简报的 30 分钟无进展停止条件取消。scheduler 确认返回 130、节点为空，重试进程未启动。 [重试参数](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/sample-retry/samples-plan.json) · [排队停止记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/sample-retry/queue-stop.json) · [调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/sample-retry/scheduler/results.jsonl)

## 遗留问题

- 目标静态误拒已消除，STORE 固定时间窗的发布叶降为 1。SD、SW、SH 的 `vmem_write_addr@106` 循环推进与局部折叠问题仍待定位。候选对 `@218`、`@291` 的实际到达与交付尚无同等覆盖数据。
- 基线 L04、L09、L12 缺少可复核的具体样本。后续可复用已生成的单叶重试清单。 [重试清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/sample-retry/batch.json)

## `$27` 修复

生产分支 `perf/s1-effect-defer-20261128` 在 `71ffd582` 之后增加单独提交 `438662e3`。被调函数的两条前沿都到达 `End` 时，退出状态只合并 `RETURN`，并从结果帧移除其余局部绑定。分组下界也只考虑此时可读取的返回槽。解释器随后从调用栈恢复调用者的变量。顶层完成帧的绑定另有收集器读取，保留其原有出口处理。 [状态比较](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L857) · [分组下界](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine/join_groups.rs#L271) · [函数返回](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor.rs#L3667)

新增红测先折叠两条具体索引均为 0 的退出前沿，再将缺槽结果与 `Guarded(0,1)` 折叠。修复前第二次留下两组，修复后只保留一组和原返回槽。位于仍将读取该索引的非 `End` PC 时，`Missing / Guarded` 仍返回 `IncompatibleState`。初次将清理扩到顶层时有 10 项库回归报告终态变量缺失，按收集器读取契约收窄后恢复。 [红测](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/end-red.log) · [测试源码](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/tests/region_join_plan_tests.rs#L493) · [收窄前回归](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/isla-lib.log)

| 验收 | 结果 |
| --- | --- |
| `cargo fmt --check` 和提交差异检查 | 通过 |
| S1 约定的 `isla-lib` 全库命令 | 1,501 项单测、57 项集成与文档测试通过。27 项忽略，`i128_to_i64` 过滤 3 项。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/isla-lib-final.log) |
| 无过滤 `isla-lib` 全量 | 1,503 项单测通过，1 项既有的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 失败，27 项忽略。 [无过滤日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/isla-lib-unfiltered.log) · [71ffd582 复现](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/base-i128.log) |
| `make -C isla test-path-merge` | B64、B129 的缺省和长跑共 1,056 格，与 S1 候选逐格一致。1,024 PASS、16 XFAIL、12 TODO、4 FAIL。命令因相同的四个 H5 长跑格达到 30 秒外限而退出 2。 [逐格对照](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/matrix-comparison.json) · [矩阵日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-next/matrix-final.log) |

固定 SD 根的两个 600 秒修复后窗口均清除了原 `$27` 局部折叠拒绝。关闭逐次 DAG 观察的轻量档第二次写值比修复前早 31.42 秒，仍在 CLINT 指令内达到根时限。 [化简诊断与固定根对照](result-s1-simplify.md)
