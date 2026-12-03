# STATUS 归档：2026-12-03 完成的排期项

从 STATUS.md 排期表移出，按原编号保留。12-03 isarch 合并链按规范重写为 `76efeff7`（每项一个带说明的 --no-ff 合并），下面写的 `d49710d6` 是重写前的头，存 tag `archive/isarch-pre-rewrite-20261203`，代码与新链去掉向量写回第二轮相同。

| # | 事项 | 结果 |
| --- | --- | --- |
| 5 | 全量重筛 screen6：新基线、frozen-v3 全符号 TOML | **在跑，接近完成**（Codex `screen6-89-r3`，sol high，基于旧主线 `bfc19ed1`）：345 项已分类 329（完成 207、到限 102、无编码 20），剩 16 项待实跑 |
| 7 | 后续分段增长 R10 第三轮 | **已合入 isarch `d49710d6`**（到 `af0e6cf9`，完整 SD 1,420→1,240 秒）。R10 仍未达标：SD 最慢窗为首段 2.21 倍，超额在状态汇合、写时复制、解释执行；下一轮等主线复测后再定。[报告](.worktree/isla-seg-growth-r3-20261203/codex-out/result-seg-growth-r3.md) |
| 8 | 剩余递归 | **已合入 isarch `d49710d6`**（`c2a1032a`，表达式遍历、缓存编解码、带守卫值改显式工作栈，旧缓存可读回）。留着没改：缓存 `Ty`、`Loc`、`Val` 自身遍历。[报告](.worktree/isla-recursion94-20261203/codex-out/result-recursion94.md) |
| 11 | 片间并行 | **已合入 isarch `d49710d6`**（`8f64ef54`，完整 SD 1,448→1,268 秒，DAG 等价审计通过，峰值 RSS +23%）。[报告](.worktree/isla-slice-parallel88-20261202/codex-out/result-slice-parallel88.md) |

- 排期 14 内存读回调不合流的限制：已完成（12-03），删除 ImpureMemoryRead，Constrained 与带副作用的 Custom 读取都参与合并；合入 isarch，回归 a–d 覆盖续接读、两臂各读、读回调约束。
- 排期 13 合入后主线复测与 LOAD 变慢定位：已结束（12-03，Codex `load-regress99`，[报告](../.worktree/isla-load-regress99-20261203/codex-out/result-load-regress99.md)）。没有找到稳定触发回退的提交：六组同机完整 LOAD 全过，同一二进制重复运行的波动（1,385–1,436 秒）大于各提交边界的增量。多出的约 900 秒主要在四个读切片到齐之后、整组交付之前：出口义务由一批 1,314 条改为 512／512／290 三批，另加 177 条异常义务认证（`e6ccc523`、`bfc19ed1`，都早于 12-03 五项合入），求解器重放 10→84 秒。未改生产源码。

- 排期 17 测试重构 **已合入 isarch `5a8dc9db`**（12-03）：206 场景分 9 组，`.shape.kdl` 完全等价判定（observe 相等、叶子事实全等、守卫双向、原始 SMT 证明、无结论即 FAIL）；矩阵 2,472 格 PASS，路径数与基线逐格一致。[报告](../.worktree/isla-pm-tests102-20261203/codex-out/result-pm-tests102.md)

- 排期 15 后续分段增长：R4 已合入 isarch `d2194726`，剩余增长在计时噪声量级内，暂不开下一轮（12-03 核销）。原行：**R4 已合入 isarch `d2194726`**（[报告](.worktree/isla-seg-growth-r4-20261203/codex-out/result-seg-growth-r4.md)）：局部初值按调用作用域共享，SD 汇合复制槽 11–24 万/窗→0；矩阵 0 FAIL；`L18` 已补为 `loop-local-table-proof` 长跑形状与反证窗口检查。冻结 SD 1.5 倍门槛独立复测仍有一窗 1.544 倍（超 0.112 秒）；剩余增长 83% 在首次读取内原生化简，计时噪声量级内，暂不开下一轮 |

- 排期 17 非对齐访问改写成 Sail 场景 **已合入 isarch**（12-03，Codex `misaligned107`）：原 9 个场景对应 `test/path-merge/scenarios/memory/misaligned-access-{split,regions,boundary,policy}`，删除旧 Cargo example；新场景 48 格、全矩阵 2,520 格 PASS。排期 18 的 `.shape` 总路径数合入时，要连同这 4 个场景的形状一起重新生成。[报告](../.worktree/isla-misaligned107-20261203/codex-out/result-misaligned107.md)

- 4090 被调度器永久隔离：**已修复（12-03）**。根因：一次 LOST attempt 在 4090 上从未被接纳，调度器只能靠执行结果确认清理，于是一直隔离。修复合入父仓库 `167d8c3`（远端在租约过期、无残留进程、禁止旧 attempt 再启动后返回清理确认），热替换 daemon 后 13:27 UTC 4090 恢复上线，在途作业保留。[报告](../.worktree/scheduler-lost110-20261203/codex-out/result-scheduler-lost110.md)
