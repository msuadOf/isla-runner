# `pt_walk` 上界修复后 LOAD／STORE 分级探针

## 结论

LOAD 和 STORE 各跑 600 秒，父链最多都只出现 1 组 `pt_walk@167 → @220 → @236 → @535`。完成根数与旧基线相同，LOAD 为 31、STORE 为 22。两项仍分别有 7 个和 4 个长根留在 `translateAddrWithPBMT@13`，各自最长约 597 秒。两项均未生成完整 DAG。

LOAD 在两段对应约 60–300 秒、300–600 秒的诊断快照间，区域完成速率从 79.0 降到 7.6 个／秒。旧 600 秒短跑是 73.4 → 7.7 个／秒。长根数量未减，后段完成速率明显衰减，按简报停止升级，未提交 1,800 秒 LOAD。

## 与基线对照

长根定义为快照时已在途至少 60 秒的根，表中最长墙钟取对应快照。区域峰值、父链最大组数和 `active` 取该观察窗。历史整场和候选 STORE 的 300 秒截面取限时前最近的完整快照，括号内为估算时刻。短跑结束行的 RSS 取进程收尾峰值，整场截面和候选 STORE 300 秒行取窗口内的采样峰值。

| Clause／窗口 | 运行 | 完成根数及 `root_outcomes` | 长根数／最长墙钟 | `@535` 次数／完整组数最大值 | 在途区域峰值 | RSS 峰值 GiB | `active` | `PATH_ACCOUNT` 到限路径 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LOAD 600 秒 | 本轮 | 31，`success=31` | 7／596.7 s | 1／1 | 104 | 21.16 | 7 | 0 |
| LOAD 600 秒 | 旧短跑 | 31，`success=31` | 7／596.1 s | 3／3 | 125 | 21.13 | 7 | 0 |
| LOAD 600 秒 | 旧整场截面（595.6 s） | 31，`success=31` | 7／592.4 s | 4／4 | 126 | 31.09 | 7 | 0 |
| STORE 300 秒 | 本轮截面（289.8 s） | 22，`success=22` | 4／286.9 s | 1／1 | 49 | 10.14 | 4 | 0 |
| STORE 300 秒 | 旧短跑 | 22，`success=22` | 4／295.0 s | 3／3 | 56 | 10.18 | 4 | 0 |
| STORE 300 秒 | 旧整场截面（289.9 s） | 22，`success=22` | 4／286.9 s | 3／3 | 56 | 10.18 | 4 | 0 |
| STORE 600 秒 | 本轮 | 22，`success=22` | 4／596.7 s | 1／1 | 64 | 13.98 | 4 | 0 |
| STORE 600 秒 | 旧整场截面（594.6 s） | 22，`success=22` | 4／591.5 s | 4／4 | 72 | 18.78 | 4 | 0 |

例如，候选 LOAD 的 task 276 在快照 15、约 244 秒处出现 1 组 `@535`。该站点是页表的 `level > 0` 守卫。正层数也可到达该分支，祖先组数本身无法给出实际读表深度。上一轮带专用诊断的 180 秒探针直接看到零层递归臂被证伪。本轮发布二进制在对应的前 180 秒快照中同样未见该祖先组，随后最多出现 1 组。 [机制探针](result-ptwalk-bound.md)

LOAD 收尾共完成 33,739 个区域，旧 600 秒短跑为 33,756 个，旧整场 600 秒截面为 40,366 个。相对旧短跑，峰值在途区域少 21 个，RSS 峰值约多 0.03 GiB。 [短跑基线](result-pmp-loop.md) · [旧整场和长根](result-long-roots.md)

STORE 在 300 秒截面完成 17,944 个区域，旧短跑和旧整场的对应截面均为 17,968 个。600 秒时，新版完成 20,590 个，比旧整场的同窗少 3,227 个，同时峰值 RSS 由 18.78 降至 13.98 GiB。旧整场的版本和单路径预算有差异，数据只支持这两次窗口的实际差别。

## 运行和取数

- 指定发布二进制来自 Isla `ebd92a44`，父仓 `083b4b55` 固定的合入版为 `880a12f5`，二者源码差异仅在测试断言。历史对照为 Isla `75390184`。候选与四条历史日志使用同一份 `rv64d.ir`，`scenario-B-retry.toml` 内容相同。候选和旧短跑的单路径预算为 3,600 秒，旧整场为 7,200 秒。缓存格式为 `bin`。
- LOAD 和 STORE 按顺序经共享 scheduler 提交，均固定 `public-Super-Server`、`-T 64`、程序限时 600 秒、外限 720 秒、RSS 限额 64 GiB。STORE 也采用 64 GiB，便于沿用短跑资源口径。每个限额写入任务 ID 对应的条目，保留其他条目。30 分钟档未提交，未提交两小时整场。
- 取数脚本沿同一快照内的 `parent_attempt` 追链，完整组指连续出现的 `pt_walk` 四个站点。用带时钟的诊断事件与根入口时刻加其在途墙钟定位历史截面。`active` 是运行时报告的活动执行任务数，包含挂起的收集端。`PATH_ACCOUNT` 到限路径取 `timeout_final` 事件数。
- LOAD 在 602.970 秒收尾，STORE 在 602.201 秒收尾。`isarch` 均按程序限时收到 TERM，退出码为 `-15`。两项 scheduler 均确认退出，包装器退出码为 0，执行进程 PID 已退出。两项均未见执行错误、panic、OOM 或 solver drop，也未发布 manifest。本轮交付为运行验证和文档记录。

## 证据

- [本轮任务、命令和取数脚本](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/)
- [LOAD 原始诊断与运行摘要](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/) · [LOAD 窗口数据](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/metrics-load-600.json)
- [STORE 原始诊断与运行摘要](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/) · [STORE 窗口数据](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/metrics-store-600.json)
- [LOAD 退出确认](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/scheduler-result.json) · [STORE 退出确认](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/scheduler-result.json)
