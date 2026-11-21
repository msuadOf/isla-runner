# 简报：带 SMT 的全符号 LOAD/STORE 两小时长跑（最新 isarch、还原版 IR）

## 目标
用户要求：跑一遍**带 SMT**的 LOAD 和 STORE，2 小时预算，看跑起来会出什么问题。此前长跑都是无 SMT（`nosmt-long2/3`）。这次是求解开启的真实形态：要看 DAG 能否在 2 小时内生成、有无 error/panic/未完成路径、求解耗时与超时、内存。**重点是暴露问题**：把任何异常（Z3 超时、`smt_error`、退出码 66、panic、内存暴涨、查询耗时异常、停滞）都如实记录，不要为了让它"跑完"而改配置规避。

## 配置
1. 工作树 `.worktree/isla-smt-long-20261120`（分支 `perf/smt-long-20261120`，只放脚本与记录，不改源码），基于 isla 当前 `isarch` 头；release 构建（`--features smt-thread-interrupt`，与此前 judge/长跑一致），官方 Z3 5.4（`ldd` 核对 `libz3.so.5.4`）。
2. IR：**还原版 Sail 的 IR** `/data1/baiyifan/tmp/sail-revert-recheck-20261120/reverted/rv64d.ir`（对应 Sail-RISC-V 主线 `6dc62eaf` 之后的模型；记录其 SHA-256 做来源）。同时在报告里注明：若与主线 Sail 当前源码有偏差，以此 IR 为准。
3. 配置沿用 `.worktree/isla-nosmt-long3-20261120/artifacts/scenario.toml` 与 `run-long.py`/`progress.tsv` 格式（全符号前态、PMP 64（32 可写）、有限域与两类模型过滤、其余**缺省**），**改为开启 SMT**：不传无 SMT 开关；启用路径合并、延后出口检查、延后 Z3 作用域、见证求值（与此前 SMT 探针/judge 配方一致，参见 `result.md` "按需求解重测"和"访存请求长度"等章节里的配方），per-path `--timeout`：PMP 64 的门需要 ≥120 s，建议 `--timeout 1200s`（逐路径）；程序限时 7200 秒、外限 7800 秒。Z3 超时的处置沿用现行语义（路径 dead + 进程非零退出 66），**不要**改成 error 或忽略。
4. LOAD 与 STORE **同时**启动（本机 128 核，各 `-T 32`，不用 flock，不用 scheduler）。注意本机同时有其他任务（下一波实现任务会陆续起来），在进度文件里记录每个采样点的主机 load1，便于判断并行负载的影响。
5. 每 15 分钟记录：墙钟、RSS、区域根成功、在途区域、排队任务、未认证/已认证终态数、拒绝分布（按标签与前 10 站点）、**SMT 指标**：Z3 check 次数、累计 Z3 秒、查询耗时的中位数/p95/最大、超时数、模型枚举/有限域枚举次数、`smt_error` 的底层原因分类、增量求解上下文数量/内存。写入 `artifacts/progress.tsv`。
6. 若提前正常结束（生成完整 DAG）：记录墙钟、终态数、缓存 manifest、`complete` 字段，做 `--check-samples`/judge 抽样（沿用既有口径）确认有效；另一个继续跑完。
7. 异常处理：进程提前崩溃/panic/退出码非 0（66 以外也算）：保留日志、记录退出码与最后一次快照，**不要重跑掩盖**；先在报告里分析原因，必要时在小窗口（120 秒）复现并定位，再决定是否在同一配置下重跑一次（并记录两次）。内存逼近机器上限（可用内存 <16 GiB）时停止该进程并记录，不要拖垮共享负载。

## 结果
写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节"带 SMT 长跑（最新 isarch，还原版 IR）"：先结论（是否完成、耗时、终态数、错误/panic/超时、与 `nosmt-long3` 的对比：同时刻终态数、队列趋势、RSS）；SMT 指标表；问题清单（按严重度排序，每个问题给出日志位置、频次、可能原因，指向 `merge-principle-audit.md` Top 10 或新的缺口）；是否发现"有限域枚举/候选汇合在 SMT 下的额外查询开销"（对照无 SMT 的结果，统计由枚举引起的 Z3 check 与耗时）。

## 规矩
中文；本机运行；Z3 用官方 5.4；git 写操作只在该工作树分支；不留脱离会话的进程（长跑在本回合内等到结束，每 15 分钟轮询进度文件一次，不要更密）；本机其他任务的进程与文件不要碰；单次 30 分钟无进展且 RSS 无增长则停下写报告。汇报先结论后例子。

## 补充（第二轮）
这是同一配方在最新 `isarch` 头上的第二轮（上一轮 `smt-long` 在 `92945c96` 上完成，LOAD 326/STORE 394 正常终态，均未完成 DAG；`solver_unknown` LOAD 499/STORE 573、Z3 超时 41/42，集中在 `phys_access_check` pc 5/9/15、`pmaCheck@3`、`translationMode@56`；数据见 `.worktree/isla-smt-long-20261119/artifacts/`，可能已被清理，以 result.md 章节为准）。本轮除对比 `nosmt-long3` 外，**必须与上一轮 smt-long 对比同时刻终态数、队列、RSS、`solver_unknown`/超时计数**，并专门说明 JoinPlan、内存写汇合、循环/调用汇合是否改变了这些站点的分布。本轮新增能力默认全开，不要关闭任何。
