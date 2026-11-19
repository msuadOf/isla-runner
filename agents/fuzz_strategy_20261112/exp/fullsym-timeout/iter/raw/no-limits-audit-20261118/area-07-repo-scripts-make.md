# 区域 07 审计报告

**查到 11 项探索限制，其中 6 项由各自的默认入口带入，5 项只在显式加载 `export.toml` 时启用。旧的区域步数上限 8192 和嵌套上限 16 已从缺省行为去除。另有 4 项 scheduler 停机策略、6 组应保留的外层硬限制、5 组诊断上限。**

最直接的影响是原生 smoke 仍给 TLB 和页表遍历各设 4096 次分叉上限。即使实际运行未触及 4096，只要规则匹配到 IR，当前实现就会关闭自适应的循环逐轮合并。Make 的缺省入口也仍会为 77 个目标自动加载 workaround。配置迁移提交 `beef846f` 更新了字段位置，保留了这些行为。

指定目录所在的 `/data1` 挂载为只读，无法创建 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-07-repo-scripts-make.md`。完整报告如下。未修改源码、配置或 `result.md`，未运行 Cargo、isarch 或实验。

## 探索限制

“默认接入”表示入口按源码会传入该值。是否匹配实际 IR、触及上限或造成截断，仍需运行证据。

| 文件:行号 | 名称或键 | 当前值和缺省状态 | 对探索或 DAG 的影响 | 去除方案 |
|---|---|---|---|---|
| `difftest-xiangshan/smoke/isarch-fuzz/campaign.toml:8`、`:15` | TLB `branch_limit.max_forks_per_branch` | `4096`。`run.py:53` 默认加载 | 匹配 `sys/vmem_tlb.sail` 后，单条路径在同一分支作用域达到上限时截断。规则匹配后，即使上限未触发，也会阻止自适应循环逐轮合并 | 删除整个 TLB `branch_limit` 条目 |
| `difftest-xiangshan/smoke/isarch-fuzz/campaign.toml:17`、`:24` | 页表遍历 `branch_limit.max_forks_per_branch` | `4096`。默认加载 | 对 `sys/vmem_ptw.sail` 有同样影响。被截断的页表遍历后继可能无法进入 DAG | 删除整个页表遍历 `branch_limit` 条目 |
| `difftest-xiangshan/smoke/isarch-fuzz/campaign.toml:3` | `on_limit_reached` | `"truncate"`。默认加载，命中限制才触发 | 达限时停止路径。删掉此键后，Isla 内部仍缺省采用 `Truncate`，因此必须先移除触发限制 | 随两条区域限制一起删掉该键 |
| `difftest-xiangshan/smoke/isarch-fuzz/export.toml:16`、`:23` | TLB `branch_limit.max_forks_per_branch` | `4096`。显式加载时启用 | 导出前的符号执行仍可能截断 TLB 路径，并失去循环逐轮合并 | 删除整个 TLB 条目 |
| `difftest-xiangshan/smoke/isarch-fuzz/export.toml:25`、`:32` | 页表遍历 `branch_limit.max_forks_per_branch` | `4096`。显式加载时启用 | 导出前的符号执行仍可能截断页表遍历路径，并失去循环逐轮合并 | 删除整个页表遍历条目 |
| `difftest-xiangshan/smoke/isarch-fuzz/export.toml:3` | `on_limit_reached` | `"truncate"`。显式加载且达限时触发 | 可使待导出的路径缺少后继 | 随两条区域限制一起删掉该键 |
| `difftest-xiangshan/smoke/isarch-fuzz/export.toml:11` | `enumeration.class_cap` | `1`。显式加载，且 `enumeration.enabled=true` | 同一个守卫类只保留一个具体见证，限制枚举结果。已有 DAG 的守卫仍可表达该类的其他解 | 保留为初始 corpus 的显式配方。通用枚举缺省不限 |
| `difftest-xiangshan/smoke/isarch-fuzz/export.toml:12` | `enumeration.path_cap` | `1000000`。显式加载时启用 | 限制每条已完成符号路径的枚举总数。达到上限后，后面的守卫类或解可能不出现在导出结果 | 将运行时枚举缺省改为真正不限，再删此键。当前直接删键会落到 `65536` |
| `difftest-xiangshan/smoke/isarch-fuzz/run.py:51` | `--smt-timeout` | `5` 秒。默认传入，只有启用 `smt-thread-interrupt` 的二进制才施加单次操作时限 | 单次 Z3 操作可能先于逐路径或进程时限被中断，留下未完成路径 | 默认省略，仅允许显式覆盖。与求解器默认值一起改，否则带特性的二进制会回落到 60 秒 |
| `isla/scripts/run.mk:198`、`:204`、`:233` | `Z3_TIMEOUT_IMPL`、`SMT_TIMEOUT` | `thread_interrupt`、`1m`。Make 默认构建并传入。显式选 `direct` 时，`SMT_TIMEOUT` 缺省为空 | 本地 Make 和 scheduler 的 Make 接入都继承这条单次 Z3 操作时限 | 保留可选参数，把 Make 和求解器的单次操作时限都改为缺省不限 |
| `isla/scripts/run.mk:110`、`:111`、`:195`、`:233` | 目标专属 `EXECUTION_LIMITS_CONFIG` | 全局缺省空，77 个目标有专属绑定，运行对应目标即加载 | 例如 `VVTYPE` 会加载 `max_forks_per_branch=1`、`concretize`、非法用例配额和局部 fork 限制，减少分叉或用例。其余配置内容由对应区域审计 | 取消默认加载仍含探索限制的配置。需要保留的路径合并或其他配置应继续生效，旧限额由调用方显式选择 |

两个 smoke TOML 的区域都写成 `1:0` 到 `65535:0`。`65535` 是源码区间的终点，和该区间内的 `4096` 次分叉上限是两个不同的值。区域文件名在 IR 中按全名精确匹配。未匹配时规则不会挂入执行器，本次未用实际 IR 验证命中或截断。静态链路见 `isla/isla-lib/src/source_loc.rs:55`、`isla/isla-lib/src/executor/execution_limits.rs:313`、`:729`、`:869` 和 `isla/isla-lib/src/executor/region_merge.rs:344`。`export.toml` 没有写输出路径，仓库 smoke 的 `run.py` 加载的是 `campaign.toml`。

| 文件:行号 | 已撤销的缺省上限 | 现状与去除方案 |
|---|---|---|
| `isla/isla-lib/src/executor/region_merge.rs:15` | 区域步数，旧值 `8192` | `0c985a9f` 改为 `None`，已进入当前 HEAD。父仓库入口未重新设置该值。保留显式配置，缺省不限 |
| `isla/isla-lib/src/config/region_options.rs:59` | 区域嵌套深度，旧值 `16` | `0c985a9f` 删除固定深度上限。缺省与 `-1` 都解析为不限，父仓库入口未重新设置 |

片段数上限 `max_fragments` 在当前代码中也已缺省不限，见 `isla/isla-lib/src/config/path_merge.rs:85`。在本区域的直接入口未找到额外注入的 `finite_domain_max`、`rlimit`、`bool_proof_rlimit`、`max_forks_per_path`、`max_backjumps_per_loop`、`max_path_depth`、`max_fork_pct_*` 或 `merge_policy=off/adaptive`。`case_quota` 已确认能经 Make 的 workaround 间接载入。

## Scheduler 停机策略

这些默认策略会影响一个运行或一批 clause 能否做完。它们没有向 isarch 注入 fork 或深度上限。

| 文件:行号 | 名称或键 | 当前值和缺省状态 | 影响 | 去除方案 |
|---|---|---|---|---|
| `scheduler/native/worker.py:158`、`:749`、`scheduler/native/local.py:67` | `log_stall_seconds` | `1800` 秒。直接任务或启用 scope 监控的任务采用此缺省 | 日志曾有输出、之后静默超过 30 分钟时，可终止仍在计算的任务，并通知主控停批 | 缺省改为 `0`，保留停写时长和告警。需要停写终止的运行显式启用 |
| `scheduler/scripts/run_remote.py:54`、`:119`、`:368`、`scheduler/native/stop_policy.py:33` | 遇到单任务错误或超时停批 | `--continue-on-timeout` 和 `--continue-on-error` 缺省均关 | 单项错误、未完成统计或外限可让其他 clause 停止或无法派发。继续选项只影响批次，单项失败仍可记录 | 完整 DAG 批次复用已有继续选项，让已确认的单项失败和外限只影响该项。保留基础设施状态不明时的停止和失败记录 |
| `scheduler/native/worker.py:156`、`scheduler/native/controller.py:37`、`:416` | 磁盘空闲低水位 | `10 GiB`。worker 和 controller 均有检查 | 可在实际写入失败前取消当前任务或全批，留下不完整产物 | 对本次要求的不限探索运行改为告警。实际写入故障仍作为基础设施错误处理 |
| `scheduler/native/controller.py:41`、`:416`、`scheduler/scripts/run_remote.py:240` | 节点缓存和输出合计上限 | `150 GiB`。直接入口启用存储监控 | 正常增长的缓存和输出也能触发全批停止 | 对不限探索运行改为告警，避免共用节点上的其他批次被连带改变 |

原生 scheduler 的传参链路已核对。`scheduler/integration/solve.mk:4` 和 `scheduler/integration/make_shell.py:72` 接管原 Make recipe 的 shell，`scheduler/scripts/run_remote.py:29` 在直接模式增加外层 `timeout`，`scheduler/native/commands.py:59` 包装通用任务，`scheduler/native/inputs.py:91` 和 `scheduler/native/worker.py:650` 处理路径、加载器和资源 scope。`scheduler/native/queue.py:105` 会复制已有命令模板，因此旧模板中的限制仍会传给新条目。`scheduler/native/inputs.py:142` 会打包 workaround TOML，文件被打包本身不会启用其配置。

## 外层硬限制和诊断

| 文件:行号 | 名称或键 | 当前值和缺省状态 | 影响与处理 |
|---|---|---|---|
| `difftest-xiangshan/smoke/isarch-fuzz/run.py:50`、`:53` | 进程外限和 isarch `--timeout` | `360s`，TERM 后 `3s`；逐路径 `60s`。默认启用 | 保留。分别约束进程墙钟时间和单路径活跃时间 |
| `isla/scripts/run.mk:211`、`:232` | `OUTER_TIMEOUT`、`SOLVE_TIMEOUT` | `60m`、`55m`，TERM 后 `10s`。默认启用 | 保留。scheduler 的 Make 接入沿用 recipe |
| `scheduler/scripts/run_remote.py:29`、`:111`、`scheduler/scripts/sched_ctl.py:401`、`scheduler/native/commands.py:65`、`scheduler/native/live.py:125` | scheduler 外限 | `120m`，TERM 后 `30s`。队列项可覆盖，热更新缺省无覆盖 | 保留。外限只作用于启动后的任务 |
| `scheduler/nodes.conf:58`、`:78`、`scheduler/native/worker.py:147`、`:180` | RSS、`MemoryMax`、`MemorySwapMax` | RSS 缺省 `32 GiB`。4090 和 preston 显式启用 `32 GiB` scope，禁用 scope 交换空间；本机缺省无 scope，直接任务仍受 RSS 检查 | 保留。超限约束单任务内存 |
| `scheduler/nodes.conf:5`、`:18`、`scheduler/native/controller.py:723`、`scheduler/native/worker.py:723` | worker 租约和失联宽限 | 基础租约 `60s`，默认启用恢复时请求采用 `180s` 宽限 | 保留。处理主控失联和任务归属 |
| `difftest-xiangshan/paging_fuzz.py:521`、`paging_replay.py:685`、`pipeline.py:1223`、`rerun_shard.py:55` | 历史 judge 和 emu 外限 | judge `895s`，旧回放 `600s`，pipeline `120s`，分片重跑 `30s` | 保留。仅在各自历史入口运行时有效 |
| `scheduler/native/worker.py:41` | 日志解析缓冲和错误保留 | 未完整行保留 `65536` 字节、最近 `20` 条错误、每条最多 `1000` 字符、每类只留最新快照 | 诊断，不动。极长日志行可能影响主控识别错误，不能用裁剪后的日志证明探索完整 |
| `scheduler/native/worker.py:755`、`:778` | 远端日志回传 | 运行中每块最多 `4096` 字节，无摘要模式累计 `1 MiB`，结束回传 `64 KiB` 尾部和状态前缀 | 诊断，不动。远端工作目录中的结果不按这些回传阈值截断 |
| `scheduler/native/worker.py:73`、`:782` | 结果摘要和监督器退出证据读取 | JSON 摘要前缀 `64 KiB`，退出证据最大 `1 MiB` | 证据限制，不动。超长证据可使退出无法确认并触发停批，不能当作普通的日志省略 |
| `scheduler/nodes.conf:37`、`scheduler/scripts/job_runner.py:90` | 旧 Condor 回传 | 摘要合计 `1 MiB`、每份日志尾 `64 KiB` | 诊断，不动。约束返回包 |
| `scheduler/native/worker.py:148` | `min_available_memory_bytes`、`stop_on_oom` | 内存底线缺省 `0`，全机 OOM 监控缺省未启用 | 配置后仅采集节点内存和全机 OOM 指标。诊断，不动 |

## 入口边界与复核方法

- 原生 smoke 用固定的 Sv39 `STORE` 前态和已有 corpus。`run.py:54` 至 `:62`、`isa.toml:70`、`:82`、`:100`、`:208`、`:302` 的输入域定义了该 smoke 覆盖的行为。固定 SATP、对齐、PMP 和排除内存区时，产物不能代表全符号 DAG。`--fuzz-budget 20` 在路径探索之后限制变异体数量，`--fuzz-control-percent 0` 和 `--fuzz-feedback none` 指定变异策略，`--fuzz-batch-size 20` 控制批量。保留 smoke 的 20 例验收。`export.toml:13` 的 `sample_stride=1` 不跳样，`:14` 的 16 线程控制并发。
- 根 `Makefile` 只有镜像、依赖和 IR 构建规则。`difftest-xiangshan/run.sh:7` 至 `:12` 消费已有 Isla JSON。历史 `pipeline.py` 的 `--count` 缺省 `0` 表示全量，`--sample-mode` 缺省 `all`。`paging_fuzz.py:474`、`:495` 和 `replay_symbolic_prestate.py:150` 读取既存 judge 命令模板，保留模板里已有的限制参数，脚本未补默认 fork 或深度值。
- 父仓库当前没有 `configs/` 或 `tools/fuzz/`。`AGENTS.md:20` 引用了历史脚本。Isla 子模块仍有两个调用引用，分别是 `isla/src/isarch/fuzz/feedback.rs:113` 的 `tools/fuzz/value_features.py` 和 `isla/src/isarch/fuzz/options.rs:105` 的 `tools/fuzz/paging_worker.py`。只核对引用，未审计备份脚本的实现。
- scheduler 的 Make 环境白名单可转发调用方设定的 `ISLA_RISCV_MODEL_TIMEOUT_MS`，见 `scheduler/native/common.py:12`。直接入口先清理继承的 `ISLA_*`，见 `scheduler/scripts/run_remote.py:327`。Isla 自己仍缺省给终值具体化查询 `30000ms`，在支持中断的构建下可使路径退出 gen。这是需要与求解器区域联动的默认值，未计作父仓库的参数注入。见 `isla/src/isarch/exec.rs:917`。
- 在父仓库 `be74d42029cb`、Isla `f983744c0cee`、Sail-RISC-V `d877550e7d39` 上，用 `rg` 和 `git grep` 检索 `isarch`、`--max-*`、`timeout`、`execution_limits`、`branch_limit`、`on_limit_reached`、`quota`、`budget`、`cap`、`stride`、`rlimit`、`merge_policy`、`workaround`、`argv` 和 `ISLA_*`。再跟读 Make recipe、TOML 解析器、scheduler 启动链和限制调用点。用 `git ls-files`、`git diff`、`git show beef846f` 和 `git -C isla show 0c985a9f` 核对当前文件与历史。`scheduler/nodes.conf` 的工作区改动只涉及两个节点的优先级。审计范围排除了运行快照、冻结证据和下游 checkout。

## 建议的改动清单

1. 删除 `campaign.toml:3`、`:8`、`:17` 与 `export.toml:3`、`:16`、`:25` 所指的截断动作和区域表。保留合并开关。`branch_limit` 要求填 `max_forks_per_branch`，应删整条规则。
2. 将 `export.toml:11` 的 `class_cap=1` 明确限定为初始 corpus 配方。先在通用枚举实现中支持缺省不限，再删 `export.toml:12` 的百万上限。当前仅删该行会把上限降到 65536。
3. 去掉 `run.py:51` 和 `isla/scripts/run.mk:204` 的缺省单次 Z3 操作时限。同步调整 `isla/isla-lib/src/smt/z3_timeout.rs:219` 的 60 秒回落值，以及 `isla/src/isarch/exec.rs:924` 独立的终值具体化查询上限。保留显式求解时限和已有进程、逐路径、RSS、scope 保护。
4. 处理 `isla/scripts/run.mk:110` 至 `:195` 的目标专属绑定。默认使用已清掉探索限制的配置。仍需保留的合并设置继续传入，旧限制配置由调用方显式加载。更新 `scheduler/README.md:25` 和 `scheduler/MAKE_INTEGRATION_PLAN.md:42` 的求解时限示例。
5. 将 `scheduler/native/worker.py:158` 的停写终止缺省改为关闭。完整 DAG 批次用现有继续选项隔离单项失败；这里只调整批次停止范围。将 `scheduler/native/worker.py:156` 与 `scheduler/native/controller.py:37` 的预防性磁盘阈值在不限探索运行中设为告警，实际 I/O 故障仍按基础设施故障处理。
