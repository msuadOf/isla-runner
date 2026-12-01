# 路径合并回归判据修正

## 结论

交付分支 `perf/tests-fix56-20261201` 已基于交付时的 `isarch` 头 `93ea3c22` 核对。全矩阵覆盖 190 个场景、2,280 格，最终为 **2,104 PASS、148 XFAIL、28 FAIL**。四个新增场景的 48 格全部通过。2,232 个既有格的判定、完成路径数、硬失败原因和能力检查结果与基线一致。28 个 FAIL 均在基线复现。52 项运行器单测通过。 [逐格对照](../../output/tests-fix56-20261201/comparison.tsv) · [汇总数据](../../output/tests-fix56-20261201/comparison.json) · [单测](../../output/tests-fix56-20261201/unittest-green.log)

## 改动

- **事件判据**。缺省按多重集合核对读、写、寄存器和带实参的抽象调用。写额外按 64 位字节地址记录小端数据序列。不同字节地址的写可以交换，同一字节地址的写需要保持数据先后。每个 `ordered_primitives` 登记单独核对该原语的实参序列。显式 `ordered_events = true` 比较完整交错。旧的 `ordered_memory_events` 字段按未知字段报错。单测覆盖不同地址调换、同址调换、重叠宽度及抽象调用的参数和次序。 [run_scenarios.py:283](../../.worktree/isla-tests-fix56-20261201/test/path-merge/run_scenarios.py#L283) · [run_scenarios.py:678](../../.worktree/isla-tests-fix56-20261201/test/path-merge/run_scenarios.py#L678) · [test_run_scenarios.py:331](../../.worktree/isla-tests-fix56-20261201/test/path-merge/test_run_scenarios.py#L331) · [README.md:57](../../.worktree/isla-tests-fix56-20261201/test/path-merge/README.md#L57)
- **守卫形状**。为简报列出的 36 个场景补 `.off.shape`，另补 33 份对应的合并形状，其中 32 份为全输入域的单组 `true`。四个新场景各自另有两份形状。两个 `join-grouping` 场景按 `x` 和 `y` 的分支组合划分。循环场景按段数、起止值、控制位及表值选择划分。位宽和值场景按 Sail 的映射或分支划分。对 `symbolic-bitwidth-abstract`，四个输入层级分别对应 0、9、18、27 位实参，关闭及开启合并均为四组。期望路径数大于 1 且缺少本模式形状时，该格在执行 property 前 FAIL。报告型的 `unbounded-symbolic-count` 继续走静态诊断。 [run_scenarios.py:1158](../../.worktree/isla-tests-fix56-20261201/test/path-merge/run_scenarios.py#L1158) · [test_run_scenarios.py:432](../../.worktree/isla-tests-fix56-20261201/test/path-merge/test_run_scenarios.py#L432) · [四组守卫](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/values/symbolic-bitwidth-abstract.shape)
- **分支公告**。property 从执行迹导出带守卫的分支公告和周期推进事件。公告事件保存目标，场景用 Sail 的 `int(64)` 类型约束首参，导出的位宽取自目标地址。逐输入规格要求 `x=1` 恰好一次公告，参数为 64 和完整的 `0x0000000000001080`，`x=0` 的列表为空。三个模式共 12 格通过。单测覆盖事件缺失、重复、守卫不符、参数不符。 [paths.rs:454](../../.worktree/isla-tests-fix56-20261201/src/property/paths.rs#L454) · [conditional-branch-announcement.sail:10](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/merge-everything/conditional-branch-announcement.sail#L10) · [test_run_scenarios.py:241](../../.worktree/isla-tests-fix56-20261201/test/path-merge/test_run_scenarios.py#L241)
- **原生 Z3 诊断**。`report_native_checks` 保留原行号和次数作为参考，差值及诊断缺失均只输出诊断。旧的 `expect_native_checks` 字段报错。两个场景的 16 个合并格在对应源码行实测均为 0 次。 [run_scenarios.py:1119](../../.worktree/isla-tests-fix56-20261201/test/path-merge/run_scenarios.py#L1119) · [test_run_scenarios.py:492](../../.worktree/isla-tests-fix56-20261201/test/path-merge/test_run_scenarios.py#L492) · [README.md:69](../../.worktree/isla-tests-fix56-20261201/test/path-merge/README.md#L69)
- **缺省配置**。六个 `incompatible/` 场景的头部注明非缺省配置。下表四个对应场景沿用原逐输入规格，要求合并模式完整域覆盖为一条路径，且 `finish` 只进入一次。关闭侧沿用按 Sail 分支划分的多条路径和续接次数。48 格全部通过，无新增能力登记。 [非缺省配置示例](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/incompatible/four-level-middle-incompatible.sail#L6) · [定向矩阵](../../output/tests-fix56-20261201/smoke/results.json)
- **能力登记**。已通过的逐格检查以 XPASS 列入运行汇总「应删除的登记」，并写入 `results.json`。有限合并能力场景保留原有格状态，已通过的检查用单独的 XPASS 条目指出，其余检查照常判定。这样能在一个 XFAIL 格内提醒删除其中已通过的登记。19 个既有场景的登记逐个核对，内容均相同。本轮实测 0 项登记需删除，单测验证了告警输出。 [run_scenarios.py:1399](../../.worktree/isla-tests-fix56-20261201/test/path-merge/run_scenarios.py#L1399) · [test_run_scenarios.py:682](../../.worktree/isla-tests-fix56-20261201/test/path-merge/test_run_scenarios.py#L682)

| 非缺省场景 | 缺省场景 | off 路径数与 `finish` 次数 | 每个合并模式的路径数与 `finish` 次数 |
| --- | --- | --- | --- |
| `four-level-middle-incompatible` | [nested-live-string-labels](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/merge-everything/nested-live-string-labels.sail#L4) | 5、5 | 1、1 |
| `no-over-merge-distinct-labels` | [three-live-string-labels](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/merge-everything/three-live-string-labels.sail#L4) | 4、4 | 1、1 |
| `sequential-top-level-product` | [sequential-live-string-labels](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/merge-everything/sequential-live-string-labels.sail#L4) | 4、4 | 1、1 |
| `two-level-inner-incompatible` | [inner-live-string-labels](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/merge-everything/inner-live-string-labels.sail#L4) | 3、3 | 1、1 |

## 判定变化清单

| 比较范围 | 最终变化 |
| --- | --- |
| 事件口径，2,232 个既有格 | 0 格改变判定 |
| 新增守卫形状，既有场景 | 0 格改变判定 |
| 缺省配置，新增场景 | 48 PASS |

首轮有两处需复验。基线 `print-concatenated-symbolic-string / B129 / default / recursive` 遇到 30 秒子命令外限，以同一执行器和旧运行器、子命令外限 90 秒重跑该配置的三个模式，得到 3 XFAIL，与候选该配置一致。候选首轮 `symbolic-bitwidth-abstract` 的 12 格因形状检查器需要输入寄存器写入记录而报错。随后用符号形参显式写入 `path_level`，保留四组守卫和原逐输入规格，同一构建复验 12 格全部 PASS。全矩阵汇总采用这两处复验结果。 [基线复验](../../output/tests-fix56-20261201/baseline-retry-print/results.json) · [输入寄存器初始化](../../.worktree/isla-tests-fix56-20261201/test/path-merge/scenarios/values/symbolic-bitwidth-abstract.sail#L32) · [形状复验](../../output/tests-fix56-20261201/candidate-retry-shape/results.json)

| 既有硬失败 | 格数 | 失败原因 |
| --- | --- | --- |
| `assertion-with-normal-join` | 12。两种位宽、两套配置、三个模式 | 正常输入被交付为失败断言 |
| `formatted-string-predicate` | 12。两种位宽、两套配置、三个模式 | `bits_str` 前缀使 `x=1` 的输出成为 `0xb2`，规格为 `0xa1` |
| `early-return-guarded-reference-format` | 4。两种位宽的 default 配置，recursive 和 flat | property 执行退出 101 |

[已知失败来源](result-effects51.md) · [全量候选结果](../../output/tests-fix56-20261201/candidate-verified.json)

## 验证与提交

- 本机 scheduler 分别以八片运行基线和候选。选本机以共享原地构建的 Sail plugin、B64、B129 和 Z3；基线与候选的执行器源码一致。候选开始前因 property 观测改动增量编译一次，两种位宽及八个候选分片共用该构建。全矩阵分片调用 `make -C <工作树> -o isla-sail -o build-path-merge-property test-path-merge`，覆盖 default、long、off、recursive、flat。property 固定 `-T 2`，每条外部命令 30 秒、每片程序外限 1,500 秒、调度外限 1,560 秒。候选调度及两次复验在 401 秒内收尾。Sail 0.20.1（`446fb477`）、Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）。 [基线调度](../../output/tests-fix56-20261201/sched-baseline-run/results.jsonl) · [构建与定向验证](../../output/tests-fix56-20261201/sched-smoke/results.jsonl) · [候选调度](../../output/tests-fix56-20261201/sched-candidate/results.jsonl)
- `python3 -m unittest discover -s test/path-merge` 通过 52 项，`cargo fmt --all --check` 和 `git diff --check isarch...HEAD` 通过。交付前执行 `git rebase isarch`，头仍为 `93ea3c22`，无冲突。变更范围为测试、场景及 property 的观测输出。提交保存在私有工作树，未 push 或 merge。
- `6acb3332` · `test(path-merge): 按逐字节写序和守卫形状核对场景`
- `67da22e3` · `test(path-merge): 固定场景形状并补齐缺省配置用例`
