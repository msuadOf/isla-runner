# 首段公共译址与循环拆片

冻结 SD 选中 `vmem_write_addr@94`，在正常返回 `@95` 拆片。冻结 LOAD 选中 `vmem_read_addr@137`，在 `@138` 拆片。本机 SD 长档的公共前缀用时 **46.15 秒**，`n=4` 的首段在 **281.59 秒**写入，前三段已完成。第四段译址内的 PMP 检查到限，`n=8` 与整组 `@298` 缺测。LOAD 短档确认共享译址后按 8／4 字节分别读取前两片首段，600 秒档未启动。4090 在 30 分钟排队窗口内持续占满 48 个调度核，未取得同节点长档对照。 [简报](brief-shared-prefix5.md) · [SD 长档](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-local-candidate-store.json) · [LOAD 短档](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-probe120-load.json)

## 冻结输入和计时

候选和基点使用相同站点探针、冻结 IR、TOML、Z3 以及 `-T 32`。SD 指令为 `0x0020b023`，程序／调度限时为 1200／1260 秒。LOAD 指令为 `0x0000b103`，使用既有 LOAD 配置，限时为 600／630 秒。时刻从站点探针的首条事件计起，公共前缀耗时从入口事务启动计起。共享节点负载会影响墙钟。 [SD 输入与限时](../../.worktree/isla-shared-prefix5-20261129/artifacts/run-local-candidate-store/task.json) · [站点探针](../../.worktree/isla-shared-prefix5-20261129/artifacts/instrument.py)

| 本机候选 SD | 从 `@95` 进入该片 | 到首个带段宽的 `@140` | 该片开始至 `@140` | 首段 RAM 写入 | 成功侧到 `@231` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `n=1` | 53.61 秒 | 54.48 秒 | 0.87 秒 | 64.74 秒（8 字节） | 65.10 秒 |
| `n=2` | 65.23 秒 | 65.47 秒 | 0.24 秒 | 77.20 秒（4 字节） | 77.68 秒 |
| `n=4` | 259.43 秒 | 263.57 秒 | 4.14 秒 | 281.59 秒（2 字节） | 282.02 秒 |
| `n=8` | — | — | — | — | — |

- 公共 `@94` 内有 5 笔 PTE 读取。各片的第一段都从 `@95` 继续。后续段重新进入 `@94`。例如 `n=4` 的第二段从第一段写后的 RAM 版本 127191 读 PTE，第二、第三段分别在 543.22 和 854.54 秒写入。第四段读完 5 笔 PTE，在 1160.63 秒进入译址内的 PMP 检查。程序到限退出 124。 [SD 站点原始记录](../../.worktree/isla-shared-prefix5-20261129/artifacts/run-local-candidate-store/sites.jsonl) · [SD 收尾](../../.worktree/isla-shared-prefix5-20261129/artifacts/run-local-candidate-store/summary.json)
- 本机 120／145 秒短档的 SD 对照中，基点的 `n=1` 在 53.47 秒到 `@140`、88.03 秒写入，`n=2` 随后从原入口重新译址。候选公共前缀用时 42.93 秒，`n=1`、`n=2` 的首段 RAM 写入为 61.06／72.68 秒。两侧均退出 124。 [基点短档](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-compare120-base-store.json) · [候选短档](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-compare120-candidate-store.json)

- 本机 LOAD 短档的公共前缀用时 46.21 秒，含 5 笔 PTE 读取。`n=1`、`n=2` 在 55.13／66.31 秒进入各自的 `checked_mem_read`，在 64.90／76.61 秒从 RAM 读出 8／4 字节。`n=2` 第二段在 77.09 秒再次进入译址。基点在 77.42 秒完成 `n=1` 首读，随后从 `@94` 早拆进入 `n=2` 首轮译址。短档到限时均未观测整组 `@277`。 [LOAD 基点](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-compare120-base-load.json) · [LOAD 候选](../../.worktree/isla-shared-prefix5-20261129/artifacts/timings-probe120-load.json)
- 4090 的四个对照任务固定节点、相同 `-T 32`，等满 30 分钟仍未取得调度位，已全部取消。两版探针继承原站点和冻结配置，补了公共前缀边界与实际读写宽度。本次运行省去 CPU 栈采样，两版的站点采集相同。 [4090 节点资源](../../.worktree/isla-shared-prefix5-20261129/artifacts/4090-before-cancel.json) · [4090 调度终态](../../.worktree/isla-shared-prefix5-20261129/artifacts/4090-queue-final.json)

- 本机已跑完候选 SD 的 1200 秒档。其余本机长档在该任务结束后的 30 分钟内未获得调度位，已取消候选 LOAD 和基点 SD 的等待项。首批本机任务因调度器不自动布置本机输入而退出 2，改用预置输入的独立目录后 SD 重跑结束。一次短档复用了旧的缓存输出目录，程序到限后写缓存时退出异常；采用新输出目录重跑的 SD 数据已列入上表。 [本机调度资源](../../.worktree/isla-shared-prefix5-20261129/artifacts/local-before-cancel.json) · [调度终态](../../.worktree/isla-shared-prefix5-20261129/artifacts/scheduler-final.json)
- 4090 有 `-T 32` 调度位时，可用已准备的四项配置和新队列 ID 复验。现有本机数据足以确认首段只做一次译址、后续段沿用实写 RAM 版本，以及 `n=4` 已推进至第四段。LOAD 长档、4090 同节点长档对照与两个整组出口仍待测。 [4090 任务参数](../../.worktree/isla-shared-prefix5-20261129/artifacts/queue-4090.json)

## 实现

- 静态分析从已识别的段数槽出发，追踪同次调用返回的宽度字段、拷贝、结构体字段和整数转换。证明首轮各调用实参在候选守卫下共用同一表达式。例如升序下标为零，整数乘法给出零偏移。沿无回边的前进路径选择首个可推演的状态访问调用，正常返回处先保留调用方状态。若未选控制边能绕过已验证定义，维持早拆。 [静态选址](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/ir/regions/loop_control/shared_prefix.rs#L113)
- `PendingLoopSplit` 随帧保存调用作用域、入口控制值原绑定、候选及守卫、拆片边界和恢复槽。普通调用执行期间只允许所属调用层检查和消费。帧冻结、解冻、符号收集、重命名与汇合均保留这份关联。 [挂起状态](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L5) · [帧冻结](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/frame.rs#L349) · [帧汇合检查](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_engine.rs#L811)
- 在原入口的保存点内，以父条件与候选守卫并集试行。先确认实际顺序为升序，在公共调用前以小前缀证明各片活跃恢复槽的唯一值。到达边界后，用到达条件与原候选守卫的合取推演各片，并安装恢复值。RAM、寄存器和回滚缓冲随帧保留。遇到倒序、方向不明、恢复失败、多前沿、切点或试行错误，撤销事务并把原入口交给早拆。 [范围确认与恢复值](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L108) · [事务与回滚](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L153) · [各片的到达守卫](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_merge.rs#L1655)
- 实现与当前串行片段组织者共用事务。存在显式区域步数或片数预算、或正在远程臂中时，采用原入口推演，以避免试行占用父臂预算并继承现有远程交付约束。首版只处理已认证的顺序元组和一条可验证的首轮前进路径。 [准入条件](../../.worktree/isla-shared-prefix5-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L166)

## 正确性验证

- L16 在 `d995a40c` 的 8 个合并模式格中，`read_table` 的下标观测为 `[0, 0, 1]`，均因首笔重复而失败。候选为 `[0, 1]`。B64 缺省递归模式的两个结果迹引用同一个首读符号 `k!37`。逐输入核对返回字节、写宽、读写地址及事件顺序。L17 倒序在调用读表前撤销试行，仍以 `[0, 1, 0]` 调用，并逐输入核对访问。 [基线红测](../../.worktree/isla-shared-prefix5-20261129/artifacts/red-final.log) · [升序结果迹](../../.worktree/isla-shared-prefix5-20261129/artifacts/matrix/L16-shared-first-read/B64-default/recursive.paths.json) · [倒序日志](../../.worktree/isla-shared-prefix5-20261129/artifacts/matrix/L17-descending-first-read/B64-default/recursive.log)
- 从上层执行 `make -C isla test-path-merge`，输出在数据盘。B64／B129、缺省／长跑合计 1,284 格。既有 1,260 格与 `d995a40c` 的矩阵逐格一致。新增 24 格均为 PASS。最终为 1,264 PASS、8 XFAIL、12 TODO。 [矩阵比较](../../.worktree/isla-shared-prefix5-20261129/artifacts/matrix-comparison.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 通过，库单测 1,551 通过、27 忽略、3 过滤，集成测试 54 项和 doctest 3 项通过。`python3 -m unittest discover -s test/path-merge` 的 22 项通过。`cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。Rust 1.93.1、Sail 0.20.1 `446fb477`、Z3 5.4.0 `d6c9b4fbb`。 [库测试](../../.worktree/isla-shared-prefix5-20261129/artifacts/library.log) · [Python 测试](../../.worktree/isla-shared-prefix5-20261129/artifacts/python.log)

提交 `7104a94e`，父提交 `d995a40c`，Isla 私有分支 `perf/shared-prefix5-20261129`。段边界守卫缩写沿用基点，仓库变更集中在静态选址、帧和串行区域接入。
