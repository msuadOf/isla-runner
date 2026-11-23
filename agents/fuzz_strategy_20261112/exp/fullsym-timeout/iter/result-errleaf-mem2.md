# LOAD 错误叶的事务内事件共享

**同样结束 52,429 个区域、完成 31 个成功根时，LOAD 的错误叶事件向量从 19.76 GiB 降至 0.227 GiB，缩小 87.1 倍。** 同点存活堆从 55.77 降至 3.55 GiB，能从栈直接归到错误叶快照的分配从 37.70 降至 0.373 GiB。600 秒整场峰值 RSS 从 56.62 降至 10.59 GiB（下降 81.3%）。两场均到程序时限，完整 LOAD DAG 仍待验证。

实现位于父仓 `189e935a` 固定的 Isla `8f8a4371` 之上，分支为 `perf/errorleaf-mem2-20261123`。Git 提交与合并由 Claude 处理。

## 事件如何共享

旧实现为每叶重算逻辑臂可见性。它保留全部 SMT 事件、可见的普通事件，并按本臂实际的寄存器读取合并守卫和选择位置。每个入选事件都会执行 `Event::clone`，表达式中的 `Box` 也随之复制。旧向量按值存放事件，独立的堆分配来自向量本身、表达式和其他载荷。投影结果随后移入另一个连续向量，根入口之前的事件才使用共享引用。臂内错误由 `ArmErrorSink` 按到达顺序保留，只有根提交后才逐项认证和发布。 [旧版堆报告](../../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-rss.md) · [错误叶缓冲与发布](isla-lib/src/executor/region_merge.rs)

候选在首次需要快照时，将事务缓冲区按最多 64 个事件冻结为不可变数组。每块用 64 位记录本叶可见的位置。两条臂即便只选中块内不同的事件，也能共用这一数组。部分选中的块会连同块内未选位置一起驻留。前一段和可见位置都相同时，整段投影节点也共用。保存点对事务内的冻结数组和投影节点只持弱引用，叶释放后即可回收。每个叶单独保存当时的活动条件、访存／诊断守卫和周期计数。寄存器读取可能被后续的同值读取归到更早的位置，因此每叶仍重新判定可见性。 [不可变分段](isla-lib/src/smt/error_snapshot.rs) · [投影和冻结](isla-lib/src/smt/transaction.rs)

回滚、丢弃导致的事件移位、守卫重写和定义属性改写，都从最早可能变化的位置截短可复用范围。旧叶仍读原数组。缓存导出按可见位置顺序枚举，事务内的物理分段不会新增 DAG 检查点。 [迹的遍历和回放](isla-lib/src/smt.rs) · [缓存发布](isla-lib/src/executor/path_cache/trace.rs)

## 夹具与回归

同一逻辑臂先写入 257 个编号事件，每次再追加一个、冻结一叶。保留全部叶直到根回滚之后，逐叶逐事件检查从 0 开始的完整序列，再按对象地址计数。

| 同时存活的错误叶 | 旧版独立事件对象 | 候选独立事件对象 |
| ---: | ---: | ---: |
| 4 | 1,038 | 261 |
| 16 | 4,248 | 273 |
| 64 | 18,528 | 321 |

旧版的对象数等于各叶序列长度之和，候选恰好保留 257 个公共事件和每次追加的一个事件。另一个夹具验证原槽位被回滚复用、已冻结的断言被守卫包装、位向量定义属性改写，以及在回放中改写一个叶后另一叶仍读到原值。已有固定期望逐项核对事件与守卫、见证、JSON 和二进制缓存字节。 [红测](artifacts-errleaf-mem2/red.log) · [绿色结果](artifacts-errleaf-mem2/final-arm_error_snapshot.log) · [夹具](isla-lib/src/smt/transaction_tests.rs)

各组使用 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1`，组间有重叠。`cargo fmt --all`、格式检查、`git diff --check` 和 `cargo build --release --bin isarch` 均通过。 [release 构建](artifacts-errleaf-mem2/release.log)

| 筛选词 | 通过 | 忽略 |
| --- | ---: | ---: |
| [arm_error_snapshot](artifacts-errleaf-mem2/final-arm_error_snapshot.log) | 4 | 0 |
| [region](artifacts-errleaf-mem2/final-region.log) | 325 | 22 |
| [loop](artifacts-errleaf-mem2/final-loop.log) | 54 | 1 |
| [merge_diagnostics](artifacts-errleaf-mem2/final-merge_diagnostics.log) | 8 | 0 |
| [nested_merge_failure](artifacts-errleaf-mem2/final-nested_merge_failure.log) | 17 | 0 |
| [finite_domain](artifacts-errleaf-mem2/final-finite_domain.log) | 32 | 0 |

## 相同已结束区域数下的 LOAD

每格依次为同版基线和候选。存活堆、事件向量、其他快照分配和 RSS 的单位均为 GiB。候选的事件向量合计了共享数组和叶私有的活动条件向量。

| 已结束区域 | 在途区域 | 采样时刻（秒） | 存活堆 | 错误叶事件向量 | 向量降幅 | 快照其他分配 | 当时 RSS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 31,394 | 84／84 | 64.6／64.6 | 18.47／2.44 | 7.11／0.145 | 49.0 倍 | 6.03／0.084 | 18.11／2.43 |
| 41,824 | 112／112 | 125.8／110.5 | 34.02／2.98 | 12.65／0.183 | 68.9 倍 | 11.15／0.104 | 33.26／2.92 |
| 52,429 | 111／112 | 202.1／187.2 | 55.77／3.55 | 19.76／0.227 | 87.1 倍 | 17.95／0.146 | 55.11／3.53 |

以上计数取 GDB 附加前的最近完整区域快照。采样以原有周期日志触发，进程继续运行。在 52,429 个区域处，候选的共享事件数组占 0.214 GiB，叶私有向量占 0.013 GiB。另有 0.146 GiB 可从调用栈归入同一快照。未能归到快照的递归表达式克隆从 14.95 降至 0.48 GiB，此项单列。三处两版的已结束根均为 31 个成功。最后一处在途区域数相差 1。 [基线逐点数据](artifacts-errleaf-mem2/baseline/metrics.json) · [候选逐点数据](artifacts-errleaf-mem2/candidate/metrics.json) · [基线 jeprof](artifacts-errleaf-mem2/baseline/regions-52429.jeprof.txt) · [候选 jeprof](artifacts-errleaf-mem2/candidate/regions-52429.jeprof.txt)

## 450 秒前后和整场结果

下表使用实际程序秒。相同墙钟时刻两版通常已执行到不同位置。

| 程序时刻，基线／候选 | 已结束区域，基线／候选 | 存活堆，GiB | 错误叶事件向量，GiB | 快照其他分配，GiB | 当时 RSS，GiB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 440.5／440.3 | 118,955／126,247 | 54.60／7.54 | 18.34／0.070 | 16.64／0.071 | 53.21／7.25 |
| 450.4／450.3 | 122,129／129,166 | 53.60／6.67 | 17.39／0.063 | 15.80／0.050 | 55.61／6.95 |
| 460.4／460.3 | 122,129／129,166 | 44.16／6.61 | 14.09／0.007 | 12.84／0.003 | 45.11／6.62 |

[基线 450 秒 jeprof](artifacts-errleaf-mem2/baseline/memory-450.jeprof.txt) · [候选 450 秒 jeprof](artifacts-errleaf-mem2/candidate/memory-450.jeprof.txt) · [分账脚本](artifacts-errleaf-mem2/profile-mem2.py)

| 600 秒观察窗 | 同版基线 | 候选 |
| --- | ---: | ---: |
| 最后完整快照的已结束区域 | 150,390 | 164,010 |
| 同快照的在途区域 | 57 | 85 |
| 成功根 | 201 | 208 |
| 拒绝根 | 26 | 28 |
| 分开交付根 | 5 | 5 |
| 已结束根尝试总数 | 232 | 241 |
| 进程峰值 RSS，GiB | 56.62 | 10.59 |
| isarch 实际回收时刻，秒 | 603.05 | 602.98 |

七个原始 `translateAddrWithPBMT@13` 长根逐 task 对应，两版均在 `zeros@0` 报 `solver_unknown` 并拒绝。根结果按 `merge_root_end.outcome` 计数。基线启动时同机还有一个重负载符号执行进程，候选启动时预检未发现同类进程。墙钟完成量只作本次观察。错误叶的可重放事件、认证和发布由定向夹具覆盖，本次限时内没有生成可做全量逐叶对比的 DAG。 [逐根位置](artifacts-errleaf-mem2/original-roots.json) · [基线预检](artifacts-errleaf-mem2/baseline/preflight.txt) · [候选预检](artifacts-errleaf-mem2/candidate/preflight.txt)

## 运行条件与退出

历史堆报告使用 Isla `9d19f35c`。本次增跑一场无改动的 `8f8a4371` 基线，以免把期间有限域优化的影响记到错误叶改动上。复用该版本上一场已构建的完整调试符号 release，为两份二进制各建单独硬链接。两场在 scheduler 的 `public-Super-Server` 串行运行，采用同一冻结 LOAD IR、B-retry TOML、官方 Z3、观察库和 `-T 64`。逐路径 3,600 秒，程序 600 秒，外限 720 秒。每项提交前用临时文件和 rename 按队列项写入 96 GiB RSS 限额。 [基线实参](artifacts-errleaf-mem2/baseline/B-retry/argv.txt) · [候选实参](artifacts-errleaf-mem2/candidate/B-retry/argv.txt) · [资源登记](artifacts-errleaf-mem2/submit-stage.py)

jemalloc 平均每 1 MiB 采样一次。GDB 在任务内同步调用 `prof.dump`。离线按原脚本做逐栈加权，并将分段数组计入候选的向量分项。RSS 取进程状态，高水位与 wait4 对照。两场均在时限发出 TERM 后回收 isarch。scheduler 确认退出，逐次 GDB 调用均成功 detach 且 `TracerPid=0`，监督进程、timeout 和 isarch 的 PID 已退出。 [基线调度终态](artifacts-errleaf-mem2/baseline/scheduler-result.json) · [候选调度终态](artifacts-errleaf-mem2/candidate/scheduler-result.json) · [退出核对](artifacts-errleaf-mem2/exit-audit.json)
