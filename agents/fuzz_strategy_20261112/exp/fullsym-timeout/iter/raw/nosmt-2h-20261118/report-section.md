

## 无 SMT 两小时长测

**结论：本轮未得到完整 DAG。LOAD、STORE 各实际运行一次，分别约 50.0、28.2 分钟达到 RSS 70 GiB 停止线，按简报提前取消；队列均未清空，也未发布路径缓存。** 两路真实 SMT check 均为 0，所有已保留终态均明确标为 `uncertified`。共享合并历史后的程序越过了历史 115 秒 OOM 点，但本轮整体内存仍持续增长，尚未达成完整 clause 目标。

这不是两小时墙钟耗尽，也不能据此断言放开内存后一定超过两小时；本轮验证的是指定 80 GiB scope／70 GiB 主动停止条件下的行为。没有绕过停止条件继续跑到 OOM，也没有重跑任一路。

### 受测版本、构建与限定回归

2026-11-18 执行 [brief](brief-nosmt-2h.md)。受测树 `.worktree/isla-no-smt-port-20261118`，分支 `merge/no-smt-20261118`，HEAD `36c5ae6a2c35c65ef28a9d06ddc99d78ea1618b5`：含无 SMT `ae0b582d` 和共享历史 `bd10b9de`。受测跟踪文件开始／结束均干净；原有 untracked 证据和构建目录保留。

先在该树新执行 `cargo build --release --bin isarch -j 8`，用独立 `target-port-no-smt`、`RUST_MIN_STACK=67108864`、官方 Z3 `d6c9b4fbb / 5.4.0` 的链接与运行库路径；构建 78.383 秒成功。Rust／Cargo 1.93.1。未替换系统 Z3，未改变项目依赖。

| 检查 | 本轮结果 |
| --- | --- |
| 区域 | 120 PASS，5 既有忽略 |
| 共享历史 | 4 PASS |
| 去重／断言义务 | 18 PASS |
| isla-lib 的 no_smt 定向 | 10 PASS |
| CLI／TOML region_options | 5 PASS；另有 isla no_smt 过滤的 3 项通过，不计入上述 10 项 |
| path_cache／solve_summary | 7／3 PASS |
| isarch exec | 76 PASS，7 既有缺 `rv64d.ir` 失败；失败名单与原证据完全一致，整组不标 PASS |
| 默认小编码样本 | 两侧退出 0，各 1 条、48,945 字节，逐字节相同 |

默认对照为 `ITYPE / 0x00000013`、同冻结 IR／配置、T32、default tactic、path-merging；对侧使用已签收且来源为 `isarch@bd10b9de` 的 `raw/shared-merge-history-20261118/isarch-final`，本侧使用本轮新构建。只签这份小样本，不将其当作全输入域等价。

[实际构建及回归命令](raw/nosmt-2h-20261118/verify.py)、[逐项结果／7 项失败名单](raw/nosmt-2h-20261118/regression-summary.json)、[默认对照](raw/nosmt-2h-20261118/default-comparison.json)、[来源与预算](raw/nosmt-2h-20261118/provenance.json)。准备过程的文件名修正、误选包／误拼 target 后纠正等均留在 [准备记录](raw/nosmt-2h-20261118/preparation-notes.md)，未计为正式实验。

### 实际运行与结果

完整 IR 为 `exp/cache/inputs/rv64d.ir`；基础配置为 `raw/merge-iterate-20261116/inputs/current.toml`。只新建实验配置副本，追加 `[execution_limits.region_options]` 的 `no_smt`、`defer_exit_check`、`lazy_z3_scope`、`witness_eval`、`progress`、`probe_round_cost`、`probe_query_timings` 七项 true，不改基础文件或模型。

提交前已声明：两路本机 `public-Super-Server`、各 T32；逐路径 `--timeout 7200s`、包装 `timeout --signal=TERM --kill-after=5s 7260s`、scheduler 外限 7500 秒；不加 `--smt-timeout`。两路同时进入同一前台 scheduler 批次，带 `--continue-on-timeout --continue-on-error`。每路 scope 的 `memory.max=85899345920`、`memory.swap.max=0`、`memory.oom.group=0`，scheduler 实际 RSS 轮询上限也是 80 GiB。均有活动时读回证据。

原 argv 的主要部分如下，STORE 只相应替换 clause／缓存目录：

```text
isarch -A rv64d.ir -C scenario.toml -T 32 --verbose -D s
  --path-merging --tastic default --path-cache-write cache/LOAD
  --path-cache-format both --path-cache-only solve-state --clause=LOAD
  --timeout 7200s --merge-diagnostics summary --memory-stats
```

| 指标 | LOAD | STORE |
| --- | ---: | ---: |
| 监督器实测墙钟 | 3000.207 s | 1692.566 s |
| 最终已保留候选终态 | 5491 | 6850 |
| normal／sail_exception | 2646／2845 | 4493／2357 |
| `certification=uncertified` 终态行 | 5491 | 6850 |
| 已采样 RSS 峰值 | 70.464 GiB | 70.159 GiB |
| scope 已见峰值 | 70.614 GiB | 70.633 GiB |
| 最后队列快照／快照年龄 | 2999／11.7 s | 1307／18.1 s |
| 最后 active_tasks | 32 | 25 |
| 真实 check | 0 | 0 |
| panic／scope OOM | 0／0 | 0／0 |
| 退出 | 主动取消，143，确认退出 | 主动取消，143，确认退出 |
| 最终缓存／manifest／最终 summary | 未发布／未生成／未收尾 | 未发布／未生成／未收尾 |

停止请求在 RSS 70.464／70.159 GiB 时发出。采样每 5 秒，取消与清理也需时间，所以峰值略超过 70 GiB；均远低于 80 GiB，未发生 OOM。scope journal 约 70.6 GiB 的峰值与采样一致。队列／active 是已有协作采样，可能较旧，不能把瞬时 active=0 或采样释放当成探索结束。

没有已发布 DAG，缓存字节数／DAG 节点规模为 **NA**，不能写成“空 DAG”或把候选终态数当作已认证可达路径数。实际命令与资源见 [LOAD task](raw/nosmt-2h-20261118/load-task.json)、[STORE task](raw/nosmt-2h-20261118/store-task.json)、[活动资源核对](raw/nosmt-2h-20261118/active-resource-audit.json)。

### 推进曲线、卡点与粗外推

![无 SMT 两路推进、RSS、队列和终态吞吐](raw/nosmt-2h-20261118/progress.png)

[每分钟处理表](raw/nosmt-2h-20261118/curve.csv)、[5 秒原始观察](raw/nosmt-2h-20261118/observations.jsonl)、[可缩放图](raw/nosmt-2h-20261118/progress.svg)。图只保留实际进程存活段，未将退出后的 RSS=0 当作内存收敛；时间起点接近程序启动，精确退出耗时取上表监督器数据。

前段可以较快产生候选，但之后反复出现长批次停顿和新任务补充。LOAD 约 25–30 分钟总终态几乎不增，随后继续产出；最终队列仍约 3,000。STORE 的队列曾下降，又回升，停止时仍约 1,300。

末 5 分钟对队列快照做线性拟合：LOAD **+27.0 项/分钟**、STORE **+60.8 项/分钟**；RSS 同窗口约 **+1.34／+2.62 GiB/分钟**。据这个粗模型，队列没有可用的有限清空时间，无法可靠外推完成时刻；这不证明永不终止，也不是“两小时必然不够”的证明。后续分支补充和快照延迟会改变斜率。[外推参数](raw/nosmt-2h-20261118/extrapolation.json)。

最后一个完整累计快照的已结束根区域结果如下；这是区域尝试结果，`nesting_limit`、`incompatible_state` 等通常回退普通执行，不等于对应架构输入被丢弃，也不等于整条 clause 已结束：

| 区域结果 | LOAD | STORE |
| --- | ---: | ---: |
| `exit` | 44 | 128 |
| `incompatible_state` | 4543 | 4876 |
| `nesting_limit` | 3982 | 3687 |
| `region_escaped` | 547 | 295 |
| `smt_error` | 9 | 0 |
| `state_effect` | 107 | 115 |
| `success` | 1100 | 654 |
| `union_payload` | 14 | 2 |

`pmpCheck@76`（受测 IR 对应 `sail-riscv/model/pmp/pmp_control.sail:123`）是已结束根区域的主要累计耗时位置；`matching_pma_bits_range@22` 对应 `sail-riscv/model/sys/pma.sail:112`。两者均已多次成功结束，因此不能描述成“完全卡在第一次 PMP/PMA”。完整逐位置数据在 analysis.json。

| 已记录的循环轮次 | LOAD | STORE |
| --- | ---: | ---: |
| 条数 | 8192 | 4431 |
| 单轮 P50（秒） | 1.214 | 0.748 |
| P90 | 3.505 | 1.837 |
| P95 | 4.310 | 2.114 |
| P99 | 5.244 | 2.613 |
| 最大值 | 7.902 | 3.628 |

已记录轮次的保存点／事件缓冲累计分别为 LOAD 6209.3／5149.7 秒、STORE 1665.9／1452.5 秒，显示无 check 后仍有显著构造与执行成本。这些是可跨线程重叠的累计值，不是进程墙钟或完整 CPU 分账。普通 probe 事件有 250,000 条上限；LOAD 的 round 还在约 1671.284 秒触及 8192 条上限，所以上述分布是有记录前段，不代表全程或未结束轮次。check 使用独立 200,000 条额度，未触截断，实际记录为 0；累计区域 SMT 查询亦为 0。

`--memory-stats` 的最后 resident_paths 为 5460／6833，略早于最终终态数。resident_bytes、frame_bytes 是逻辑估算，会重复计共享载荷；不能把它们相加当 RSS。本轮没有存活分配归因，不断言全部内存具体归属于 Rust 或 Z3，也不把共享历史修复后的剩余增长重新归为已修掉的深复制。

### 未认证标记、假设与无法继续的分布

两路全部终态行均带 `uncertified`。长测没有最终 manifest／summary，因此不能宣称已在这两份实际缓存上核实未认证标记；该行为只由上面的缓存／摘要回归覆盖。最后已见累计 `assumed_safe_checks` 下界为 **LOAD 1584、STORE 1115**；结构证明计数下界分别 221／433。取消后没有最终全量快照，不冒充精确最终总数。

每个假设位置的次数与 Sail 文件／行号，以及所有执行错误的位置分布，见 [完整位置表](raw/nosmt-2h-20261118/source-distributions.md)。主要假设包括 `sys/mem.sail:184:10` 和 `:184:20`（LOAD 各615、STORE 各391）、`sys/mem.sail:86:18`（127／72）、`sys/vmem.sail:212:11`（21／39）；这些相对文件名均以 `sail-riscv/model/` 为前缀。

明确记录为无法继续并终止路径的原因如下：

| Clause | 原因 | 受测 Sail 位置 | 路径日志条数 |
| --- | --- | --- | ---: |
| LOAD | `extension` | `sail-riscv/model/prelude/prelude.sail:90:29` | 3 |
| LOAD | `read_mem` | Sail 标准库 `concurrency_interface/read_write_v1.sail:182:20` | 1 |
| STORE | `subrange_internal` | `sail-riscv/model/sys/vmem_utils.sail:224:30` | 21 |

标准库位置的完整仓库相对来源由受测 IR 文件表解析，保存在 analysis.json。所有行号均指冻结 IR 的源位置，不等于本轮重新生成或逐行复核了当前模型。诊断调用下界另有 LOAD extension=12／read_mem=1、STORE subrange_internal=21；调用计数包含推演尝试，不与明确终止路径数混算。

完整 raw.log 中 LOAD **801**、STORE **952** 条执行错误，主要为 `core/types.sail` 的 `Type error: No possible value for constructor`（例如 LOAD 的299行164条、296行154条，STORE的265行193条、262行190条）。它们不同于已保留的 sail_exception 终态；不能仅凭这些未认证路径断言存在真实可达模型错误。scheduler 的 error_count=0 来自包装过滤后的控制台，不能拿来推翻原始日志。正式计数采用原始文件，无控制台尾段重复计数。

### 离线抽样、退出与未验证项

两路都未满足“探索结束且发布缓存／manifest”的前提，故 **TraceReader 的随机 N=64 离线抽样未执行**；SAT／UNSAT／Unknown、认证耗时、不可行比例及误差均为 NA，不能从执行错误比例替代估计。没有实现无输入可消费的抽样工具，也没有解除普通缓存读回的 uncertified 拒绝。本轮终态均为候选，不是验收结果。

两项请求均 execution_confirmed=true、143、remaining_group_cleanup=false；scope inactive、ControlGroup 为空，原 supervisor／timeout PID 和进程组成员均不存在，OOM／oom_kill／oom_group_kill／memory.max 命中计数全为0。scheduler 与观察器已退出，controller/入口返回0仅表示取消后的批次收尾成功，不能当作探索 PASS。[退出审计](raw/nosmt-2h-20261118/exit-audit.json)、[LOAD scope journal](raw/nosmt-2h-20261118/load-scope-journal.txt)、[STORE scope journal](raw/nosmt-2h-20261118/store-scope-journal.txt)。

原始日志、全部任务、观察与处理脚本集中于 `raw/nosmt-2h-20261118/`；[汇总 JSON](raw/nosmt-2h-20261118/analysis.json) 保存完整累计快照与诊断截断边界。没有修改 Isla／Sail 源码、IR、模型或基础配置，没有 workaround，没有提交／合并／push，也未干预其它任务。配置与 scheduler 的资源覆盖仅存在本实验新建副本中；原有 dirty／untracked 内容保留。按 brief 的具体写入范围，仅向本报告追加结果，其余记录新建在本轮 raw 目录。

完整 DAG、更多内存下是否能在两小时完成、候选可行比例、完整语义与 judge 均未验证。本轮直接结论是：**在指定停止条件下，两路都先碰到内存线，队列尚未耗尽；零 SMT check 本身不足以达到完整 DAG 目标。**
