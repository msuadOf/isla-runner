# L14 按控制值拆分递归与真实译址复验

**SD 首片前两笔 PTE 恢复到 15.72／21.98 秒，期间分支可行性 SMT 查询为 0。** SD 长档中，`n=1` 的写侧 PMP 用时 18.27 秒，`n=2` 的首段写侧 PMP 用时 24.93 秒，后者完成写入并进入第二段。第二段写侧 PMP 和整组 `@298` 汇合在限时内未观测到。LOAD 首片首段用时 363.02 秒，单片到达 `@277`，整组到限时仍在处理 `n=2` 首段。两场观测到的段内次数与页表自调用层级均为具体值。 [站点摘要](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/site-verification.json)

## 短档对照

时刻以各进程第一条计时探针为零点。各场使用 `public-4090server`、`-T 32`，程序限时 300 秒、调度外限 330 秒。SD 为 `0x0020b023`，使用冻结 `scenario.toml` 和 `rv64d.ir`（来源 SHA-256 记录 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`）。构建使用 Rust 1.93.1 和 Z3 `d6c9b4fbb`。 [队列与实测](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/queue-sd300-r2.json) · [版本](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/toolchain.txt)

| Isla 版本或试跑 | 首片到 `@72`（秒） | 第 1 笔 PTE（秒） | 第 2 笔 PTE（秒） | 首笔前的分支可行性 SMT 查询 |
| --- | ---: | ---: | ---: | ---: |
| 历史快版 `f5e11553` | 7.89 | 10.67 | 17.35 | 0 |
| 历史对照 `5a800d56` | 11.73 | 79.96 | 282.06 | 9 |
| 本次中间版，仅识别位向量递减和列表缩短 | 12.88 | 16.89 | 212.91 | 0 |
| `9287f43d` | 12.72 | 15.72 | 21.98 | 0 |

中间版清除了首笔前 `matching_pma_bits_range` 的 9 次查询。首笔到第二笔之间依然有 9 次分支可行性 SMT 查询，共 186.90 秒，集中在 `currentlyEnabled` 与 `pt_walk`。最终版覆盖枚举分派和正整数递减后，前两笔之间也没有这类查询。第二笔比历史快版多 4.63 秒，恢复到约 20 秒的量级。两次短档都在取得前两笔数据后主动取消，调度记录分别保留 `cancelled=true`、退出 143 和 `errors=[]`。 [历史](result-loop-split-slowdown.md) · [中间版执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/sd300-before-enum-and-integer.jsonl) · [最终版执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-query-sd300-r2.jsonl) · [收尾](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/sd300-r2-scheduler.jsonl)

## SD 长档与 LOAD

两场仍在 `public-4090server` 上用 `-T 32`，共享节点上的负载可能影响计时。SD 程序／调度限时为 1200／1260 秒，实跑 1202.86 秒。LOAD 使用冻结 `scenario-B-retry.toml` 和 `0x0000b103`，程序／调度限时为 600／630 秒，实跑 601.75 秒。两场均由程序限时退出 124，调度器确认收尾，执行错误计数均为 0。 [SD 队列](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/queue-sd1200.json) · [LOAD 队列](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/queue-load600.json) · [调度终态](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/real-scheduler.jsonl)

写侧 PMP 计时取翻译调用中的 `translateDataAddr@35 → phys_access_check → pmpCheck`，实际发生在 `vmem_write_addr@106` 取得译址结果之前。下表的站点和写入时刻均以探针零点计。

| SD 分片与段 | 到 `@72` | 写侧 PMP 起止／耗时 | 到 `@106` | 实际 `Store` | 到 `@231` | 后续 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `n=1` 首段 | 11.415 | 284.164–302.438／18.273 秒 | 308.061 | 374.581，RAM 版本 92759 | 376.050 | 376.445 到单片出口 `@298`，首段总用时 365.030 秒 |
| `n=2` 首段 | 376.447 | 939.368–964.299／24.931 秒 | 977.712 | 1076.103，RAM 版本 190556 | 1078.534 | 1078.715 经过 `@292 → @72`，进入第二段 |
| `n=2` 第二段 | 1078.715 | 程序到限前未到 | 未到 | 未到 | 未到 | 1137.853 完成首笔 PTE 读取，读取版本与段入口均为 190557 |

`n=2` 第 2 段用的是首段 `@231` 携带的 RAM 版本 190557，首段实际写入记录为 190556。这次记录支持跨回边传递 `@231` 的 RAM 状态。后续段写侧 PMP 与首段的比值、`n=4/8` 的推进和四片共同 `@298` 汇合仍无实测。 [SD 逐段](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/sd1200-summary.json) · [SD 出口与自调用记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/site-verification.json)

短档恢复的是前两笔 PTE。SD 长档首片仍用了 365.03 秒走完整段。页表层级首次进入时是翻译模式对应的带守卫值，真正自调用前分出具体层级。首片在不同层级的推演片上共做了 10 笔 PTE 读取，旧快版首片记录 5 笔。SD 长档前两笔仍为 14.69／21.33 秒，实际分支可行性查询为 0。 [旧快版长档](result-loop-split-long.md#sd-首档实测) · [SD 执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-query-sd1200.jsonl)

LOAD 首片在 11.818 秒到 `@115`，前两笔 PTE 在 14.92／21.43 秒，读侧访问检查中的 PMP 用时 21.22 秒。374.837 秒抵达单片出口 `@277`，首段用时 363.02 秒。之后 `n=2` 片开始，末笔已记录的 PTE 在 574.20 秒，整组 `@277` 汇合到限待验证。 [LOAD 逐段](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/load600-summary.json) · [LOAD 执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-query-load600.jsonl)

## 实现

- IR 分析找出支配所有自调用的基例，证明基例一侧到不了自调用，且递归实参会缩短列表、将非零位向量减一，或将正整数减一。整数规则核对用于比较和递减的展宽与回窄。枚举分析识别未被改写的分派形参，运行时检查该枚举值在当前调用栈上是否已访问。 [IR 分析](../../.worktree/isla-loop-split-20261128/isla-lib/src/ir/regions/loop_control.rs#L509)
- 普通 `Call` 执行前复用现有入口、候选域和片段交付。递归调用的实参先按守卫内的有限上界拆片。对只由位宽给出完整域的倒数参数，按位逐步拆片，避免预先生成所有取值。汇合沿用原调用续点和出口认证。 [候选表示](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L162) · [调用入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L421)
- 延后区域里，具体递减控制量和调用栈上首次出现的具体枚举值继续延后分支查询。无法证明、仍无法拆片的控制量沿原检查和普通分叉路径推进，详细诊断记为 R9。未知递归形状和重访枚举值也走这条路径。 [查询判断](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L366) · [分支可行性](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L311) · [区域入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L765)

## 回归与交付

- 新增 Rust 对照。二位具体倒数值控制递归，函数体仍有符号条件。基点在该位置发起两次实际 SMT 分支查询。候选的递归及两种平铺配置下该位置均为 0。 [测试](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/tests/region_any_depth_tests.rs#L484) · [红](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/red.log) · [绿](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/lib.log)
- L14 的 12 格均通过并保持四种输入的逐输入返回值和写事件。B64、B129 的缺省和长跑配置在递归、平铺模式下都记录到具体的二位自调用实参。首次外部调用仍保留符号输入，拆片观测可包含按出口约束认证的推演候选。 [L14 矩阵](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-matrix.json) · [实参观测](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-recursive-args.json)
- 从上层运行 `make -C isla test-path-merge`，1,260 格的状态、错误和形状逐格一致，合计 1,240 PASS、8 XFAIL、12 TODO。 [全矩阵对照](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/matrix-comparison.json)
- `cargo test --locked -p isla-lib` 跳过 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，库单测 1,544 项通过、27 忽略、1 跳过，52 项集成测试和 3 项文档测试通过。`python3 -m unittest discover -s test/path-merge` 22 项通过。`cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。 [Rust](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/lib.log) · [Python](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/python.log)

私有 Isla 分支 `perf/loop-split-20261128` 的提交为 `9287f43d 修复：按有限控制值拆分延后区域中的递归调用`。真实性能复测使用同一提交的构建副本，沿用原探针，按新拆片表示调整取值日志并补记 `pt_walk` 入口层级。 [原探针](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/probe.patch) · [构建副本的探针适配](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/adapt-probe.py)
