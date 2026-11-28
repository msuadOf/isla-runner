# SD 首段页表读取开销

**同节点对照发现旧快版 `f5e11553` 在真实 SD 的 `pt_walk` 自调用入口仍以符号层级控制递归，触发简报的停止条件。** 两版首次进入时都携带 Sv39、Sv48、Sv57 对应的层级 2、3、4。旧版随后连续四次把符号层级传给自调用，函数中的 `level > 0` 决定是否继续遍历。`9287f43d` 在本轮观测到的三个自调用入口分别传入具体值 1、0、2。两项并跑已取消。修后首段耗时、`n=2` 第二段写侧 PMP 比值、SD 整组 `@298` 汇合及 LOAD 均未复验。 [停止条件](brief-slice-cost.md#规则) · [Sail 基例与自调用](../../sail-riscv/model/sys/vmem.sail#L124) · [调度终态](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-termination.json)

## 本轮并跑

两份探针构建分别基于 Isla `f5e11553e92edcdcead01538601e634d0d83f0fa` 和 `9287f43dd504e3695cee8de6c3faa56ea8e8526c`。在 `public-4090server` 上同时运行 `-T 32`，程序限时 420 秒，调度外限 450 秒。两版使用同一冻结 `scenario.toml` 和 `rv64d.ir`，指令为 `sd x2, 0(x1)`（`0x0020b023`）。IR 来源 SHA-256 记录为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。构建使用 Rust 1.93.1 和 Z3 `d6c9b4fbb`。探针沿用原补丁及 L14 的适配脚本，另记层级值、分片臂、调用返回点、地址表达式和 RAM 版本。 [队列](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/queue-sd420.json) · [冻结场景](../../.worktree/isla-loop-split-20261128/artifacts/sd-120/scenario.toml) · [工具版本](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/toolchain.txt) · [探针补丁](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/probe.patch) · [L14 适配](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/adapt-probe.py) · [本轮探针适配](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/adapt-slice-probe.py)

下表是 `n=1` 首片中已完成的 PTE 读取。时间以各进程探针零点计，`s` 后的数字是 SMT 符号编号。所有读均为 8 字节，RAM 版本均为 0。逻辑臂编号对应读操作本身的守卫，跨进程的符号编号和逻辑臂编号各自独立。当前版第一读发生在自调用拆片前。第二和第三读属于自调用层级为 1 的分片，其守卫为 `s8094 = 1`。 [旧版执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-fast-sites.jsonl) · [当前版执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-current-sites.jsonl)

| 读序 | 旧快版秒数 | 层级 | 地址／逻辑臂 | 当前版秒数 | 层级 | 地址／逻辑臂 |
| ---: | ---: | --- | --- | ---: | --- | --- |
| 1 | 11.266 | 带守卫的 2／3／4 | s7538／311 | 15.062 | 带守卫的 2／3／4 | s7671／307 |
| 2 | 16.666 | 符号 s7814 | s14495／568 | 22.114 | 1 | s14895／613 |
| 3 | 23.287 | 符号 s14650 | s21365／815 | 31.963 | 0 | s21848／896 |
| 4 | 31.319 | 符号 s21527 | s28266／1065 | — | — | — |
| 5 | 40.784 | 符号 s28428 | s35191／1315 | — | — | — |

旧版 8.263 秒到 `@72`，本轮已完成五笔 PTE。当前版 11.850 秒到 `@72`，41.675 秒在 `pt_walk@559` 收到第一个递归分片，41.677 秒进入初始递归层级为 2 的分片。取消时两版都尚未抵达写侧 PMP。从各自 `@72` 到停止前的已记录窗口，实际 SMT check 均为 0。调度实跑 44.571／55.034 秒，两项均为 `cancelled=true`、退出 143、`execution_confirmed=true`，记录的执行错误数均为 0。 [旧版执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-fast-sites.jsonl) · [当前版执行迹](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-current-sites.jsonl) · [调度终态](../../.worktree/isla-slice-cost-20261129/artifacts/evidence/sd420-termination.json)

## 此前完整执行迹中的 10 笔读

历史 `9287f43d` 首片在首次调用中先读一笔，再于 `pt_walk@558` 按递归实参 1、2、3 拆片。三组依次实际读了 2、3、4 笔，共 10 笔，RAM 版本均为 0。旧版保留符号层级，沿同一递归链执行了五笔。这里统计的是符号推演发出的读操作。两档日志不足以证明不同模式中的物理地址相等。 [当前版历史执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/l14-query-sd1200.jsonl) · [旧快版历史执行迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-focus.log)

| `9287f43d` 历史首片阶段 | 探针时刻（秒） | 耗时（秒） |
| --- | ---: | ---: |
| `@72` 到第一组递归分片启动 | 11.415–15.566 | 4.151 |
| 递归分片启动到整组在 `pt_walk@559` 交付 | 15.566–223.953 | 208.387 |
| 递归分片交付到译址后访问检查的写侧 PMP 启动 | 223.953–284.164 | 60.211 |
| 写侧 PMP | 284.164–302.438 | 18.274 |
| 写侧 PMP 结束到首片抵达 `@298` | 302.438–376.445 | 74.007 |

`pt_walk@559` 已是自调用的续点，历史日志记录该处汇合成功。10 次页表读各带一次 PMP 检查，合计 56.814 秒，包含在表中的遍历用时内。整个历史首片窗口的 SMT check 为 0。剩余时间只能按表中阶段归属，缺少足够数据把执行器、求解器非 check 工作和汇合内部耗时逐项拆开。以两次历史测量的写侧 PMP 结束点作比较，当前版 302.438 秒，旧版 77.735 秒，差 224.703 秒。当前完整首段耗时 365.030 秒。旧版只到 `@106` 就挂起，完整首段无可比时刻。 [当前版历史站点](result-l14-query-regression.md#sd-长档与-load) · [旧版历史站点](result-loop-split-long.md#sd-首档实测)

## 停止后的交付状态

简报要求发现符号次数即停止。已在定位阶段收尾。三个候选修复方向中，历史日志已经记录续点汇合，冻结输入的首次调用也实际保留多个模式对应的层级。此次拆分使用 `I64(1/2/3)` 的有限候选域，按位拆分适用的是 `Ty::Bits`。后续若重新立项，可以先认证冻结前缀下各模式的可达性，再评估能否在保留具体递归控制值的前提下共享页表读取及检查。 [调用续点和候选域](../../.worktree/isla-slice-cost-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L478) · [冻结前态配置](../../.worktree/isla-loop-split-20261128/artifacts/sd-120/scenario.toml#L67)

私有工作树 `.worktree/isla-slice-cost-20261129`、分支 `perf/slice-cost-20261129` 停在 `9287f43d`。生产源码无改动，本轮无新提交。定向红绿测、全矩阵、Rust／Python 回归、格式化和长档均未进入执行阶段。
