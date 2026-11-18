# 第 3b 块：实现与定向测试完成，E-cfg 超时且资源增长，验收未通过

**实现已完成，但本块不能验收。** 常量剪边已同步到活跃性图；新增 6 项测试通过，区域分析相关测试 31 项通过、1 项外部 IR 测试按原标记忽略，一次 release 构建通过。真实 E-cfg LOAD 改前 50.791 秒完整结束，改后在名义 355 秒外限内未完成，最终退出 137，没有完整 DAG；运行中的一次内核高水位记录已达 **51.69 GiB**。

**按 [简报](brief-impl-3b.md) 第 5 步停止，保留失败候选与证据，不提交、不合并。** 缺少改后 DAG，旧 582 份 corpus entry 与新代表的双向 judge 无法执行，因此语义等价是**未验证**，不是发现了语义反例。全符号 LOAD／STORE 均未启动，不能交付它们的改后拒绝分布，也不能宣称消除了历史 99.01% 的拒绝。未扩大预算、重跑、调参或增加其他优化。

## 实现与验证边界

指定工作树为 `.worktree/isla-genmerge-20261114/`，HEAD `31a36d2f10ca6a52d2e380640075f35ecadc91d5`，叠加第 1、2、3a 块及其他既有 dirty 内容。进入本轮先保存状态、两份原文件与第 3a release，未触碰 T1、其他源码树、模型或 IR。

| 文件 | 本轮变化 |
| --- | --- |
| `isla-lib/src/ir/regions.rs` | 在完整异常图上计算一次常量分支事实，再对区域图与 `full_cfg` 同步调用 `retain_constant_branches`。`future_reads` 和额外出口边界继续使用 `full_cfg`，只排除已证明不可达的边 |
| `isla-lib/src/ir/regions/constant_liveness_tests.rs` | 5 项合成 IR 测试：常量 false／true／符号条件、区域内部不可达出口、未知调用与冲突常量、两种异常极性与回边、return／逃逸／入口已有槽 |
| `isla-lib/src/executor/tests/region_merge_tests.rs` | 1 项真实执行差分：缺臂局部槽只被常量 false 分支读取，两条普通路径合成一条；SMT 证明返回关系与输入覆盖一致，确认实际提交合并及删除局部槽 |

生产逻辑只增加完整图的同步剪边；不直接用过滤异常的区域图代替活跃性图。槽删除条件、未知调用的常量失效规则、return、寄存器、lets、调用者帧、取地址保留规则均未改变。没有模型名称或架构特例。区域缓存键、缓存生命周期及路径缓存 schema 均不变。

例如，区域内部有 `if false then use(local)`，且区域出口后不再使用 `local`：修正前，活跃性与额外边界重新引入这处不可达读取，导致缺臂槽合并被拒绝；修正后，合成用例实际完成合并。`if true`、符号条件、异常出口读取及回边后读取仍保持活跃。静态与合成执行测试的成功不替代下面真实配置的验收。

| 检查 | 结果与证据 |
| --- | --- |
| TDD 初始红灯 | 6 项中 2 通过、4 失败；其中 3 项准确复现死亡槽／额外边界／实际合并故障，另 1 项是异常反极性测试构造有误。[红灯][red] |
| 测试构造修正 | 将两种极性的读取都放在异常出口，避免把正常区域内部读取错当额外出口；没有据此更改生产规则。[增量审阅][review] |
| 新增定向测试 | **6 passed**，0 failed，0 ignored，0.24 秒。[命令环境][tests-command]／[结果][green] |
| 区域分析测试 | **31 passed、1 ignored**，0 failed，0.07 秒；包含上述 5 项分析测试，忽略项要求外部 IR。[结果][regions] |
| 格式与补丁 | 执行 `cargo fmt --all`，还原两份继承文件的纯格式变化；`git diff --check` 与独立补丁反向 `--check` 通过。[还原清单][fmt]／[补丁][patch] |
| release | `cargo build --release --bin isarch --features smt-thread-interrupt -j 8`，仅一次，**通过，2 分 02 秒**。[命令环境][build-command]／[日志][build] |
| 增量审阅 | 只审本轮三个文件，未发现致命正确性问题；没有审继承提交或跑全库测试。真实资源增长仍是未解决的验收问题。[记录][review] |

测试用官方 Z3 的 `RUSTFLAGS` 链接路径及既有运行库环境，详见命令记录。初红异常测试的构造错误已明确记录，不把那项失败归给生产代码。没有额外 `make solve`：本批用户指定的限定验证与异常停止规则优先。

## E-cfg LOAD 改前／改后各一次

两次均沿用第 2b 块／cache-fuzz 的 ecfg4b IR、`sv39-ecfg.toml`、`ecfg-enumeration.toml`、固定指令 `0x0000b103`、path merging、`qfaufbv`、SMT 5 秒、T32。均为 DAG-only、双格式缓存、`--merge-diagnostics summary`，不做类枚举。环境为 `ISLA_STATS=1`、`RUST_MIN_STACK=67108864`，沿用既有系统 loader／官方 Z3 运行库。本机前台串行运行，不走 scheduler。

执行配置仍保留 `class_cap=1 / path_cap=4 / sample_stride=1 / enumeration_threads=4`，但 DAG-only 不运行枚举。内部 `--timeout` 从第 2b 的 30m 收紧为本批的 355s；两次相同，未新增前态或模型约束。外层均为 `timeout --signal=TERM --kill-after=5s 355s`，实际参数见 [改前命令][before-command] 与 [改后命令][after-command]。

| 指标 | 改前：第 3a 二进制 | 改后：第 3b 二进制 |
| --- | ---: | ---: |
| 整步耗时（秒） | 50.791 | 364.426 |
| 退出码 | 0 | **137** |
| 完整 DAG | complete，schema 3 | **未取得，无 manifest** |
| 完整路径数 | 20 normal、0 模型异常 | 未知 |
| 日志已收集 normal 终态 | 20 | 2 |
| 统计口径 | 正常结束的 final | 最后完整周期 snapshot=22 |
| 普通 fork | 19 | 2 |
| 区域调用／成功／拒绝 | 347／322／25 | 61／54／2 |
| 同份统计中的在途 | 0 | 5 |
| 拒绝：incompatible_state | 15 | 0 |
| 拒绝：union_payload | 2 | 0 |
| 拒绝：state_effect | 8 | 2 |
| 直接槽根因／传播 | 11／6 | 0／0 |
| missing_arm 直接根因 | 9 | 0 |
| init_mismatch 直接根因 | 2 | 0 |
| 槽摘要键数／other／oversized | 2／0／0 | 0／0／0 |

**这不是同等完成工作量的性能比较。** 改后仍在推演，不能把 2 条已收集终态写成完整路径数，不能把少了 9 次缺臂槽诊断写成消除了全符号 99.01% 的拒绝，更不能按 19→2 的 fork 宣称加速。改前 manifest 中错误、执行超时、SMT 超时、未完成、遗漏均为 0；改后没有 manifest，这些项均未知，不能填 0。

改前 summary 仅有两个槽键：`pmaCheck@3` 的 `$3` 为 missing_arm 9 次；`pt_walk@345` 的 `$13` 为 init_mismatch／union_payload 2 次。改后没有失败槽键，不补造 top10。当前实际仍有的拒绝为真实写效应保护：`translateAddr@102 → htif_store@400`、`vmem_read_addr@4 → htif_store@400` 各 1 次；不能说它们是新出现的根因，改前已存在。没有观测到下一个新的槽不兼容类别，因为改后探索未完成。[处理后数据][comparison]

## 异常与资源增长

改后运行 355 秒时触发 TERM，留下 **23 组周期摘要和 1 组 signal 摘要**，没有正常 final。timeout 链最终返回 137，未正常收尾；与 TERM 后强制终止的表现一致。**实际 recorder 墙钟为 364.426 秒，超过 355 秒名义外限，额外 9.426 秒包含终止、调度与回收；不能写成整步小于 355 或 360 秒。** 没有为延长探索另设预算。

日志未见 panic、栈溢出或执行／SMT 错误文本；这不等于任务成功。137 也不能单独作为 OOM 证明，本轮没有内核 OOM 证据。

进程仍在运行时两次保存 `/proc`，较晚一次的 `VmHWM=54,199,256 KiB`，即 **51.69 GiB**；另一次交互观测在约 5 分 44 秒时 RSS 约 59.80 GiB。前者有结构化证据，[观测文件][memory]；后者只见本轮工具输出，不作为已保存的完整峰值。未做连续采样，也没有改前同口径峰值，不能给出内存增长倍数。未新增剖析或调整合并预算。

| 时间与整机负载 | 改前 | 改后 |
| --- | --- | --- |
| 本机开始→结束 | 14:52:56→14:53:47 | 14:57:08→15:03:12 |
| 前 load average（1／5／15 分钟） | 94.71／93.43／86.18 | 78.11／86.91／85.30 |
| 后 load average | 88.15／91.85／86.02 | 81.61／85.46／85.07 |

日期为 2026-11-14。整机负载不能用于校正出独立加速比。实测事实是改后未能在同一名义预算完成，且出现较大内存占用。**“原先的槽拒绝解除后，更大范围的推演／值表达式／事件结构带来成本”只是待定位的方向**，本轮没有函数级时间或分配剖析，不能指定某段代码为已证实瓶颈。

## 停止点与交付

| 简报后续项 | 状态 |
| --- | --- |
| 旧 582 份 corpus entry → 新 DAG 的 judge-only | **未执行：没有新 DAG** |
| 新导出代表的新旧 judge 互认 | **未执行：无新 DAG／新代表** |
| 全符号 LOAD 改后 355s 与缺臂槽分布 | **未启动：E-cfg 异常停止** |
| 全符号 STORE 改后 355s | **未启动：同上** |

第 2b 的 582／582 与 71／71 历史通过不转署第 3b 版本；第 3a 的全符号 missing_arm 99.01% 仍仅适用于其历史运行。本轮**没有通过真实场景的语义验收，也没有全符号性能结论**。

下一步应先定位 E-cfg 资源增长，并在明确方案后处理；在此之前不接纳本候选、不补跑全符号，也不更改验证凑数。候选实现、原始日志与失败现场全部保留。

本轮独立增量为 [implementation.patch][patch]，不混入继承修改。基线、构建、命令与运行证据见 [provenance.json][provenance]。辅助 Python 只记录命令和整理 Rust 结果，没有实现探索、变异、judge 或 corpus 逻辑。预备的导出／judge 命令分支未调用，不构成已执行证据。

[收尾核对][process]确认两次 recorder／timeout 及已观测 payload 均退出，无本轮遗留进程。没有提交、推送、合并或改其他源码树；状态和结果文档已同步。没有单步达到 30 分钟。

[red]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/tdd-red.log
[green]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/tests-green.log
[regions]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/tests-regions.log
[tests-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/tests-command.json
[review]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/review.md
[fmt]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/fmt-restored.json
[patch]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/implementation.patch
[build-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/build-command.json
[build]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/build-release.log
[before-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/before-ecfg/command.json
[after-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/after-ecfg/command.json
[comparison]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/run-comparison.json
[memory]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/after-ecfg/resource-observation-late.json
[provenance]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/provenance.json
[process]: ../../../../.worktree/isla-genmerge-20261114/impl-3b-evidence/final-process-check.json
