# 整组出口的义务认证与可行性复验

**SD 和 LOAD 的出口义务认证分别从 1134.97、1026.44 秒降到 487.68、613.02 秒，均证得 `Unsat`。两项均未观察到整组交付。** 旧模型未能证明正常出口可达，两项均在一次原生可行性查询连续 30 分钟无进展后按简报停测。SD 写出的 DAG 标为 `partial`，LOAD 未写出 DAG 清单。两次运行均早于 7200 秒上限结束；能否在剩余时间内交付仍未知。 [SD 终态][sdrun] · [LOAD 终态][ldrun]

| 停测与交付 | SD（4090） | LOAD（本机） |
| --- | ---: | ---: |
| 候选可行性检查，从入口到中断返回 | 1804.89 秒 | 1806.47 秒 |
| 其中原生调用，从进入到中断返回 | 1803.18 秒 | 1804.12 秒 |
| `ls_region_delivery` / 交付后到程序结束 | 未出现 / 无可计时区间 | 未出现 / 无可计时区间 |
| 包装器总墙钟 / isarch 退出码 | 6038.07 秒 / 124 | 5026.34 秒 / −9 |
| 错误及未完成路径 | 错误 0，未完成 1 | 停止日志记未完成 1；缺最终错误汇总 |
| DAG | `manifest.json` 为 `partial` | 归档中仅有阶段日志 |

两项可行性检查均在停止信号后返回 `ProgramStopped`。SD 正常写出停止摘要，SMT 超时和路径执行超时均为 0。LOAD 在 12 秒收尾宽限后被结束。两项日志均未发现 panic，scheduler 包装器均已结束。 [SD 摘要](../../output/exit-fix23-20261129/sd/evidence/output/rv64_zSTORE.json) · [SD 清单](../../output/exit-fix23-20261129/sd/evidence/cache/STORE/manifest.json) · [LOAD 收尾日志](../../output/exit-fix23-20261129/load/evidence/tail.txt)


## 冻结 SD 与 LOAD

| 测量项 | SD（4090） | LOAD（本机） |
| --- | ---: | ---: |
| 登记请求 → 实际出口义务 | 2482 → 1480 | 2523 → 1449 |
| 局部已证，省去登记 | 1002（40.4%） | 1074（42.6%） |
| 取根和构造原生析取（秒） | 0.000602 | 0.000912 |
| 顶层化简（秒） | 1.693 | 1.372 |
| 认证的原生查询（秒，各 1 次） | 452.155 | 589.368 |
| 切片 / 重放（秒） | 3.121 / 28.038 | 2.481 / 17.061 |
| 整组义务认证（秒） | 487.680，`Unsat` | 613.015，`Unsat` |
| 候选出口旧模型数 / 尝试次数 | 4 / 8 | 4 / 8 |
| 用同一模型验证全部前提（秒） | 1.338，未命中 | 1.330，未命中 |
| 候选出口原生调用次数 / 假设数 | 1 / 3861 | 1 / 3901 |

取根时间包括读取绑定和构造析取。化简时间从目标构造完成计到公共查询入口完成顶层化简。原生时间直接取 C API 进出标记。两个 verifier 均保留了本次所需的全部输入事实，`omitted_input_facts=0`。窗口、查询返回值和交付事件可在原始探针记录中复核。 [SD 数据][sddata] · [LOAD 数据][lddata] · [SD 原始日志][sdlog] · [LOAD 原始日志][ldlog]

旧探针逐项首次取值耗时为 984.14 / 689.07 秒。本次连同顶层化简在内只用 1.69 / 1.37 秒，约降至原来的 1/581、1/502。与旧两小时长跑的整段义务认证（1134.97 / 1026.44 秒）相比，本次分别省 647.29 / 413.42 秒，约快 2.33 / 1.67 倍。与同节点的旧定点复测相比，LOAD 从 1591.72 秒降至 613.02 秒，SD 的旧定点复测在认证原生查询等待 1800 秒后停止。两项改动同时启用，墙钟差包含公式变化、版本差异和共享节点负载波动。被局部证明消去的条目，在旧探针中累计消耗 401.75 / 292.92 秒首次取值；这部分与整批化简的收益重叠。 [旧探针](result-exit-cert21.md) · [旧两小时长跑](result-join-2h13.md)

`sys/mem.sail:184` 在两条指令上各出现 957 次，局部证明各消去 435 条。与原记录逐项对照，原先经长前缀化简为 `false` 的 783 条中，本次提前消去 348 条。另有 87 条原先留下了符号表达式，本次也证明了矛盾。对照按实际登记次序、源码文件、行和列检查，SD 的 2482 项、LOAD 的 2523 项全部对齐。 [逐项统计程序][analysis] · [旧逐项数据][oldsd]

## 实现与验证

- **认证。** 独立 verifier 从本次重放的绑定表读出每个反例根，依原次序构造一个原生析取。公共查询入口只对这个目标做一次顶层化简。原表达式继续用于依赖切片、诊断和超时转储。切片省略输入事实且返回 `Sat` 时，完整重放重新取自己绑定表中的根，再查询一次。见 `isla-lib/src/smt/deferred_assertions.rs:535、628` 和 `isla-lib/src/smt.rs:4181`。
- **单片见证。** 在 `executor/region_engine.rs:166`，单片关闭时调用 `check_sat_for_arm`。延迟模式在 `smt/dedup.rs:103` 直接返回 `None`，允许该帧带守卫交给父区域；可行性在最外层关闭延迟作用域后才检查（`executor/region_merge.rs:2801、2849`）。本次 SD 的首片在 61.21 秒到达 `@298`，LOAD 的首片在 61.70 秒到达 `@277`，两项探针均记录 `deferred=true, stashed=false`。因此没有这次单片出口检查产生的模型可供保存。按简报保留原模型池和完整查询，不为生成模型另发查询。这一项没有实现提交。
- **登记。** `isla-lib/src/smt/deferred_assertions.rs:375` 在拼历史前缀前，先检查当前绑定是否已给出所需字面量，或活动守卫是否直接保证等式、选中给定标签的 ITE 臂。守卫须与入臂时冻结的 AST 一致，换绑后的标签按当前绑定重新比较。证明成功仍向正常执行断言原条件；其余义务继续登记。此结构检查不调用求解器。
- **红绿测试。** 16 个义务共享 160 个布尔输入构成的前提。旧版原生化简 17 次，候选 1 次；再加入可达反例后，整批与逐项认证都得到 `Sat`。标签测试在旧版观察到多登记 1 项，修复后确认证明成功的原条件仍进入事务事件，标签换绑后保留义务。测试在 `smt/deferred_assertions/tests.rs:578` 和 `smt/query_tests.rs:845`。另有省略矛盾输入事实后完整复核的既有回归。 [红测][red] · [标签红测][redlocal] · [库测试][lib]

## 交付版本与回归

冻结实验使用简报指定基点 `bf1a85fa` 加两个功能提交 `4738a816`、`7e0745ff`，探针独立于交付分支。SD 编码 `0x0020b023`，LOAD 编码 `0x0000b103`。沿用旧长跑相应的 IR、TOML 和 Z3 5.4.0 运行库，`-T 32`，程序限时 7200 秒，调度外限 7260 秒。4090 预检通过后跑 SD，本机并行跑 LOAD。探针沿用旧实验的单调时钟和原生 API 边界；整理后的探针模块和日志前缀采用功能名，实测日志保留当时的标记。 [调度命令][batch] · [预检][preflight] · [探针差异][probe] · [两项运行的终态][jobs]

私有分支 `perf/exit-fix23-20261129` 已变基到交付时的 isarch `79d97c83`。两个功能提交分别为 `9e51fa1d perf(smt): 出口义务认证整批化简反例析取` 和 `fc9ebfbe perf(smt): 用冻结守卫证明出口标签义务并保留正常断言`。上游更新期间继续使用已冻结的实验二进制；上述墙钟对应 `7e0745ff`，下列回归对应交付头 `fc9ebfbe`。已按 GIT.md 末节核对两个提交的说明及全部新增行。

| 交付版本验收 | 结果 |
| --- | --- |
| 从上层运行 `make -C isla test-path-merge` | 返回 0。1308 格中 1296 格 PASS，12 格为既有 TODO。对照指定基点的结果，1308 格逐格一致，正向与反向原生查询计数差异均为 0。比对只统一源码位置的工作树绝对路径前缀，保留文件名和行号。[矩阵][matrix] · [逐格比对][compare] |
| `cargo test --locked --offline -p isla-lib -- --skip i128_to_i64` | 返回 0。库单测 1581 通过、27 忽略、3 筛除；集成测试和文档测试也通过。[日志][lib] |
| `python3 -m unittest discover -s test/path-merge` | 22 项通过。[日志][python] |
| `cargo fmt --all` | 已运行。交付版本 `cargo fmt --all --check` 和 `git diff --check` 通过。 |

首轮冻结版本矩阵有 13 格受外限影响，涉及一次 Sail 编译和一次 property 执行；原参数定向重跑后逐格一致。交付版本从头跑完全矩阵，一次通过。 [首轮日志][initial] · [定向复验][retry] · [冻结版合并比对][combined]

[red]: ../../output/exit-fix23-20261129/red.log
[redlocal]: ../../output/exit-fix23-20261129/red-local.log
[lib]: ../../output/exit-fix23-20261129/lib-delivery.log
[python]: ../../output/exit-fix23-20261129/python-delivery.log
[matrix]: ../../output/exit-fix23-20261129/matrix-delivery/scenarios.md
[compare]: ../../output/exit-fix23-20261129/matrix-delivery-comparison.json
[analysis]: ../../output/exit-fix23-20261129/analyze_run.py
[oldsd]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/obligations.csv
[initial]: ../../output/exit-fix23-20261129/matrix.log
[retry]: ../../output/exit-fix23-20261129/matrix-retry.log
[combined]: ../../output/exit-fix23-20261129/matrix-with-retry-comparison.json
[batch]: ../../output/exit-fix23-20261129/batch.json
[preflight]: ../../output/exit-fix23-20261129/scheduler/preflight.json
[jobs]: ../../output/exit-fix23-20261129/scheduler/queue-status.json
[probe]: ../../output/exit-fix23-20261129/probe.patch
[sddata]: ../../output/exit-fix23-20261129/sd/evidence/analysis.json
[lddata]: ../../output/exit-fix23-20261129/load/evidence/analysis.json
[sdlog]: ../../output/exit-fix23-20261129/sd/evidence/probe.log
[ldlog]: ../../output/exit-fix23-20261129/load/evidence/probe.log
[sdrun]: ../../output/exit-fix23-20261129/sd/evidence/run.json
[ldrun]: ../../output/exit-fix23-20261129/load/evidence/run.json
