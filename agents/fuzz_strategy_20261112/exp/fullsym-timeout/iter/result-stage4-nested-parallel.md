# 阶段 4 · 嵌套并行与根错误叶认证

**阶段 4 的夹具和回归通过，LOAD 性能验收未通过。** 本机 T64／600 秒内，关闭并行完成 44 个根，原版 P-G 和阶段 4 均完成 31 个。阶段 4 相比原版 P-G 少启动约 41% 的 B 臂，CPU 利用率从 18.28% 升至 20.94%，两者都未到达 `vmem_read_addr@149`。没有观察到净进度收益，按简报未升到 1800 秒，开关保留缺省关闭。 [LOAD 对照](#load-600-秒对照)

候选位于 Isla `perf/stage4-nested-parallel-20261124`，基于 `8523b83e`，包含栈修复和 `category()`。本轮改动保留在独立工作树，未提交。根仓 `STATUS.md` 未编辑。 [简报](brief-stage4-nested-parallel.md) · [工作树][worktree]

## 实现

- 两层和三层夹具在内臂写入一般 SMT 断言，随后登记延后义务。强制认领分别至少导入 2 次和 3 次。夹具逐项对比 DAG 记录、带守卫的事件和可达返回值，三层覆盖 8 组布尔输入。早期 P-G 的拒绝条件已由 `62f2e4ac` 移除。本轮用上述夹具验证当前入口重放及后缀导入，沿用事件原位、读取序号以及从外到内的祖先条件。 [定向测试][green] · [导入逻辑][arms]
- 并行准入按区域内的 IR 指令数与直接被调函数的长度估算，达到 `min_arm_instructions` 才预留线程和冻结入口。选择静态估算是为了在开销最大的重放之前决策，也让相同区域的准入与机器负载无关。小夹具下测得 0 次导入，96 条语句的大夹具测得 1 次。 [配置][config] · [准入][arms]
- 根错误叶达到 `min_error_leaves` 后，由根线程和可用工作线程并行认证连续区段。每段在各自的 Z3 Context 复用相邻失败点的 SMT 前缀。根线程按叶序应用认证结果、分配 DAG 分叉编号并输出查询日志。叶数不足、无空闲名额、非默认 tactic 或启用慢查询转储时使用原认证路径。72 叶夹具验证了 SAT／UNSAT、发布顺序、线程回收，以及注入的超时、取消和 panic。 [批量认证][cert] · [定向测试][green]
- 并行准入与前缀固化可以同时开启。A 在切点停止时取消未采用的 B，B 无法完整到达时回到本地按原规则处理切点。Sail I5 在 T4 强制准入时仍完成两条路径，并固化了一个子合并记录。相同设置下的 P-G 基线也完成两条路径，日志中有零次前缀固化。 [阶段 4 I5][i5-new] · [P-G I5][i5-old]

```toml
[execution_limits.path_merge]
arms_as_tasks = false

[execution_limits.path_merge.parallel]
min_arm_instructions = 32
min_error_leaves = 64
```

`min_arm_instructions = 0` 取消臂调度门槛。门槛只决定线程分配，区域可以继续在本地推演。 [配置说明][readme]

## 小夹具的调度门槛

T4、release，复用原版 P-G 的交替顺序计时。独立运行五轮，每轮每个夹具 9 对。两种夹具在 45 对里都没有导入，计时过程中逐项核对输出。用相同绝对中位数口径，增长分别为 0.87% 和 −3.03%，均在 5% 内。额外一次使用整库测试可执行文件的 9 对数据中，两层增长 16.27%，导入仍为零，说明共享主机的毫秒级单批测量会波动。 [原版对照][pg-historical] · [定向计时][bench] · [五轮原始记录][bench-repeat] · [额外采样][bench-suite]

| 夹具 | 关闭中位数 | 开启中位数 | 墙钟变化 | 配对比值中位数变化 | 开启后导入总数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 两层 | 5.956 ms | 6.008 ms | +0.87% | −0.34% | 0 |
| 三层 | 7.616 ms | 7.385 ms | −3.03% | −1.72% | 0 |

## LOAD 600 秒对照

本机为双路 AMD EPYC 7543，128 逻辑 CPU。三轮顺序运行，均为 T64、程序限时 600 秒、外限 660 秒。逐路径活跃限时沿用冻结 argv 的 3600 秒。关闭并行和原版 P-G 使用同一个 Isla `8523b83e` release 二进制，阶段 4 使用同一点加本工作树改动的 release 二进制。三轮使用同一份 `rv64d.ir` 和 `scenario-B-retry.toml`，复制配置后只显式设置 `arms_as_tasks`。IR 来自 Sail `446fb477`、Sail-RISC-V `2edce019`，VLEN128／ELEN64。 [冻结输入与实参][frozen] · [IR 来源](result-load-pfpg-600.md#运行与退出) · [采集器][runner]

按约一秒采样 `/proc`。一个线程的 CPU 时间较上一个样本增长就记为活跃，平均值按窗口加权。CPU 利用率为进程累计 CPU 秒除以测量墙钟与 64。根统计在第 600 秒记录的日志边界截取并按尝试编号去重。三轮的全机一分钟负载中位数依次为 78.6、89.0、114.5，共享负载使绝对耗时带有噪声。 [汇总程序][summarizer] · [基线][off] · [原版 P-G][old] · [阶段 4][new]

| 运行 | 活跃线程峰值／均值 | CPU 秒／T64 利用率 | 成功根／已启动根 | 翻译根 `translateAddrWithPBMT@13` 成功 | `vmem_read_addr@149` 成功／启动 | B 臂认领／导入／串行重跑 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 关闭并行 | 8／7.08 | 4066.21／10.58% | 44／47 | 7 | 2／2 | 0／0／0 |
| 原版 P-G | 34／19.17 | 7021.36／18.28% | 31／38 | 0 | 0／0 | 14478／13601／824 |
| 阶段 4 | 34／18.71 | 8041.40／20.94% | 31／38 | 0 | 0／0 | 8578／8430／97 |

| task | 关闭并行时的进度 | 原版 P-G 翻译根末次记录 | 阶段 4 翻译根末次记录 |
| ---: | --- | --- | --- |
| 274 | `translateAddrWithPBMT@13` 已完成，耗时 424.0 秒 | 入口，根已用 578.2 秒 | 入口，根已用 574.7 秒 |
| 275 | `translateDataAddr@6` 已完成 | `matching_pma_bits_range@22` 汇合，586.3 秒 | 入口，588.0 秒 |
| 276 | `vmem_read_addr@149` 已完成，根耗时 108.5 秒，约第 547 秒交付 | 入口，592.3 秒 | 入口，596.0 秒 |
| 277 | `translateDataAddr@6` 汇合在途 | `matching_pma_bits_range@22` 汇合，577.6 秒 | 入口，575.3 秒 |
| 278 | `translateDataAddr@6` 汇合在途 | 入口，586.0 秒 | 入口，586.9 秒 |
| 279 | `vmem_read_addr@149` 已完成，根耗时 113.0 秒，约第 548 秒交付 | 入口，592.3 秒 | 入口，596.0 秒 |
| 280 | `translateDataAddr@6` 已完成 | `matching_pma_bits_range@22` 汇合，577.4 秒 | 入口，577.1 秒 |

末次位置描述根线程的采样点。比如阶段 4 的 task 276 在根入口位置读到 0 步时，该根已有 1,236 次 B 臂启动，子臂执行没有计入这条根线程的步数。两组并行都在七个翻译根上耗尽窗口。阶段 4 在该窗口内有零次真实 LOAD 错误叶并行认证记录，这项机制的有效证据仍来自 72 叶夹具。 [P-G 原始日志][old-raw] · [阶段 4 原始日志][new-raw]

三轮均未见 panic 或栈溢出，均未发布完整 LOAD DAG。到时后两个并行版本由 TERM 结束，关闭并行的版本在 TERM 宽限期后由 KILL 回收，三轮均在 660 秒外限内退场。 [关闭并行退出][off-exit] · [原版 P-G 退出][old-exit] · [阶段 4 退出][new-exit]

## 验证

- 实现前的小夹具出现 2 次导入，触发调度门槛断言。初版断言和认证夹具分别修正了返回槽与 tactic 配置。用修正后的夹具重放旧行为时，恢复旧的 `Def::Assert` 拒绝条件只导入 1 次，停用批量调度使 72 叶夹具观察到零个远端线程。最终定向集 30 项通过，另有 1 项计时用例单独运行。 [门槛红测][red] · [旧行为重放][red-replay] · [绿测][green]
- `cargo fmt --all -- --check`、`git diff --check` 和 release 构建通过。Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`），`RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 --release --no-fail-fast -p isla-lib -p isla --lib`。`isla` 300 项全过，`isla-lib` 1,381 项通过、24 项忽略，唯一失败是基线中已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。 [整库][rust] · [构建][build]
- Sail 0.20.1（`446fb477`），B64 I1–I5 在常规配置和将门槛设为 0 的并行配置下各 15 项通过。两轮的 off／recursive／flat 路径数一致。 [常规验收][sail] · [强制并行][sail-on]
- `make -o build-isarch solve-MRET` 使用冻结 RV64D IR、T32、路径限时 30 秒、进程外限 45 秒，退出 0 并产出 2 条用例。 [Make 日志][make] · [求解日志][mret]

[worktree]: ../../../../../.worktree/isla-stage4-20261124/
[arms]: ../../../../../.worktree/isla-stage4-20261124/isla-lib/src/executor/region_merge/parallel_arms.rs
[cert]: ../../../../../.worktree/isla-stage4-20261124/isla-lib/src/executor/region_merge/parallel_errors.rs
[config]: ../../../../../.worktree/isla-stage4-20261124/isla-lib/src/config/path_merge.rs
[readme]: ../../../../../.worktree/isla-stage4-20261124/README.md
[red]: ../../../../../.worktree/isla-stage4-20261124/artifacts/red-complete.log
[red-replay]: ../../../../../.worktree/isla-stage4-20261124/artifacts/red-replay.log
[green]: ../../../../../.worktree/isla-stage4-20261124/artifacts/green-third.log
[i5-old]: ../../../../../.worktree/isla-stage4-20261124/artifacts/i5-pg/run.log
[i5-new]: ../../../../../.worktree/isla-stage4-20261124/artifacts/i5-stage4/run.log
[sail]: ../../../../../.worktree/isla-stage4-20261124/artifacts/sail/scenarios.md
[sail-on]: ../../../../../.worktree/isla-stage4-20261124/artifacts/sail-forced/scenarios.md
[make]: ../../../../../.worktree/isla-stage4-20261124/artifacts/mret-make.log
[mret]: ../../../../../.worktree/isla-stage4-20261124/output/log/MRET.log
[pg-historical]: ../../../../../.worktree/isla-nested-parallel-20261123/result-nested-parallel.md
[bench]: ../../../../../.worktree/isla-stage4-20261124/artifacts/bench.log
[bench-repeat]: ../../../../../.worktree/isla-stage4-20261124/artifacts/
[bench-suite]: ../../../../../.worktree/isla-stage4-20261124/artifacts/bench-from-suite.log
[frozen]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/
[runner]: ../../../../../.worktree/isla-stage4-20261124/artifacts/run-probe.py
[summarizer]: ../../../../../.worktree/isla-stage4-20261124/artifacts/summarize-probes.py
[off]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-off-600/summary.json
[old]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-pg-600/summary.json
[new]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-stage4-600/summary.json
[old-raw]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-pg-600/raw.log
[new-raw]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-stage4-600/raw.log
[off-exit]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-off-600/exit.json
[old-exit]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-pg-600/exit.json
[new-exit]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-stage4-600/exit.json
[rust]: ../../../../../.worktree/isla-stage4-20261124/artifacts/rust-release.log
[build]: ../../../../../.worktree/isla-stage4-20261124/artifacts/release.log
