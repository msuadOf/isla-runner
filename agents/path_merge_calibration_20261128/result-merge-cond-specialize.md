# STORE 合并条件选边

SD (4,2) **未达到逐段持平判据**。最终探针补测中，写侧守卫从 **17,074** 增至 **32,022** 原生节点，写侧 PMP 从 **4.19** 增至 **16.75 秒**。第二段沿用首段的两层 RAM 版本合并。生产分支的库测试通过，全矩阵 1,056 格与基点一致。600 秒档的启动条件未满足。

## 诊断结论

第二段译址前的成功分支由**两层联合标签选择与常量的不等比较**确定。SD (4,2) 冻结任务中，`vmem_write_addr@218` 求值为符号 `45507`。成功臂守卫为 `39441 ∧ 45507`，其中 `45507` 真推出外层选择器 `45466` 为真、内层选择器 `45472` 为假，当前 RAM 版本可从 `45493 → 45490 → 45489`，回到首段实际写入的版本。比较为假时，两种失败来源都可产生标签 `2288`，两个选择器各自仍未确定。 [RAM 写与两次合并](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-root/raw.log#L25863) · [比较](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-root/raw.log#L25870) · [成功臂守卫](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-root/raw.log#L25874)

```text
RAM 内层  45490 = Ite(45472, 0, 45489)
RAM 外层  45493 = Ite(45466, 45490, 0)
标签内层  45491 = Ite(45472, 2288, 2289)
标签外层  45495 = Ite(Not(45466), 2288, 45491)
分支比较  45507 = Neq(45495, 2288)
```

首次诊断在本机以 `-T 64`、程序限时 120 秒、外限 180 秒执行。到达 `vmem_write_addr@106` 后，程序预算耗在进根前的分支可行性检查，进程退出 124。为得到比较结构，沿用同一冻结输入和二进制，通过调度器补测 150 秒根内窗口，程序限时 900 秒、外限 960 秒。调度器选择本机 `public-Super-Server`，约 354 秒进入根，约 360 秒记录成功分支，约 510 秒退出 124。 [短档参数](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-120/command.json) · [短档退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-120/exit.json) · [补测退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/scheduler-diagnose/results.jsonl)

## 实现

采用简报方案 A。普通分支在方向确定后选边，区域臂和分叉子任务在进入执行时消费该臂的分支条件。结构判定沿原生表达式的同一节点、取反、真合取、假析取和位向量常量比较传递。联合标签比较中排除一种选择后，继续检查另一臂的嵌套选择；两臂仍可能时保留原值。判定过程增加的可满足性查询为 0。 [普通分支](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor.rs#L2934) · [区域臂](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L26) · [结构判定](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/join_selection.rs#L36)

`prepare_state` 登记 RAM 的选择器、输出版本和两臂版本，帧克隆通过 `Arc` 共享记录。标量选择与产生它的合并定义一道发布，随保存点重放和远端臂导入重建。选边只替换当前执行状态里的引用，覆盖 RAM、寄存器、局部绑定、返回槽和保存的调用者绑定。已发布定义、访存记录与路径约束保持原语义。 [RAM 登记](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L816) · [合并定义发布](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt.rs#L3170) · [帧替换](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_merge/specialize.rs#L25)

生产提交 `528aab60` 和 `6bcca963` 在 `perf/merge-cond-specialize-20261128`。最初诊断使用 `d6ada890`。验收探针在生产提交上逐项移植，分支 `probe/merge-cond-specialize-20261128` 的选边日志提交为 `71a2cd95`，根内验收使用包含远端 RAM 版本重命名的 `70ca16fd`。用独立临时工作树构建探针，使测试和矩阵能继续读取 S1 生产工作树。只读远端臂也可能因选边后再次汇合而持有新 RAM 符号，导入时当前 RAM 版本与登记信息一同重命名。 [重命名](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/frame.rs#L390)

## 测试

- 先运行红测，确认同一地址的 RAM 读取定义仍引用合并条件。修正夹具后分别验证真、假分支的 RAM 和寄存器定义及实际字节，也验证无关分支保留原合并值。嵌套联合标签测试覆盖现场的两层选择和失败方向。 [红测](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/tests-red-final.log) · [执行夹具](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/tests/merge_cond_specialize_tests.rs) · [标签测试](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/join_selection.rs#L144)
- `cargo fmt`、`git diff --check` 和 `cargo test -p isla-lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。库单元测试 1,507 通过、27 忽略，排除基点已失败的单项，集成和文档测试通过。完整库测试首轮发现路径缓存往返后 DAG 属性显示不一致，最终提交将合并来源留在执行用检查点，缓存和 DAG 导出沿用原属性。 [最终测试日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/isla-lib-production-exact.log)

- `make test-path-merge` 在 S1 工作树执行，覆盖 88 场景和 1,056 格。逐格比较状态、叶数、形状差异和报错，差异为 0。共 1,024 PASS、16 XFAIL、12 TODO、4 FAIL。`make` 因既有的 4 个 FAIL 退出 2，均是 `H5-split-store-loop` 的 long 配置在 B64 与 B129 的 recursive、flat 档各触及 30 秒外限。 [矩阵](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/matrix-production/scenarios.md) · [逐格比较](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/matrix-production/comparison.json)

## STORE 验收

本机 `-T 64`、程序限时 120 秒、外限 180 秒的验收使用 `71a2cd95` 探针。到达 task 273 的 `vmem_write_addr@106`，墙钟 121.05 秒后以 124 退出。写根未进入，四段写侧 PMP 与目标根出口义务均未采到。按诊断中的做法保留冻结输入、线程数和模型，追加 150 秒根内窗口。根内档程序限时 900 秒、外限 960 秒，由调度器选到本机。 [本机短档入口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-120/raw.log#L19859) · [本机短档退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-120/exit.json) · [根内档命令](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/command.json)

### 逐段写侧 PMP

守卫与物理地址均在 `pmpCheck@0` 计原生 Z3 DAG 节点。四段历史基线来自上一轮 1,000 秒档。相同 150 秒根内窗口、关闭逐次化简计时的本轮诊断基线，前两段节点数与历史基线相同，PMP 分别为 4.23、15.76 秒。候选前两段和基线每次都完成 64 轮。 [四段历史基线](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/pmp.tsv) · [同窗口基线](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/diagnose-root/summary.log) · [候选逐次 PMP](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L60081)

| 段 | 基线守卫节点 | 候选守卫节点 | 基线写侧物理地址节点 | 候选写侧物理地址节点 | 基线 PMP 秒 | 候选 PMP 秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 17,136 | 17,074 | 1,283 | 1,279 | 4.00 | 4.19 |
| 2 | 32,079 | 32,022 | 14,411 | 14,344 | 16.59 | 16.75 |
| 3 | 46,866 | 未采到 | 30,152 | 未采到 | 30.07 | 未采到 |
| 4 | 61,675 | 未采到 | 44,952 | 未采到 | 45.52 | 未采到 |

预期第二段约 **1.7 万节点、4 秒**。实测第二段守卫节点是本档首段的 **1.88 倍**，PMP 耗时为 **4.00 倍**。 [候选首段守卫](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L21720) · [候选第二段守卫](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L44274)

### 残留守卫和根交付

候选首段实际 RAM 写版本为 `52760`，内层合并为 `52761`，外层合并为 `52765`。成功臂取定标签比较 `52779` 后，退出首段仍用 `52765`，第二段五次 PTE 返回及写侧 PMP 也都使用它。第二段首次 PTE 返回载荷为 **338** 个原生节点，沿 RAM 读取等式扩展后为 **123,712** 个定义图节点，可达首段写版本 `52760`。实测确认 **RAM 版本中的两层选择仍然存在**。 [首段 RAM 写及合并](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24722) · [成功臂](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24733) · [第二段首次 PTE](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L27944)

第二段写侧入口的**路径守卫**也保留前段条件。把 RAM 读取符号留在定义图叶子上，守卫仍由首段的 **105,325** 增至 **228,484** 节点。日志把增长定位到仍在使用的合并 RAM 和路径守卫。候选在现场符号上未记录 RAM 版本替换，现有采样未进一步区分结构推导与当前绑定比对的命中情况。 [路径守卫和读取裁剪计数](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L44274) · [结构化摘要](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/summary.json)

候选约在程序第 **230.24** 秒进入根体，根内 **150.31** 秒停在第三段页表读取处。根未交付，未进入该根的出口义务认证，出口义务条数与定义重放事件数均未观测。历史四段基线在根出口准备 **562** 条义务、**155,061** 个定义和输入事实事件，根最终也未交付。候选进程墙钟 **382.62** 秒、退出 124，调度器退出 0，节点预约全部清零。按简报停在本轮补测，(4,2)、(8,1)、(2,4) 的 600 秒档均未启动。 [候选停止点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L60080) · [历史基线义务准备](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4LONGR2/raw.log#L97695) · [候选调度结果](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/scheduler-accept-root/results.jsonl) · [调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/scheduler-accept-root/ended.json)
