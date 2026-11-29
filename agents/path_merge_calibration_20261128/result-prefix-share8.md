# 出口义务前缀共享与进度诊断增量计数

两项修复均降低了热点耗时。冻结 SD 的 `n=2`／`n=4` 第二段，**前缀共享在整窗实测分别省 43.66／85.67 秒，叠加增量计数再省 9.83／29.86 秒**。合并版 SD 后续段仍为首段的 **2.16／2.37 倍**，LOAD 为 **2.30／2.55 倍**，均超过 1.5 倍门槛。五次运行都在 600 秒内收齐三个窗口。 [计时明细][timings] · [调度终态][scheduler]

## 译址与热点墙钟

每格依次为共享首段、`n=2` 第二段、`n=4` 第二段，墙钟单位为秒。SD 从 `vmem_write_addr@94` 到 `@95`，LOAD 从 `vmem_read_addr@137` 到 `@138`。每次运行的三窗来自同一 worker 和调用帧，各窗都记录到 5 笔 RAM PTE 读取，实际 Z3 check 均为 0。 [SD 基线][sd-base] · [SD 仅前缀共享][sd-prefix] · [SD 合并版][sd-both] · [LOAD 基线][load-base] · [LOAD 合并版][load-both]

| 用例与版本 | 完整译址 | 后续段／首段 | `pmaCheck@9` | `pmpCheck@119` |
| --- | ---: | ---: | ---: | ---: |
| SD 基线 | 46.76／134.91／204.94 | 2.89／4.38 | 1.178／13.302／38.704 | 4.637／21.992／42.163 |
| SD 仅前缀共享 | 41.97／91.25／119.27 | 2.17／2.84 | 0.013／0.062／0.141 | 3.637／15.901／30.204 |
| SD 两项合并 | 37.66／81.42／89.40 | **2.16／2.37** | 0.014／0.074／0.293 | 0.010／0.012／0.011 |
| LOAD 基线 | 47.59／135.19／186.91 | 2.84／3.93 | 1.211／13.142／37.947 | 4.940／23.099／33.117 |
| LOAD 两项合并 | 35.49／81.56／90.64 | **2.30／2.55** | 0.018／0.081／0.298 | 0.008／0.011／0.012 |

第一项使 SD 的出口义务前缀耗时从 **4.55／28.47／61.93 秒**降到 **0.40／0.095／0.174 秒**。SD 的 `pmaCheck@9` 原生化简从 **600／2,690／4,742 次**降为 **0 次**。第二项的直接计时取仅前缀共享版与合并版，SD 快照耗时从 **3.86／16.94／32.43 秒**降到每窗 **0.66–0.77 毫秒**，快照次数仍为 **409／410／410**。LOAD 两项合并时，前缀分别省 **4.51／26.62／60.61 秒**，快照分别省 **5.32／24.87／36.14 秒**。这些秒数来自操作定点，整窗收益取墙钟实测。 [计时明细][timings]

### 原生化简

| 用例与版本 | 原生化简次数 | 毫秒／次 |
| --- | ---: | ---: |
| SD 基线 | 42,962／43,911／45,819 | 0.405／1.040／1.759 |
| SD 仅前缀共享 | 41,117／39,705／39,566 | 0.319／0.374／0.387 |
| SD 两项合并 | 41,117／39,705／39,566 | 0.306／0.387／0.395 |
| LOAD 基线 | 42,852／43,938／45,723 | 0.410／1.015／1.739 |
| LOAD 两项合并 | 41,007／39,822／39,573 | 0.297／0.393／0.398 |

合并版中后续段单次化简代价为首段的 1.26–1.34 倍。仍在增长的一项是求解准备中的表达式遍历，独占墙钟在 SD 为 3.86／27.67／28.94 秒，在 LOAD 为 4.06／27.34／30.54 秒。采齐目标窗口后包装器对求解程序发 TERM，五次程序退出均为 124，包装器退出均为 0，scheduler 均确认收尾。600 秒档已齐，未加跑 1200 秒。整条 SD／LOAD 的完成性未验证。 [原生化简明细][timings] · [调度终态][scheduler]

## 实现

- `132bf439` 在活动事务中为出口义务的前缀起点和每步合取保留原生布尔绑定。下一步直接引用上一锚点，再连接本条既有断言。事件仍发布原来的 `DefineConst`，互斥片过滤、活动臂守卫、出口标记和保存点恢复沿用原顺序。远端义务继续重映射 `prefix`、`bad`，出口认证继续重放原反例与依赖锥。 [前缀定义][prefix] · [实时绑定][raw] · [远端导入][import] · [出口认证][replay]
- `465f3313` 在详细进度启用时，入缓冲事件保存一个计数并更新合计，远端事件走同一追加入口。守卫包装只加守卫、`Or` 与 `Not` 的节点数，保存点回滚扣除尾部计数，死臂压缩保留 SMT 事件并同步移动其计数，发布时清空。回边按原频率读取合计。计数只用于诊断。 [追加][append] · [计数结构][counts] · [包装][guard] · [回滚][truncate] · [压缩][compact] · [快照][snapshot]

## 回归

- 红测在初始基点 `734a5699` 执行。首次读取前缀触发一次 Z3 原生化简，快照遍历两棵表达式，两项均触发预期失败。修复后的前缀测试核对原生化简次数、DAG 共享和反例重放；事务测试在追加、远端导入、守卫包装、回滚、死臂压缩和发布后把计数与全量遍历逐项比较。 [红测][red] · [前缀测试][prefix-test] · [事务测试][counts-test]
- rebase 到 `811d3cff` 后，从独立上层运行 `make -C isla test-path-merge`。通用缺省、长跑、B64、B129 共 1,296 格逐格一致，含新增 A25。两版各为 1,276 PASS、8 XFAIL、12 TODO。L9 的 12 格诊断仅有工作树绝对路径前缀差异，按相对路径比较后其余字段一致。 [基线矩阵][matrix-base] · [候选矩阵][matrix] · [逐格对照][matrix-diff] · [命令日志][matrix-log]
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 通过 1,560 项库单测、54 项集成测试和 3 项文档测试。库单测忽略 27 项、过滤 3 项。Python 路径合并单测 22 项通过。`cargo fmt --all`、格式检查与 `git diff --check` 通过。构建使用 Rust 1.93.1、Sail 0.20.1 `446fb477` 和 Z3 5.4.0 `d6c9b4fbb`。 [库日志][lib] · [Python 日志][python]

## 版本与运行选择

私有分支 `perf/prefix-share8-20261129` 位于 `.worktree/isla-prefix-share8-20261129`。正式提交依次为 `132bf439` 和 `465f3313`，基点为 `811d3cff`，正式分支 rebase 无冲突。计时探针单独承接 translate-growth7 的探针，增加 LOAD 的入口和出口标记以及快照计时。移植到探针时，前缀定义处的冲突保留了两边的代码。正式提交集中在 SMT 事务和测试，探针才涉及 `executor.rs` 和 `region_merge/loop_control.rs`。 [历史探针说明](result-translate-growth7.md#运行与证据) · [当前探针补丁][probe] · [探针提交][probe-commits]

起步时 `/tmp` 剩约 500 MB，Rust 构建改用私有的 `/var/tmp` 目录，矩阵和运行日志落在数据盘。临时构建、探针可执行文件和探针工作树已清理，保留补丁与日志。复用已有本机 scheduler 控制器，只向队列追加本任务 ID。各组统一用 `public-Super-Server`、`-T 32`、程序限时 600 秒和调度外限 630 秒。SD 沿用 `0x0020b023` 与冻结 `scenario.toml`，LOAD 沿用 `0x0000b103` 与冻结 `scenario-B-retry.toml`。同一用例的基线及候选使用同一份 IR、配置和探针。本机共享负载可能影响墙钟。 [SD 冻结来源](result-translate-growth7.md#运行与证据) · [LOAD 冻结来源](result-seg-defs5.md#rebase-后冻结-load) · [SD 实参][sd-args] · [LOAD 实参][load-args] · [探针运行脚本][probe-runner]

[prefix]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/deferred_assertions.rs#L394
[raw]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt.rs#L3629
[import]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/deferred_assertions.rs#L145
[replay]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/deferred_assertions.rs#L510
[append]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt.rs#L3945
[counts]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/transaction.rs#L19
[guard]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/transaction.rs#L1058
[truncate]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/transaction.rs#L412
[compact]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/logical_arm.rs#L228
[snapshot]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/deferred_assertions.rs#L473
[prefix-test]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/deferred_assertions/tests.rs#L128
[counts-test]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/transaction_tests.rs#L8
[red]: ../../.worktree/isla-prefix-share8-20261129/artifacts/red.log
[lib]: ../../.worktree/isla-prefix-share8-20261129/artifacts/lib.log
[python]: ../../.worktree/isla-prefix-share8-20261129/artifacts/python.log
[matrix-base]: ../../.worktree/isla-result-branch6-20261129/artifacts/matrix/results.json
[matrix]: ../../.worktree/isla-prefix-share8-20261129/artifacts/matrix/results.json
[matrix-diff]: ../../.worktree/isla-prefix-share8-20261129/artifacts/matrix-comparison.json
[matrix-log]: ../../.worktree/isla-prefix-share8-20261129/artifacts/matrix.log
[probe]: ../../.worktree/isla-prefix-share8-20261129/artifacts/probe.patch
[probe-commits]: ../../.worktree/isla-prefix-share8-20261129/artifacts/probe-commits.txt
[sd-args]: ../../.worktree/isla-prefix-share8-20261129/artifacts/sd-both-600/argv.json
[load-args]: ../../.worktree/isla-prefix-share8-20261129/artifacts/load-both-600/argv.json
[timings]: ../../.worktree/isla-prefix-share8-20261129/artifacts/timings.json
[scheduler]: ../../.worktree/isla-prefix-share8-20261129/artifacts/scheduler-final.json
[sd-base]: ../../.worktree/isla-prefix-share8-20261129/artifacts/sd-base-600/windows.jsonl
[sd-prefix]: ../../.worktree/isla-prefix-share8-20261129/artifacts/sd-prefix-600/windows.jsonl
[sd-both]: ../../.worktree/isla-prefix-share8-20261129/artifacts/sd-both-600/windows.jsonl
[load-base]: ../../.worktree/isla-prefix-share8-20261129/artifacts/load-base-600/windows.jsonl
[load-both]: ../../.worktree/isla-prefix-share8-20261129/artifacts/load-both-600/windows.jsonl
[probe-runner]: ../../.worktree/isla-prefix-share8-20261129/artifacts/run-probe.py
