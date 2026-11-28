# 循环拆片挂起修复的首段译址对照

**`130832f3` 相对它的直接基点 `5a800d56`，未复现首段译址慢一个数量级的问题。** 同节点重叠运行时，首笔 PTE 从首段入口算是 68.23 秒对 62.30 秒。两版完成了同一序列的前 20 次分支可行性查询，前两次 PMP 各有 63 次循环折叠。按简报的 2 倍门槛，本回合在对照后结束。冻结 SD 的写侧 PMP、`Store`、回边、第二段和 `@298` 汇合仍待验证。LOAD 本轮未重跑，前次只见到首段内的三笔 PTE 读取。 [对照数据](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/comparison.json) · [前次 SD／LOAD 结果](result-loop-split-pending.md#真实指令复验)

## 同节点对照

两项于 2026-11-29 03:06:52 CST 一起提交，均在 `public-4090server` 上使用 `-T 32`，实际执行重叠。程序限时 300 秒，调度外限 330 秒。指令为 `sd x2, 0(x1)`（`0x0020b023`），沿用同一冻结 `rv64d.ir` 和 `scenario.toml`。Rust 1.93.1 与 Z3 `d6c9b4fbb` 一致。基点用 `5a800d56` 加同一探针构建，候选复用上次用 `130832f3` 加该探针构建的二进制。两项均由程序限时结束，退出 124，调度器确认完成收尾。首批的装载器收到同目录下不带斜杠的 `isarch`，两项在执行前退出 127。将二进制放到输入目录的上一层，按既有方式传 `../isarch-*`，重新提交同一批对照。 [队列参数](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/queue-sd300-r2.json) · [探针](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/probe.patch) · [调度终态](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/scheduler-sd300-r2.jsonl)

时间单位为秒。PTE 读取采用实际 RAM `Select`，自该进程的第一条计时探针起算。

| 第一片 `n=1` | `5a800d56` | `130832f3` |
| --- | ---: | ---: |
| 首段入口 `vmem_write_addr@72` | 11.728 | 12.442 |
| 第 1 笔 PTE | 79.956 | 74.744 |
| 第 2 次读侧 PMP 返回 | 211.244 | 229.929 |
| 第 2 笔 PTE | 282.059 | 到限前未到达 |
| 第 3 笔及以后 | 到限前未到达 | 到限前未到达 |
| 程序实跑时间 | 301.357 | 301.285 |

首笔读取耗时相差约 1.10 倍，候选稍快。第二笔在候选的 300 秒窗口内只记录到读取前的查询。上一轮同候选在 285.092 秒完成第二笔，与本轮基点的 282.059 秒相近。共享节点负载可能影响第二笔是否落在 300 秒窗口内。本轮没有得到第二笔的成对实测。 [候选旧迹](../../.worktree/isla-loop-split-20261128/artifacts/evidence/pending/sd-focus.jsonl) · [本轮基点](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/loop-split-slowdown-base-sd300-r2.jsonl) · [本轮候选](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/loop-split-slowdown-candidate-sd300-r2.jsonl)

## 耗时位置

首笔前两版都在 `matching_pma_bits_range` 的递归分支执行了 9 次实际 SMT 查询，基点耗时 63.71 秒，候选耗时 57.29 秒。至候选到限，两版已完成的前 20 次查询，其源码位置、顺序和操作类型一致，其中 12 次位于 `sys/pma.sail:112`，其余 8 次位于 `core/sys_regs.sail:135` 和 `sys/vmem.sail:87`。前两次 `pmpCheck@80` 在两版均折叠 63 次。基点到第二笔已完成 26 次查询，候选到限时正在同一批查询中。 [查询与循环折叠明细](../../.worktree/isla-loop-split-20261128/artifacts/evidence/slowdown/comparison.json) · [PMA 递归](../../sail-riscv/model/sys/pma.sail#L108)

旧快版 `f5e11553` 的第一片在 10.671、17.350 秒完成前两笔读取，期间没有记录到实际分支可行性查询。基点 `5a800d56` 已包含有限递归收敛修复 `1d37f0a5`，其中 `feasible` 会为延后区域内的递归重入恢复分支可行性查询。这个行为与两版的首笔 PMA 查询吻合。旧快版和直接基点之间还有其他改动，本轮未单独测量 `1d37f0a5` 对整段译址的影响。 [旧快版长测](result-loop-split-long.md#sd-首档实测) · [递归查询入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L306)

## 修复与回归

本轮用于判定是否需要修复，源码版本仍为 `perf/loop-split-20261128@130832f3`，无新提交。简报的新增定向场景、SD 1200／1260 秒复验、LOAD 600／630 秒复验和全矩阵回归均随修复步骤触发，本次对照未触发这些步骤。上轮 L15 新增 12 格通过，原有 1248 格逐格一致。上轮 LOAD 在 `vmem_read_addr@94` 拆片，首片于 11.848 秒到达 `@115`，PTE 读取在 60.838、304.827、486.587 秒，`@277` 未观测。 [既有回归](result-loop-split-pending.md#定向与回归) · [既有 LOAD 实测](result-loop-split-pending.md#load)
