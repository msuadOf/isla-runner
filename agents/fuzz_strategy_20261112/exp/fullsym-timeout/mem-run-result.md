# 最终提交版本的64GiB复验：停在本机调度准入

**内存统计已实现并提交，但两项64GiB全符号探索没有取得执行结果。** 最终提交为独立分支 `fix/fullsym-timeout-20261115@9b182bddc5eac4027ea9e239a12a821ce2d9296d`，继承11bc6c2b的终态与模型缓存修复，不追主线、不合并、不push。

LOAD于2026-11-16 02:12:20提交共享scheduler，直到02:42:39仍为queued、无节点。排队至少1818.587秒（30.31分钟），按brief的“单步30分钟无进展”取消；最终退出130，`queue_cancelled=true`、`execution_confirmed=true`。**这不是模型运行超时，也不是64GiB内存上限失败。** 同一准入步骤已达到停止条件，STORE没有再提交。没有自行降线程、落盘或换方案。

## 实际执行状态

| 项目 | LOAD | STORE |
| --- | --- | --- |
| 全局唯一ID | `fsm64_4f9cd93c79ed_load` | `fsm64_f3dcaa005be6_store`（仅准备） |
| scheduler结果 | cancelled／130，排队取消 | 未提交 |
| 停止位置 | 本机CPU准入，未分配节点 | 同一步骤停止后未启动 |
| 排队耗时 | 至少1818.587秒 | 不适用 |
| 探索耗时 | 未启动，无测量 | 未启动，无测量 |
| RSS峰值 | 无运行进程，无测量 | 无测量 |
| 活动／排队帧、检查点、终态、保存点及模型缓存的运行分账 | 无实测快照 | 无实测快照 |
| 完整DAG | 无 | 无 |

不能将未启动项的RSS或分账填成0，也不能将单测构造的统计值当模型实测。此前32GiB候选的数据仍只适用于旧版本，不转署为9b182bdd的性能结论。

## 版本、配置与资源

原IR为 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`；配置从 `isla/configs/riscv64_xiangshan_fullsym.toml` 冻结到 `raw/mem-run/inputs/config.toml`，解析键值与任务分支配置一致，差异仅注释。不使用新非对齐IR，不加固定指令或前态限制。

命令保持T32／default／path merging／DAG-only／both／merge diagnostics summary，并新增 `--memory-stats`；具体请求见 [LOAD](raw/mem-run/fsm64_4f9cd93c79ed_load-task.json)、[STORE准备项](raw/mem-run/fsm64_f3dcaa005be6_store-task.json)。本机输出目录为 `scheduler/runtime/fullsym-mem-20261116/`，通过 `scheduler/scripts/append_queue.py` 追加 `scheduler/runtime/daemon/queue.json`，外限120m、priority=0。

共享调度器没有逐项节点筛选字段。本轮通用任务保守预约64核、实际执行仍T32，既有总容量检查使48／32核远端不符合要求，节点选择和准入仍交scheduler。payload准备独立user scope，MemoryMax=68719476736、MemorySwapMax=0；另对本次ID配置同样RSS上限，调度器已接受。因为未启动，scope未创建，上限未实际触发。未更改节点配置或其它任务上限。

观察期间本机三个消融任务持续占有96核预约，动态他人占用约44.9–68.0核，可准入余量持续为0，未满足本项32核的准入门槛；这是scheduler资源口径，不是模型CPU用量或内存需求。逐次快照见 [observations.jsonl](raw/mem-run/observations.jsonl)。

## 实现与验证

`--memory-stats` 独立开关，默认不创建统计状态、遍历、计时或取统计锁；热路径仍有开关读取和分支，不声称字面零指令开销或已证明性能无损。周期输出活动实例／采样覆盖和年龄、帧／检查点估算、排队统计、终态保留估算、各层保存点容量与模型缓存引用数、VmRSS／VmHWM。共享及Z3等缺口明确列出，不能将分类字节相加当RSS。

限定review发现的逻辑TaskId并发冲突与嵌套TLS覆盖两项P1，已同轮修复且有先红后绿证据。最终内存测试9/9、复用报告器回归6/6、release构建、fmt／diff检查通过；release约3分24秒，构建后源码提交并冻结二进制。回归直接覆盖登记／析构的并发与嵌套，未构造完整executor分叉或普通collector端到端程序。没有重复整轮review或扩大功能测试；旧六份judge不是本轮动态验收。

详见 [实现及测试命令](raw/mem-run/implementation.md)、[限定审查与修复闭环](raw/mem-run/review.md)、[最终版本](raw/mem-run/final-version.json)。

## 收尾与剩余工作

本次仅1项scheduler请求，已取消并确认结束；无本任务pending、任务目录进程或脱离会话进程。STORE仅有准备文件，无请求；已移除本次两个ID的资源覆盖。共享scheduler及其它任务继续运行，未杀消融进程。[最终结构化记录](raw/mem-run/run-summary.json)、[scheduler退出证据](raw/mem-run/load-final-result.json)。

**仍需在本机有调度余量时，以已提交9b182bdd的同一输入和64GiB限制完成LOAD／STORE各一次，才能取得内存分账和完整性能结论。** 本轮按停止规则收尾，没有留后台任务等待。
