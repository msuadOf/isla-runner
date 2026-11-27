# 寄存器发布后保留向量写日志

**64 槽寄存器的第二轮两次符号读从 256 个定义降到 8 个，减少 32 倍。第二对查询没有达到三分之一目标。** 在相同的固定 LD、基点 `c06bd9a4` 和本机 T64 下，交给 Z3 的不同 AST 节点从 6,115 降到 5,676，减少 7.2%。两场对照的 Z3 内部墙钟分别从 8.66 增至 14.89 秒、从 10.08 增至 14.46 秒。[短窗原始数据汇总][short]

**600 秒同窗内，STORE 成功根 51 → 58，LOAD 33 → 33。** 两项计数均未低于基点。[同窗汇总][longsum]

## 90 秒固定 LD

| 指标 | 基点 | 候选 |
| --- | ---: | ---: |
| 第二轮两次读，含范围检查的定义数 | 256 | 8 |
| 整窗所有向量读 | 258 | 10 |
| 写入／汇合／可观察出口产生的定义 | 6／22／128 | 6／22／128 |
| 整窗向量定义合计 | 414 | 166 |
| 第二对每问的不同 AST 节点 | 6,115 | 5,676 |
| 单看末条目标，未命中／命中的节点数 | 1,905／1,904 | 1,465／1,464 |
| 首测两问 Z3 墙钟，秒 | 6.513 + 2.144 | 9.133 + 5.753 |
| 复测两问 Z3 墙钟，秒 | 2.797 + 7.282 | 10.574 + 3.885 |

固定指令为 LD `0x00033383`，短窗配置使用 Sv39、S/U 权限并关闭 PMP。两版同为 task 275、`ztranslate@5`，第一对均为 UNSAT/UNSAT，第二对均为 SAT/SAT。第二轮读到的基值从 64 个不同槽变成 1 个不同槽加 1 笔写，每次按下标是否相等选择写入值。写事件仍需要 64 个可观察的槽，在这个负载生成 128 个定义。两边送给 Z3 的每问仍有 245 条断言、736 个不同的 `ite` 和 56 个 `select`。全式少 439 个不同节点，单看末条目标，两个方向各少 440 个。单次共享机计时受负载和搜索过程影响，两次均未观察到整对查询提速。[各操作的定义数][short] · [基点公式结构][astbase] · [候选公式结构][astcand]

复用了上一轮的计数探针和 Z3 C API 采集器，分别给 `c06bd9a4` 与本候选的源码副本加相同的观测点。未纳入本次指标的全程序化简计数点因基点源码已移动而省略。Z3 墙钟从 API 入口量到返回，排除导出和离线解析。AST 计数复用了已验证的枚举名消歧与按节点去重逻辑。程序及路径各限 90 秒，外限 115 秒。首测候选受磁盘停顿影响，最近一次计数刷新在约第 65 秒，进程回收耗时 146 秒。复测把运行中的临时日志放到内存盘，结束后归档到数据盘。两边在第 90.001 秒取样，最新计数距取样分别为 0.146 和 0.023 秒，向量计数与首测相同。[首测与复测][short] · [探针来源及统计口径](result-ov-second-query.md) · [短窗命令][shortcmd]

## 语义和回归

发布寄存器写事件时，在当前求解器生成普通槽，并把这批槽随当前执行值保存。后继函数按写日志读，普通读事件、向量比较及最终输出可直接使用已发布的槽。追加写入、合成新的日志、重命名符号或收窄日志里的守卫载荷时，旧的展开结果失效。错误叶仍在自己的检查点发布写入并展开后态。最终出口也处理 relaxed 寄存器的历史值。改动覆盖普通赋值、按寄存器引用写入和区域发布，沿用既有的范围检查和多笔写入顺序。[向量实现][impl] · [寄存器发布][pub] · [错误叶出口][leaf]

红测在基点的真实区域汇合后检查执行帧，准确失败在“应保留一笔带守卫的写日志”。候选在另一函数里读取同一寄存器，含读事件共新增 **2 个定义**。夹具在单独的帧和事务中对同一下标再写 11，立即读到 11，回滚后沿原帧读取。模型检查核对了端点及固定随机抽样，涵盖命中、未命中和守卫为假。独立 Z3 回放确认输入前提可满足，并证明对全部 64×64 对下标和两个守卫取值，执行结果、逐槽读和预期条件表达式逐输入相等。[测试源码][test] · [红测][red] · [最终绿测][green]

| 验证 | 结果 |
| --- | --- |
| Rust release | `isla-lib` 1,469 通过，27 忽略，按简报过滤已知的 `i128_to_i64` 一项。`isla` 库 306 通过，`isarch` 26 通过。6 组集成测试共 38 项通过。 |
| Sail 区域汇合全集 | B64、B129 各 234 项通过。两种位宽各有 3 项属于已有的 D2 TODO。仓内 I1–I7（含向量 I7）全部通过。 |
| 补充 I7、I8 | 基点没有这两个 PM 夹具，取相邻工作树冻结版，在基点和候选上运行。两种位宽、关闭／递归／平铺的路径数逐项一致。字符串 I7 均为 2／2／2，I8 均为 4／4／4。各自的 PM 期望为 2／1／1、4／2／2，递归和平铺在两版均失败。 |
| Sail property 全集 | B64、B129 各 166 通过、2 失败。`linearize_slice.unsat.sail`、`source_region_foreach_match.unsat.sail` 的四个失败组合已用本次基点二进制逐项复现，退出码均为 1。 |
| MRET、格式 | `make solve-MRET THREADS=64 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=55s` 得到 2 条用例，0 错误、0 超时、0 未完成。`cargo fmt --all -- --check` 和 `git diff --check` 通过。 |

Rust 使用 release、`--locked --offline`。Sail 全集使用同版插件，按两种位宽和关闭、递归、平铺三种模式分别计数。I8 的验收按简报核对相对基点是否退步，表中同时列出夹具自身的绝对期望。[Rust 日志][rust] · [集成测试][integration] · [验证计数][counts] · [Sail 逐场数据][valid] · [基点外部 I7／I8][extra] · [基点 property 复核][baseproperty] · [MRET 输出][mret]

## 600 秒 STORE 与 LOAD

| 600 秒窗口 | 启动根（基点→候选） | 成功根 | 部分提交根 | 拒绝根 | 在途根 |
| --- | ---: | ---: | ---: | ---: | ---: |
| STORE | 56 → 64 | 51 → 58 | 0 → 1 | 5 → 5 | 0 → 0 |
| LOAD | 37 → 37 | 33 → 33 | 2 → 2 | 0 → 0 | 2 → 2 |

STORE 基点／候选退出码为 137／124，实测进程窗口 620.5／610.1 秒。LOAD 基点／候选退出码为 137／137，实测进程窗口 620.7／620.6 秒。两项候选任务均取得 scheduler 的进程退出确认。

基点为上一轮 scheduler 用 `c06bd9a4` 运行的同窗。候选直接复用两份冻结命令的 IR、配置、环境、选项和时间预算，仅替换无探针 release 二进制。节点为本机 public-Super-Server，`-T 64`，不绑核。沿用基点的单路径 3,600 秒、程序 600 秒发 TERM、620 秒硬外限，scheduler 外限 680 秒。成功根按 `merge_root_end` 的 `success` 计数。固定窗口内的根完成数受共享机负载影响。[基点逐根结果][longbase] · [候选命令、原日志和退出记录][long] · [调度及同窗汇总][longsum]

私有分支 `perf/overlay-reg-20261126` 的实现为 `789f0760`，回归测试为 `1335a546`。两场短窗都使用同一官方 Z3 `d6c9b4fbb` 和同一份冻结 IR。框架的历史 5,501 节点来自另一产品版本及 T16，本次表格采用同基点、同 T64 实测。[冻结短窗输入来源][input] · [上一轮调查](result-ov-second-query.md)

[short]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/probe/summary.json
[shortcmd]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/probe/run-candidate/meta.json
[astbase]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/probe/metrics-repeat-base.log
[astcand]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/probe/metrics-repeat-candidate.log
[impl]: ../../../../../.worktree/isla-overlay-reg-20261126/isla-lib/src/primop_util/overlay_vector.rs#L152
[pub]: ../../../../../.worktree/isla-overlay-reg-20261126/isla-lib/src/executor/region_engine.rs#L645
[leaf]: ../../../../../.worktree/isla-overlay-reg-20261126/isla-lib/src/executor/region_merge.rs#L1167
[test]: ../../../../../.worktree/isla-overlay-reg-20261126/isla-lib/src/executor/tests/union_vector_tests.rs#L618
[red]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/red.log
[green]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/green-samples.log
[rust]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/rust.log
[integration]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/isla-integration.log
[valid]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation
[extra]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/base-extra.log
[baseproperty]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/base-property-known.log
[mret]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/mret/output/rv64_zMRET.json
[longbase]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/rebase/baseline-summary.jsonl
[long]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/long
[longsum]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/long/summary.json
[input]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt

[counts]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/validation/summary.json
