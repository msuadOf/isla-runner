# 布尔反证先检查活动守卫

冻结 SD／LOAD 的 `n=4` 第四段旧缓冲断言访问分别从 **136,347 降至 53,185**、从 **137,616 降至 53,680**，均下降 **61.0%**。第四段墙钟分别为 **61.62 秒（共享首段的 2.49 倍）**、**58.69 秒（2.34 倍）**。本次同基线对照的第四段分别多用 2.60 和 1.78 秒。两个输入的 10 个译址窗共核对 **12,112 个候选**，枚举次序及排除、幸存结论逐项一致。 [逐窗数据][perf]

## 实现

- 批量布尔反证先判断目标、候选赋值与固定选择，再投影活动守卫的原式和原生 AST。活动守卫可以提前排除候选。普通断言仍从新到旧检查，幸存候选仍按普通断言、活动守卫、绑定的原顺序构造原始残余合取。精确值枚举和带原生求解限额的逐根路径沿用原顺序。 [反证入口][entry] · [守卫检查][guard] · [残余合取][residual]
- 提前退出要求 `structural_bool()` 返回假且结果 AST 为布尔常量 `false`。单项区间判定也可能返回假，例如零扩展字节加 2 后按有符号数比较是否小于零。原整体合取可能保留该比较，因此区间判定产生的非字面结果继续交给原合取。第三项定向测试覆盖这一取舍。 [定向测试][tests]

## 冻结输入

基线和候选均以 `07910acd` 为基点。复用 seg-account14／native-share15 的译址窗探针，并沿用 seg-scope20 的逐候选旧根计数口径。旧根指段头以前已进入事务缓冲的普通断言。联合访问数计入普通断言、活动守卫和绑定，原生重算数取子图改写缓存未命中的节点。段头前缀准备和逐候选投影分别计数，表中访问数指后者。 [基线探针][probe-base] · [候选探针][probe-candidate] · [旧根口径](result-seg-scope20.md#60-次回读到底读了什么)

| 输入与译址窗（基线 → 候选） | 墙钟（秒） | 相对共享首段 | 联合访问 | 旧根访问 | 原生重算 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SD 共享首段 | 25.42 → 24.71 | 1.00 → 1.00 | 30,625 → 11,936 | 0 → 0 | 885,354 → 579,802 |
| SD `n=4` 第 2 段 | 36.78 → 40.59 | 1.45 → 1.64 | 78,965 → 31,937 | 47,517 → 18,535 | 2,763,454 → 2,640,475 |
| SD `n=4` 第 3 段 | 46.00 → 47.65 | 1.81 → 1.93 | 123,380 → 49,262 | 91,932 → 35,860 | 4,450,064 → 3,543,662 |
| SD `n=4` 第 4 段 | 59.02 → 61.62 | 2.32 → 2.49 | 167,795 → 66,587 | 136,347 → 53,185 | 6,137,271 → 4,441,325 |
| LOAD 共享首段 | 24.76 → 25.06 | 1.00 → 1.00 | 30,625 → 11,936 | 0 → 0 | 885,480 → 579,883 |
| LOAD `n=4` 第 2 段 | 39.14 → 38.97 | 1.58 → 1.56 | 78,824 → 31,882 | 47,376 → 18,480 | 2,750,428 → 2,641,902 |
| LOAD `n=4` 第 3 段 | 52.62 → 45.38 | 2.13 → 1.81 | 123,944 → 49,482 | 92,496 → 36,080 | 4,431,581 → 3,545,719 |
| LOAD `n=4` 第 4 段 | 56.91 → 58.69 | 2.30 → 2.34 | 169,064 → 67,082 | 137,616 → 53,680 | 6,113,529 → 4,444,115 |

第四段两场的完整残余合取判定均从 109 次降至 55 次。原生重算下降 **27.6%／27.3%**，带完整残余化简的候选循环从 **19.21／18.09 秒**降为 **17.25／16.26 秒**。整窗包含构图、前缀准备及访存相关处理，墙钟以表中实测为准，计时会受本机负载波动影响。SD 各版的 RAM 符号编号有差异，各窗均读五次同一个 RAM 版本，数组更新形状一致。 [SD 基线][sd-base] · [SD 候选][sd-candidate] · [LOAD 基线][load-base] · [LOAD 候选][load-candidate]

历史同窗中，seg-account14 的 SD／LOAD 第四段为 **94.60／93.67 秒**，分别约为共享首段的 **3.18／3.15 倍**，原生重算为 **11,170,733／11,015,497**。native-share15 的候选第四段为 **79.52／75.32 秒**和 **2.82／2.76 倍**，原生重算为 **6,137,271／6,113,529**。这两次历史结果的第四段联合访问分别均为 **167,795／169,064**。本次同基线把既有优化纳入两臂，表中的基线到候选差值对应本次守卫顺序改动。 [历史分账](result-seg-account14.md#联合投影与段号) · [历史原生共享](result-native-share15.md#冻结-sdload-复验)

复用冻结 RV64D IR、SD `STORE / 0x0020b023` 和 LOAD `LOAD / 0x0000b103` 的各自 TOML。本机 `public-Super-Server`，统一 `-T 32`、程序限时 1200 秒、调度外限 1230 秒。四场均在收齐五个窗口后发 TERM，基线进程退出 124，两场候选在 8 秒收尾期后由包装器结束，scheduler 均确认退出。整条指令执行只采集到目标窗口。 [冻结 IR 来源][ir] · [SD 参数][argv] · [调度终态][scheduler]

## 回归与提交

- 红测中，守卫排除候选前访问了 129 条旧缓冲断言。绿测确认访问数为 0，反证结果相同。原先必须依靠两条守卫合取的用例先后通过，最终三项定向测试均通过。 [红测][red] · [绿测][green]
- `cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` 通过。库单测 1,585 通过、27 忽略、3 过滤，集成和文档测试通过。`cargo fmt --all`、格式检查和 `git diff --check` 通过。 [库测试][lib] · [格式][fmt]
- 从隔离工作树的上层运行 `make -C isla test-path-merge`。基线和候选的首轮分别有 17、12 格超时或因关闭合并对照超时而失败。按原 30 秒外限重跑涉及场景，补齐这 29 格。补跑额外覆盖的候选 4 格超时已在首轮通过，逐格对照采用其首轮结果。汇总结果 **1,296 PASS、12 TODO，1,308 格逐格一致**。其中 1,284 格有原生 Z3 查询计数，计数逐格相同。 [逐格对照][matrix] · [首轮基线][base-matrix] · [首轮候选][candidate-matrix] · [基线补跑][base-retry] · [候选补跑][candidate-retry]
- 生产提交为 `281eba36`，分支 `perf/guard-first29-20261130`，直接父提交为 `07910acd`。实现与测试同一提交，计数探针在独立工作树。

[entry]: ../../.worktree/isla-guard-first29-20261130/isla-lib/src/smt/finite_domain/arithmetic.rs#L779
[guard]: ../../.worktree/isla-guard-first29-20261130/isla-lib/src/smt/finite_domain/arithmetic.rs#L992
[residual]: ../../.worktree/isla-guard-first29-20261130/isla-lib/src/smt/finite_domain/arithmetic.rs#L1116
[tests]: ../../.worktree/isla-guard-first29-20261130/isla-lib/src/smt/finite_domain/arithmetic_tests.rs#L441
[perf]: ../../output/guard-first29-20261130/performance-comparison.json
[probe-base]: ../../output/guard-first29-20261130/probe-baseline.patch
[probe-candidate]: ../../output/guard-first29-20261130/probe-candidate.patch
[sd-base]: ../../output/guard-first29-20261130/base-sd-final/results/windows.jsonl
[sd-candidate]: ../../output/guard-first29-20261130/candidate-sd-final/results/windows.jsonl
[load-base]: ../../output/guard-first29-20261130/base-load-final/results/windows.jsonl
[load-candidate]: ../../output/guard-first29-20261130/candidate-load-final/results/windows.jsonl
[ir]: ../../output/seg-account14-20261129/ir-provenance.txt
[argv]: ../../output/guard-first29-20261130/candidate-sd-final/results/argv.json
[scheduler]: ../../output/guard-first29-20261130/scheduler-final.json
[red]: ../../output/guard-first29-20261130/red-retry-scheduler/clients/fb1db21d01b54bfa9d5c34306e6e61ef/console.log
[green]: ../../output/guard-first29-20261130/green-final.log
[lib]: ../../output/guard-first29-20261130/lib-final.log
[fmt]: ../../output/guard-first29-20261130/fmt-final.log
[matrix]: ../../output/guard-first29-20261130/matrix-comparison.json
[base-matrix]: ../../output/guard-first29-20261130/matrix-base-final/results.json
[candidate-matrix]: ../../output/guard-first29-20261130/matrix-candidate-final/results.json
[base-retry]: ../../output/guard-first29-20261130/matrix-base-retry/results.json
[candidate-retry]: ../../output/guard-first29-20261130/matrix-candidate-retry/results.json
