
## 去除限制 A2：执行核心

2026-11-18。实现提交为 `b8b3a026`，位于 `fix/no-limits-core-20261118`。指定工作树起点 `f983744c` 在简报基线 `0bc1af75` 上只多一条指南提交，本轮接续并保留该提交。两个完整探索入口现在默认尝试合并。定向验收通过，全库仍有 23 项基线已失败的测试。工作树干净，提交留在任务分支。[工作树](/data1/baiyifan/workplace/isla-runner/.worktree/isla-nolim-core-20261118) · [验证记录](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-A2-20261118/validation.md)

### 缺省行为

| 项目 | 旧缺省 | 新缺省 |
| --- | --- | --- |
| `isla-property` | 每循环 1000 次回跳、100 万控制流步、每分支 1024 次 fork | 直接用 `TaskState::new()`，省略全部三项额度 |
| `on_limit_reached` | 运行时字段为 `Truncate` | 字段为 `None`。遇到显式有限额度时，省略策略仍截断，以保留现有 TOML 和库调用的语义。显式 `Concretize` 的采样标记照常记录覆盖收缩 |
| `solve-state` 及其 DAG 导出、`isla-execute-function` | 路径合并关闭 | 缺省 `Adaptive`，启用全局状态与循环区域分析。TOML 的 `path_merge.enabled=false` 或 CLI 的 `--no-path-merging` 可关闭。开启合并时，局部 `Off`／`Force` 继续覆盖缺省。库通用入口沿用原缺省 |
| 零编码公告 | `TaskState::new()` 默认提前退出 | 缺省记录公告并继续。axiomatic litmus 已按 `zero_announce_exit` 显式选择哨兵，PC 上限仍缺省 `None` |
| 无 SMT 结构证明 | 一次上界计算最多访问 256 次 | 显式栈后序计算，同一 AST 的上界只算一次。加法可能回绕时使用位宽上界，保留未能判定的结果 |
| SMT 调用限时报告 | 未传参数时报告省略 60 秒缺省，终态错误可能显示全局限时 | 直接调用构建报告无单次限时。线程中断构建显示实际限时（缺省 60 秒），终态错误携带独立限时 |

控制流步数、fork ID 和相关路径计数扩为 64 位。fork ID 通过 `checked_add` 防回绕。有限回跳预算允许用尽额度，下一次尝试报告触限并以宽计数显示该编号。缓存写入 schema 4。schema 3 的 JSON 可单独读取，schema 3 的固定宽度二进制需重新生成。配置显式关闭合并只影响 DAG 入口的合并选择，其他调用方沿用现有策略。

具体化和重试继续使用互补守卫。区域局部推演遇到两侧均可达时交由普通执行重新提交两侧。两侧均不可达时，重试直接交付路径死亡。无预算用例保留所有受测候选，无 SMT 继续标未认证。路径级时间安全点、外层资源边界、诊断以及独立的证明资源配置沿用原实现。

### 验证

- Rust 1.93.1、Z3 5.4.0。区域串行和八线程各 163 通过，含 13 项嵌套汇合失败测试，5 项既有忽略。去重、共享历史、配置、执行限额共 129 项通过。isarch 有限域、入口配置、缓存共 21 项通过。库缓存 16 项、显式关闭合并 CLI 与线程中断各 1 项通过。三个命令的 release 构建、格式及 Git 空白检查通过。
- 全库在 `RUST_MIN_STACK=67108864` 下为 1096 通过、23 失败、7 忽略。基线为 1091 通过、23 失败、7 忽略，失败清单逐项一致。覆盖深共享 AST、可能回绕的表达式、宽 fork ID、零编码哨兵以及无预算重试。保留显式预算及全局探索额度缺省 `None` 的对照。[全库失败清单对照](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-A2-20261118/lib-failure-comparison.json)
- **ITYPE／0x00000013**。同一冻结 IR、配置及本机 T32，逐路径 30 秒，包装 40 秒，调度外限 60 秒。旧缺省与新缺省均退出 0，各一条样本（48,947／48,948 字节）。唯一差异是样本的 `mode` 由 `fork` 变为 `merge`，导出器按合并配置写入该字段。与旧版显式开启合并的已签收样本比较，48,948 字节逐字节一致。[ITYPE 对照](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-A2-20261118/itype-comparison.json)
- **PMP=2 两输入 judge**。以 `owed-verify` 的冻结 IR、场景、base 配置和两原输入运行，采用 `0bc1af75` 已签收的默认递归配方，省略显式合并 flag。逐路径 30 秒，包装 90 秒，调度外限 105 秒。约 34 秒收尾，共恢复 9 条路径并完成 18 个绑定。样本 0 未接纳，样本 1 接纳一次且后态和守卫赋值均唯一。与同配方基线相比，完整样本、报告、路径签名和按顺序对齐的 87 项守卫赋值一致。进程级守卫编号不同，按顺序重编号后赋值字典相同。与早期 `owed-verify` 的语义字段和接纳报告也一致，该配方有 99 个守卫且路径签名不同。探索仍为 `partial`，含 6 次逐路径超时，退出 1。签收限于实际收集的路径和这两份输入。[PMP=2 对照](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-A2-20261118/judge-comparison.json)

4090 队列当时已有待派任务，本轮复用本机 scheduler 以保持 ITYPE 同节点对照。首个基线任务因本机通用任务需要在工作目录准备输入链接，包装层退出 127。补齐链接后，三个有效请求均完成并确认退出，公共会话未记录 OOM。[调度退出证据](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-A2-20261118/scheduler-exits.json)

### 交由统一完成任务的区域项

平铺内层挂起仍缺递归同款 `max_merge_depth` 检查。将其并入正在重构区域执行的 `exp/flat-merge-20261118`，避免同时修改三个区域引擎文件。后续合并能力还包括独立保留循环继续臂和退出臂、从根区交付多个带守卫片段，以及用带到达条件的出口保存异常、真实失败和未认证候选。
