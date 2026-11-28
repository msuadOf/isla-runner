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
