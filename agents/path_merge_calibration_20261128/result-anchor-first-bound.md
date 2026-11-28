# 有限域首个上界逐值认证

## 结论

**第二版通过正确性验收，未达到 LOAD 一秒门槛及 STORE 无回退门槛。** LOAD 最慢入口从 50.818 秒变为 62.473 秒，成功根同为 33 个，6 个发布路径签名完全相同。STORE 候选成功 35 个根，基线 40 个。改动保留在私有分支 `perf/anchor-first-bound-20261128`。

- 提交 `cd9b932b` 基于 `e9cec8de`。普通前缀的首个 `Bounded` 逐值认证，使用现有模型缓存、见证池和普通假设查询，保留可满足值并返回 `Known`。不可满足前缀沿用 `Known([])`。遇到未知或超时，或处于延后查询和无 SMT 模式时，沿用原扫描和原上界。认证期间保留调用方的模型缓存和检查状态。 [有限域实现](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain.rs#L619) · [统一假设查询](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt.rs#L4136)
- 第一版反例已通过生产入口复验。`x ∈ {0,1}` 时，首锚点给出 `{4,5,12}`，认证排除 12 后返回 `Known({4,5})`，`RequireWithin(1..=8)` 接受两个候选。普通路径的单值长度得以具体化，窄化和切片可使用更精确的候选。延后模式的整数范围、相关端点和到达事实仍用原推导。 [定向测试](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/test-first-anchor.log) · [第一版报告](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/result-anchor-first-bound-v1.md)
- 原投影的补充认证检查活动比较裁掉候选后，结构见证是否覆盖全部剩余值。新认证沿用同一覆盖条件，并复用普通假设查询的完整前缀、见证验证和原生检查。 [投影补充认证](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain.rs) · [候选范围准入](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain/scalar.rs#L369)

## LOAD 600 秒

两个进程均由 scheduler 派发到 `public-Super-Server`。起跑相差 **9.94 秒**，实际重叠 **592.72 秒**。

| 指标 | 基线 | 候选 |
| --- | ---: | ---: |
| 进程墙钟（秒） | 602.65 | 626.09 |
| 退出码／状态 | 124／`partial` | 124／`partial` |
| 成功根 | 33 | 33 |
| 部分提交根 | 2 | 2 |
| 未收尾根 | 2 | 3 |
| 未完成路径／错误／panic | 3／0／0 | 3／0／0 |
| 整场 CPU 用户态＋系统态（秒） | 2941.49 | 3075.18 |
| 峰值 RSS（MiB） | 6164.4 | 6584.4 |
| 已收尾入口／其中 ≥ 1 秒 | 44／13 | 52／20 |
| 入口墙钟中位数／累计（秒） | 0.256／150.986 | 0.870／311.359 |
| 新增认证总次数／见证命中／原生检查，累计墙钟 | 0／0／0，0.000 毫秒 | 5／5／0，4.072 毫秒 |
| 发布签名个数 | 6 | 6 |

共同收尾根 **35** 个，排除进程内诊断编号后逐字段一致 **35** 个，含编号的原始结果一致 **34** 个。基线独有 **0** 个，候选独有 **0** 个。发布签名共有 **6** 个，基线独有 **0** 个，候选独有 **0** 个。 [逐根对照](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/common-roots.json) · [签名及同窗时刻](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/comparison.json)

- 基线签名 SHA-256 `d821d95602d38d920a5a4bdf69aca06018a79f20145f2b9267e3c0846b74d3ad`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/base/cache/LOAD/manifest.json)
- 候选签名 SHA-256 `d821d95602d38d920a5a4bdf69aca06018a79f20145f2b9267e3c0846b74d3ad`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/candidate/cache/LOAD/manifest.json)

各边按已收尾入口的墙钟独立排序，条目按秒／任务／符号／Sail 位置列出。带星号的入口在程序限时后返回。

| 排名 | 基线 | 候选 |
| ---: | --- | --- |
| 1 | **50.818**／278／98099／`sys/vmem_utils.sail:193` | **62.473**／275／98025／`sys/vmem_utils.sail:193` |
| 2 | **21.840**（*）／278／98099／`sys/vmem_utils.sail:193` | **61.941**／274／98045／`sys/vmem_utils.sail:193` |
| 3 | **12.918**（*）／274／98045／`sys/vmem_utils.sail:193` | **52.323**／274／98045／`sys/vmem_utils.sail:193` |
| 4 | **12.353**／278／672／`/home/baiyifan/.opam/default/bin/../share/sail/lib/concurrency_interface/read_write_v1.sail:182` | **46.107**（*）／275／98025／`sys/vmem_utils.sail:193` |
| 5 | **12.280**／278／98010／`prelude/prelude.sail:90` | **14.059**／274／608／`/home/baiyifan/.opam/default/bin/../share/sail/lib/concurrency_interface/read_write_v1.sail:182` |

[基线全部入口](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/base/entries.json) · [候选全部入口](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/candidate/entries.json) · [基线最慢五次配对](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/base-top-entries-matched.json) · [候选逐值认证](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/candidate/certifications.json)

基线与候选的最慢五次入口都处于延后查询模式。两边按排名列出各自样本，基线前五次未找到相同根、位置、符号和发生序号的候选条目。候选探索收到程序限时后，于第 622.27 秒完成探索收尾，发布后进程退出。唯一原始逐字段差异来自 `task 277` 部分提交根的进程内尝试和拒绝编号。 [候选原始日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/load600/candidate/raw.log)

## LOAD 7200 秒和逐叶样本

候选最慢入口 62.473 秒，超过一秒门槛。按简报，本轮停在短测，LOAD 7200 秒完整 DAG 和逐叶 `--check-samples` 暂无结果。

## STORE 300 秒

两个进程均由 scheduler 派发到 `public-Super-Server`。起跑相差 **30.13 秒**，实际重叠 **273.52 秒**。

| 指标 | 基线 | 候选 |
| --- | ---: | ---: |
| 进程墙钟（秒） | 303.65 | 304.40 |
| 退出码／状态 | 124／`partial` | 124／`partial` |
| 成功根 | 40 | 35 |
| 部分提交根 | 0 | 0 |
| 未收尾根 | 0 | 0 |
| 未完成路径／错误／panic | 5／0／0 | 5／0／0 |
| 整场 CPU 用户态＋系统态（秒） | 1384.12 | 1309.09 |
| 峰值 RSS（MiB） | 4875.4 | 3990.6 |
| 已收尾入口／其中 ≥ 1 秒 | 14／1 | 12／0 |
| 入口墙钟中位数／累计（秒） | 0.098／4.841 | 0.074／0.936 |
| 新增认证总次数／见证命中／原生检查，累计墙钟 | 0／0／0，0.000 毫秒 | 0／0／0，0.000 毫秒 |
| 发布签名个数 | 1 | 0 |

共同收尾根 **36** 个，排除进程内诊断编号后逐字段一致 **36** 个，含编号的原始结果一致 **36** 个。基线独有 **6** 个，候选独有 **0** 个。发布签名共有 **0** 个，基线独有 **1** 个，候选独有 **0** 个。 [逐根对照](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/common-roots.json) · [签名及同窗时刻](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/comparison.json)

- 基线签名 SHA-256 `adedcdb3cf5184c295cfe2a48a3132f57482eadd20beee2768c349a006972da4`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/base/cache/STORE/manifest.json)
- 候选签名 SHA-256 `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/candidate/cache/STORE/manifest.json)

候选成功根少 5 个，短测未达到无回退要求。两个 STORE 进程的起跑相差 30.13 秒，基线开头约 24 秒还与 LOAD 候选重叠。STORE 候选全场没有触发新增的逐值认证，短测差值无法归因到新增原生查询。 [STORE 基线日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/base/raw.log) · [STORE 候选日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/store300/candidate/raw.log)

## 本地验证

- 红测复现原扫描返回保守域，且全体可满足时仍投影 34 个锚点。绿测覆盖首锚点的不可行越界值、全体可满足时只投影一个锚点并由见证池覆盖、首个值可满足后遇到 Unknown、无 SMT 模式和前缀不可满足时的空域。 [红测](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/test-red.log) · [定向绿测](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/test-first-anchor.log)
- `cargo fmt --check`、`git diff --check`、`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`、`cargo test -p isla -- --test-threads=8` 均通过。两个包主要单测分别通过 1499 和 306 项，集成测试和文档测试通过。 [isla-lib](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/test-lib.log) · [isla](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/test-isla.log)
- 六处测试中的中间上界断言按模式更新。读长、切片上端点在普通模式得到相同候选的精确域；页表行走的正值臂只保留 9；零扩展排除关联约束禁止的宽度；相关端点切片在实际延后区域内检查上界；投影缓存计数在无 SMT 模式核对。保留了原有的结果、守卫、访存范围和查询次数断言。 [提交说明](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/commit-message.txt)
- `make -o build-isarch solve-MRET -j 8 THREADS=8` 使用无探针的发布构建，退出码 0，生成 2 个用例，错误和未完成路径均为 0。 [MRET 日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/smoke-mret.log) · [MRET 结果](../../.worktree/isla-anchor-first-bound-20261128/output/rv64_zMRET.json)

## 测量口径与遗留问题

- 两边均使用同一冻结 IR、TOML、Z3 5.4.0 和 release 构建，单进程 `-T 64`。LOAD 程序限时 600 秒、外限 690 秒，STORE 程序限时 300 秒、外限 390 秒。节点由 scheduler 派发。唯一能容纳 `-T 64` 的节点有 128 核，配置还预留 1 核并扣除外部占用。每个短测任务按 60 核预约以便同窗，执行线程数仍为 64。两边探针只记录缓存未命中的有限域入口，认证统计按每个候选的端到端墙钟累计。 [调度器结果](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/scheduler/results.jsonl) · [探针](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/add-entry-probe.py)
- 根按任务号、根位置、调用链和同键出现序号配对，逐根比较结果、失败详情和首次未判定信息。签名取发布清单中的路径签名，按数值排序后以紧凑 JSON 编码计算 SHA-256。原始数据保留实际签名和配对结果。 [汇总脚本](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v2/summarize-windows.py)
- 主要耗时入口仍在延后查询区域，第二版按要求保留这些入口的完整锚点扫描。LOAD 和 STORE 的四项 scheduler 任务均已确认退出。

## v3

**第三版通过本地回归和路径合并矩阵对照。** LOAD 最慢入口从 64.024 秒变为 66.908 秒，仍超过一秒门槛。STORE 成功根为 48／55（基线／候选），短测通过无回退验收。

第三版提交为 `a54678be`。第二版 `cd9b932b` 变基至当前 isarch 的 `a2cecf68` 后为 `143ead51`。延后模式遇到首个 `Bounded` 时，见证池覆盖全部值即可返回精确域。缺少任何值的见证时，原扫描继续计算。无 SMT 模式沿用第二版。 [有限域入口](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain.rs#L619) · [逐值认证](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt.rs#L4140)

### 前缀核对与回归

- 见证入口读取主求解器的全部断言。即时臂守卫在主求解器作用域内；`transaction_assertions` 加入延后臂守卫、臂入口断言后缀和正文缓冲断言。见证池对这些前提与 `sym = v` 的合取求值。定向测试覆盖延后的臂守卫和正文断言分别阻止陈旧见证的情况，原生检查数保持为零。 [见证入口](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/witness_shadow.rs#L568) · [事务断言](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/transaction.rs#L879)
- 红测在全见证场景投影 34 个锚点。绿测在同一场景投影 1 个锚点，返回 `Known({4,5})`。缺少 12 的见证时保留原来的 `Bounded({4,5})` 和两次锚点投影。两项测试均核对零原生检查和零延后强制查询。 [红测](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/test-red.log) · [绿测及完整前缀用例](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/test-lib.log)
- `cargo fmt --check`、`git diff --check` 和两套 `cargo test` 通过。主要单测为 `isla-lib` 1506 项、`isla` 306 项。无探针发布构建的 MRET 冒烟退出码为 0，生成 2 个用例，错误和未完成路径均为 0。 [isla-lib](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/test-lib.log) · [isla](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/test-isla.log) · [MRET](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/smoke-output/rv64_zMRET.json)
- `make -C isla test-path-merge` 在本工作树及 `a2cecf68` 源码快照运行。1,056 格的状态、正常路径数、形状差异和诊断计数逐格一致。两边均为 PASS 1,016、XFAIL 24、TODO 12、FAIL 4。Make 两边均因 H5 长跑配置在 B64／B129 的 recursive／flat 四格达到 30 秒外限而退出 2。 [基点矩阵](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/matrix-base/results.json) · [候选矩阵](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/matrix-candidate/results.json) · [逐格对照](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/matrix-comparison.json)

### LOAD 600 秒

两个进程均由 scheduler 派发到 `public-Super-Server`。起跑相差 **0.223 毫秒**，实际重叠 **603.09 秒**。

| 指标 | 基线 | 候选 |
| --- | ---: | ---: |
| 进程墙钟（秒） | 603.09 | 603.10 |
| 退出码／状态 | 124／`partial` | 124／`partial` |
| 成功根 | 33 | 33 |
| 部分提交根 | 2 | 2 |
| 未收尾根 | 3 | 3 |
| 未完成路径／错误／panic | 3／0／0 | 3／0／0 |
| 整场 CPU 用户态＋系统态（秒） | 2804.18 | 2705.80 |
| 峰值 RSS（MiB） | 6461.7 | 6781.6 |
| 已收尾入口／其中 ≥ 1 秒 | 54／23 | 55／27 |
| 入口墙钟中位数／累计（秒） | 0.821／356.742 | 0.841／409.855 |
| 新增认证总次数／见证命中／原生检查，累计墙钟 | 0／0／0，0.000 毫秒 | 41／6／0，229.324 毫秒 |
| 发布签名个数 | 6 | 6 |

共同收尾根 **35** 个，排除进程内诊断编号后逐字段一致 **35** 个，含编号的原始结果一致 **34** 个。基线独有 **0** 个，候选独有 **0** 个。发布签名共有 **6** 个，基线独有 **0** 个，候选独有 **0** 个。 [逐根对照](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/common-roots.json) · [签名及同窗时刻](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/comparison.json)

- 基线签名 SHA-256 `d821d95602d38d920a5a4bdf69aca06018a79f20145f2b9267e3c0846b74d3ad`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/base/cache/LOAD/manifest.json)
- 候选签名 SHA-256 `d821d95602d38d920a5a4bdf69aca06018a79f20145f2b9267e3c0846b74d3ad`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/candidate/cache/LOAD/manifest.json)

各边按已收尾入口的墙钟独立排序，条目按秒／任务／符号／Sail 位置列出。带星号的入口在程序限时后返回。

| 排名 | 基线 | 候选 |
| ---: | --- | --- |
| 1 | **64.024**／274／98045／`sys/vmem_utils.sail:193` | **66.908**／278／98099／`sys/vmem_utils.sail:193` |
| 2 | **57.045**／278／98099／`sys/vmem_utils.sail:193` | **65.957**／274／98045／`sys/vmem_utils.sail:193` |
| 3 | **53.654**／278／98099／`sys/vmem_utils.sail:193` | **52.462**／275／98025／`sys/vmem_utils.sail:193` |
| 4 | **47.373**／274／98045／`sys/vmem_utils.sail:193` | **51.216**／275／98025／`sys/vmem_utils.sail:193` |
| 5 | **43.307**（*）／274／98045／`sys/vmem_utils.sail:193` | **45.285**／275／98025／`sys/vmem_utils.sail:193` |

[基线全部入口](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/base/entries.json) · [候选全部入口](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/candidate/entries.json) · [基线最慢五次配对](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/base-top-entries-matched.json) · [候选逐值认证](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/candidate/certifications.json)

候选延后模式有 36 次逐值认证，见证池命中 1 次（2.8%），原生检查 0 次。普通模式有 5 次逐值认证，见证池命中 5 次（100.0%），原生检查 0 次。候选最慢五次中有 5 次处于延后模式。 [基线原始日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/base/raw.log) · [候选原始日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/load600/candidate/raw.log)

基线最慢五次按根、位置、符号和发生序号配对。完整配对 2 次，墙钟为 64.024→65.957、57.045→66.908 秒。候选在限时后返回 2 次，未配对 1 次。

### LOAD 7200 秒与逐叶样本

候选最慢入口为 66.908 秒。按一秒门槛，本轮停在短测，完整 DAG 及逐叶 `--check-samples` 暂无结果。

### STORE 300 秒

两个进程均由 scheduler 派发到 `public-Super-Server`。起跑相差 **0.002 毫秒**，实际重叠 **301.90 秒**。

| 指标 | 基线 | 候选 |
| --- | ---: | ---: |
| 进程墙钟（秒） | 302.00 | 301.90 |
| 退出码／状态 | 124／`partial` | 124／`partial` |
| 成功根 | 48 | 55 |
| 部分提交根 | 0 | 0 |
| 未收尾根 | 0 | 2 |
| 未完成路径／错误／panic | 6／0／0 | 6／0／0 |
| 整场 CPU 用户态＋系统态（秒） | 1434.17 | 1530.27 |
| 峰值 RSS（MiB） | 5270.5 | 5894.1 |
| 已收尾入口／其中 ≥ 1 秒 | 16／2 | 28／6 |
| 入口墙钟中位数／累计（秒） | 0.086／6.334 | 0.215／22.379 |
| 新增认证总次数／见证命中／原生检查，累计墙钟 | 0／0／0，0.000 毫秒 | 5／0／0，3.617 毫秒 |
| 发布签名个数 | 1 | 2 |

共同收尾根 **49** 个，排除进程内诊断编号后逐字段一致 **49** 个，含编号的原始结果一致 **46** 个。基线独有 **2** 个，候选独有 **10** 个。发布签名共有 **1** 个，基线独有 **0** 个，候选独有 **1** 个。 [逐根对照](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/common-roots.json) · [签名及同窗时刻](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/comparison.json)

- 基线签名 SHA-256 `adedcdb3cf5184c295cfe2a48a3132f57482eadd20beee2768c349a006972da4`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/base/cache/STORE/manifest.json)
- 候选签名 SHA-256 `6e9b6c24f22f2265bb23cca9f4da40ca9b9a23ba3a99579fae7338c53feacee3`。 [发布清单](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/candidate/cache/STORE/manifest.json)

候选成功根 55，基线 48，通过成功根数无回退门槛。候选延后模式有 5 次逐值认证，见证池命中 0 次（0.0%），原生检查 0 次。 [基线原始日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/base/raw.log) · [候选原始日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/store300/candidate/raw.log)

### 测量口径与遗留问题

- 两组对照使用相同的冻结 IR、TOML、Z3 5.4.0 及 release 构建，进程各用 `-T 64`，程序限时 600／300 秒，外限 690／390 秒。每对进程由同一个 scheduler 任务启动，合计预约 120 核。队列深度为 1，两组对照依次运行。节点由 scheduler 派发。 [调度器记录](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/scheduler-short/results.jsonl) · [同启入口](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/run-pair.py)
- 逐值认证的命中率按见证池成功值数除以实际尝试值数计算。表中的累计认证墙钟包含预处理、见证评估和适用的原生判定。共同根按任务号、来源、调用链及同键内的序号配对，排除进程内诊断编号后比较结果字段，包括格式化错误描述中的编号。发布路径签名以排序后紧凑 JSON 的 SHA-256 表示。 [测量探针](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/add-entry-probe.py) · [汇总实现](../../.worktree/isla-anchor-first-bound-20261128/artifacts/v3/summarize-windows.py)
- 两项同启 scheduler 任务各包含两个进程，收尾均已确认。 最大入口仍耗时超过一秒，长跑目标尚未达成。
