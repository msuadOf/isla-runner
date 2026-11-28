# 跨种类事件顺序回归与全量扫描计数（2026-11-29）

**C17 为 FAIL。** 当 `x=1` 时，路径合并把 `ReadReg(R)` 从 RAM 读写之后移到了两次 RAM 访问之前。B64、B129 在缺省和长跑配置的八个合并格均复现，四个关闭格均通过。该缺陷保留为红测，本轮提交覆盖回归和计数诊断。

**3.3 的四处扫描在本次窗口内都不值得优先优化。** 最大项是重收局部槽位名，STORE 占进程 CPU 的 0.0281%，LOAD 占 0.0259%。四处全部消除的 CPU 时间收益上限分别为 0.0347% 和 0.0322%。当前数据支持这两个 600 秒窗口的判断。

## 3.3 全量扫描

用提交 `20ca12e0` 的 release `isarch`，启用 `smt-thread-interrupt`，复用 11 月 26 日冻结的 STORE、LOAD 全符号 IR 与配置。两场均为 `-T 32`、程序与逐路径限时 600 秒、调度外限 630 秒。调度器均分配到 `public-4090server`，两个窗口有重叠。线程 CPU 时间按扫描累计，以同次 isarch 进程的用户态和内核态 CPU 时间之和为分母。共享机负载可能改变时间和窗口内工作量。 [STORE 命令](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/store-r2/command.json) · [LOAD 命令](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/load-r2/command.json) · [统计通道](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/stats.rs#L413)

| Clause | 进程墙钟 | 进程 CPU | 退出 |
| --- | ---: | ---: | --- |
| STORE | 602.70 秒 | 2,303.32 秒 | 程序到限，124 |
| LOAD | 602.55 秒 | 2,977.76 秒 | 程序到限，124 |

| Clause | 计量位置 | 调用数 | 扫描元素或试配（累计／每次均值／每次最大） | CPU 秒 | 占进程 CPU |
| --- | --- | ---: | ---: | ---: | ---: |
| STORE | 候选缓存命中后复扫节点 | 37,609 | 1,206,398／32.1／406 | 0.153135 | 0.00665% |
| STORE | 试配重收局部槽位名 | 80,300 | 10,006,081／124.6／374 | 0.646640 | 0.02807% |
| STORE | 按组投影事务迹 | 0 | 0／—／0 | 0.000000 | 0.00000% |
| STORE | 补搜排列试配 | 0 | 0／—／0 | 0.000000 | 0.00000% |
| LOAD | 候选缓存命中后复扫节点 | 45,775 | 1,472,230／32.2／406 | 0.184724 | 0.00620% |
| LOAD | 试配重收局部槽位名 | 97,652 | 12,168,398／124.6／374 | 0.771448 | 0.02591% |
| LOAD | 按组投影事务迹 | 2 | 75／37.5／45 | 0.002990 | 0.00010% |
| LOAD | 补搜排列试配 | 0 | 0／—／0 | 0.000000 | 0.00000% |

- 候选缓存扫描计实际访问的 IR 节点，正缓存与直接拒绝用的负缓存各自计数。冷候选扫描另计，STORE 154 次访问 7,633 个节点，CPU 0.001026 秒，LOAD 134 次访问 6,813 个节点，CPU 0.000697 秒。 [准入扫描](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_merge.rs#L820)
- STORE 试配 40,150 次，LOAD 试配 48,826 次。表中分别累计两臂对 `vars` 和 `lets` 收集的槽位名，含重复键。按整个试配折算，每次约扫 249 个键。 [汇合试配](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_engine.rs#L779)
- 组迹投影计用于发布独立组的事务事件访问，同一事件被多遍扫描时逐遍计数。STORE 贪心分组 2 次共试配 6 次，CPU 0.006102 秒。LOAD 本窗口无贪心分组，两场均无严格下界检查或补搜。STORE 和 LOAD 成功生成的汇合计划分别为 38,603 和 46,946 个，每个计划输出 1 组。 [组迹投影](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt/transaction.rs#L552) · [贪心、下界和补搜](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_engine/join_groups.rs#L309)
- 若频繁的两处扫描各提速 10 倍，按当前占比折算，STORE 和 LOAD 的进程 CPU 时间分别约少 0.0313% 和 0.0289%。按组投影在 LOAD 即使完全消除也只省 0.00010 个百分点。补搜改动在这两个窗口的可测收益为 0。未触发的情形在更长窗口中仍可能出现。

四处数据均从收尾的 `[MERGE_STATS]` 取得。两项进程退出已确认，调度控制器退出 0。 [STORE 计数与 CPU](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/store-r2/scan-result.json) · [LOAD 计数与 CPU](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/load-r2/scan-result.json) · [队列结果](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/queue-status.json) · [调度结束](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/ended.json)

## C17 跨种类事件顺序

场景先向 `0x1000` 写入一字节 `0x35`。两臂都读回该字节并写到另一个地址，左臂先读 `R`，右臂最后读 `R`。`R` 值为 `0xa7`，完成后的 `out_value` 为 `0xa735`。场景在现有两套配置中使用顺序 RAM 和 `ordered_events = true`。 [C17 源码](../../.worktree/isla-calib-order-scan-20261128/test/path-merge/scenarios/C17-register-ram-order.sail)

下表省略两臂共同的初始化写。每次 RAM 读写的宽度均为一字节，数据均为 `0x35`。

| 输入 | 规格与关闭合并的结果 | 递归和平铺合并的结果 |
| --- | --- | --- |
| `x=0` | 读 `R` → RAM 读 `0x1000` → RAM 写 `0x1001` | 同规格 |
| `x=1` | RAM 读 `0x1000` → RAM 写 `0x1002` → 读 `R` | 读 `R` → RAM 读 `0x1000` → RAM 写 `0x1002` |

property 导出在同一条执行迹上给寄存器读和访存事件编号。运行器对每个输入重放逐事件守卫，证明生效条件和值唯一，再按编号核对整条访问序列。八个合并格都留下了实际汇合记录。C17 的四个关闭格为 PASS，八个合并格为 FAIL。 [C17 逐格结果](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/matrix-comparison.json) · [B64 缺省递归的执行迹](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/C17/B64-default/recursive.paths.json)

## 验收与提交

| 验收 | 实测 |
| --- | --- |
| 基点全矩阵 | 精确检出 `be425348` 源码，从上层运行 `make -C isla test-path-merge`。1,028 PASS、16 XFAIL、12 TODO，退出 0。 |
| 候选全矩阵 | `20ca12e0` 同命令。旧 1,056 格的状态、错误和形状诊断逐格一致，新增 C17 为 4 PASS、8 FAIL，Make 退出 2。 |
| `cargo test -p isla-lib -- --test-threads=16 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | `a082ea31` 退出 0。1,519 单元测试、54 集成测试、3 文档测试通过。27 项沿用库内忽略标记，按简报跳过 1 项。 |
| Python 场景运行器单元测试 | 11 项通过。新增的运行器检查能捕获各类事件内部次序相同、两类之间次序相反的情况。 |
| `cargo fmt`、`cargo fmt --check` 与 `git diff --check` | 退出 0。 |

两套矩阵使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 `d6c9b4fbb`，由本机调度器确认结束。初次库测试发现诊断一致性用例比较了冷热缓存分桶和 CPU 时间。复验保留原拒绝统计、求解次数、状态与执行迹比较，并单独核对冷热扫描各自的调用和节点数。复验提交只改库测试，矩阵和探针均使用同一份生产源码。 [基点矩阵](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/baseline-results.json) · [候选矩阵](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/candidate-results.json) · [调度终态](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/queue-status.json) · [库测试日志](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/lib-recheck.log) · [运行器测试](../../.worktree/isla-calib-order-scan-20261128/artifacts/scenario-runner-tests.log)

| 私有分支 `perf/calib-order-scan-20261128` | 内容 |
| --- | --- |
| `217319fd` | 逐输入核对寄存器读与 RAM 访问顺序 |
| `20ca12e0` | 统计准入汇合与组迹投影的全量扫描 |
| `a082ea31` | 核对冷热缓存扫描与诊断等价 |

磁盘 I/O 拖住了首轮构建，基点任务先到调度外限，随后构建与矩阵中间产物移至内存文件系统继续。探针首次派发时，4090 的缓存准备落到无写权限的 `/dev/cache`，同批 LOAD 在启动阶段被取消。将调度控制目录下移到独立的可写目录后继续，沿用同一二进制、输入和限时。 [首轮基点终态](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/first-baseline-queue-status.json) · [首轮探针终态](../../.worktree/isla-calib-order-scan-20261128/artifacts/probes/first-queue-status.json)
