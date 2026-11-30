# VAESDM 按循环轮数拆片

## 结论

VAESDM 的 12 个循环入口从 1,824 个起点／上界组合缩到 57 个轮数组，约为原来的 1/32。首轮 600 秒档峰值 RSS 为 2.82 GiB，对照组在超过 32 GiB 保护线后被终止，最后采样至少 43.55 GiB。候选在程序到限后落盘已认证的部分 DAG，包含 12 条正常路径，日志记录 3 条未完成路径。随后组合版本的补跑装入了全部 57 片，调度器停止时探索已保留 14 条正常路径。 [对照](result-retest42.md) · [首轮 RSS](../../output/vaesdm-split45-20261201/final/VAESDM/evidence/rss.tsv) · [部分 DAG](../../output/vaesdm-split45-20261201/final/VAESDM/cache/dag/manifest.json) · [补跑日志](../../output/vaesdm-split45-20261201/current-vaesdm/VAESDM/evidence/raw.log)

## 实现

- Sail 中 `eg_start = unsigned(vstart) / 4`，`eg_len = unsigned(vl) / 4`。循环初值为 `eg_start`，每轮先比较 `i <= eg_len - 1`，再用实际的 `i` 检查元素范围、读取目标向量组和 VV 轮密钥、写回向量组。VS 的轮密钥固定读第 0 组。单位步长下，计划轮数为 `max(0, eg_len - eg_start)`。 [Sail 循环](../../sail-riscv/model/extensions/vector_crypto/zvkned_insts.sail#L95)
- `isla-lib/src/ir/regions/loop_control.rs:645` 识别有符号整数直接比较、单一回边、恰好一次单位递增的循环。检查上界和步长在循环内稳定，且相关槽位没有取址。用已检查的 `end + 1` 算含端点轮数，可发生回绕时沿用原拆片流程。这一形状便于直接证明每轮跳转与原 IR 等价。
- `isla-lib/src/executor/region_merge/loop_control.rs:690` 复用现有的入口有限域和可行性判定，按具体轮数合并守卫。组内一致的选择事实随片保留，原下标和上界继续参与数据计算。带守卫的整数可直接转成同宽的 SMT 条件表达式，避免下标算术重新选一个起点。只有轮数组少于端点组合时使用此流程。
- `isla-lib/src/executor/region_merge/loop_control.rs:429` 装入具体轮数。`isla-lib/src/executor.rs:2713` 保留原比较求值，以已认证的剩余轮数确定同一跳转。每次继续减一，到零时走原退出边。循环体照常使用原下标并执行原更新。

## 验证

Clause 复测沿用 retest42 的 RV64D IR、全符号 TOML 和命令行，`-T 32`，程序限时 600 秒，调度外限 660 秒。构建使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）、Z3 5.4.0（`d6c9b4fbb`）。首轮实际派到本机。原队列 driver 退出后，选用在线的本机队列继续，避免等待原队列恢复。矩阵输出放入内存盘，减少此前出现的 Sail 外限和磁盘等待。共享机负载会影响墙钟。 [IR 来源](result-ir-regen27.md) · [首轮命令](../../output/vaesdm-split45-20261201/batch-final.json) · [组合版本构建](../../output/vaesdm-split45-20261201/current-build/job.log)

| 验证项 | 实测 |
| --- | --- |
| VAESDM，基点 `a316974b` | `execute@45240` 的 2、3、5、9 片各出现三次。计划 57 片，600 秒内装入 53 片。RSS 高水位 2.82 GiB，部分 DAG 有 12 条正常路径、0 条执行错误路径。外限终止收尾，退出 137。 |
| VAESDM，`80f5393d` | 启动后约 425 秒收到调度取消，已装入 57 片，RSS 高水位 6.94 GiB。日志记录 14 条已保留路径和 41 条未完成路径。路径数据文件已写出，清单停在 `manifest.pending`。 |
| RIVVTYPE，`80f5393d` | 218.88 秒退出 0，完整 DAG 有 32 条正常路径，错误与未完成路径均为 0。 |
| MVVMATYPE，`80f5393d` | 66.30 秒退出 0，完整 DAG 有 72 条正常路径，错误与未完成路径均为 0。 |
| 定向回归 | 新场景与 H5 的 24 格通过。新场景的八个合并格均为零次符号循环判定，循环体调用从四次降为三次，逐输入结果通过。 |
| 扩展全矩阵，`80f5393d` 与 `e8f36269` | 两个版本各 1,824 格全部通过，覆盖 B64／B129、默认／长跑、关闭／递归／平铺合并。最终版用 Make 构建两种 property 程序，按场景分四片执行同一矩阵运行器。 |
| 库测试，`e8f36269` | `cargo test --locked --offline -j6 -p isla-lib` 使用默认测试并发，1,626 项单测通过、27 项忽略，集成测试和文档测试通过。 |

RIVVTYPE 与 MVVMATYPE 的正常路径签名集合均与 retest42 完整结果一致。组合版本包含主线的范围证明缓存，墙钟收益包含该主线变更的影响。 [RIVVTYPE 汇总](../../output/vaesdm-split45-20261201/current/RIVVTYPE/evidence/result.json) · [MVVMATYPE 汇总](../../output/vaesdm-split45-20261201/current/MVVMATYPE/evidence/result.json) · [VAESDM 待发布清单](../../output/vaesdm-split45-20261201/current-vaesdm/VAESDM/cache/dag/manifest.pending) · [调度终态](../../output/slow-fix40-20261201/scheduler/queue-status.json)

新增回归覆盖零轮、一轮和两轮，两个一轮区间使用不同下标并产生不同结果。旧基线八个合并格的下标多重集合是 `[0, 0, 1, 1]`，候选核对三个带符号下标的循环体调用。H5 沿用原有段数、下标和逐输入访存断言。主线修复零字节写前的扩展矩阵有 12 个已知 panic，合入修复后同一场景的 12 格通过。 [基线定向结果](../../.worktree/isla-vaesdm-split45-20261201/output/matrix-red-final.log) · [定向结果](../../output/vaesdm-split45-20261201/focused-scratch/matrix/results.json) · [修复前矩阵](../../output/vaesdm-split45-20261201/matrix-full/results.json) · [最终矩阵](../../output/vaesdm-split45-20261201/final-head-matrix/results.json) · [变基前矩阵](../../output/vaesdm-split45-20261201/current-matrix/results.json) · [最终库测试](../../output/vaesdm-split45-20261201/final-head-library/job.log) · [最终调度终态](../../output/vaesdm-split45-20261201/final-head-scheduler/queue-status.json)

## 提交

私有分支 `perf/vaesdm-split45-20261201` 提交 `e8f36269`，基点为 isarch `541f49db`。
