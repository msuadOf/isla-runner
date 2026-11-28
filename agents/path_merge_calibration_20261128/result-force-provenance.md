# Force 预检与路径合并拒绝诊断

## 结论

- **1.3 Force 预检** `3115db1c` 让预检与普通入口共用区域分析构造器。两处提供相同的常量返回与终止摘要，无 Force 规则时直接返回。符号表初始化用 `intern_constant` 校验 `have_exception` 的编号与 `HAVE_EXCEPTION` 一致，两处统一经过符号表查找。旧代码的红测在 Force 先填缓存时误报回边。修复后，普通冷缓存、预检在前、预检在后三种顺序的裁边、区域节点和汇合点一致，符号分支均合并为一叶。翻转常量返回值后，Force 在目标区域报告结构拒绝。 [红测](../../.worktree/isla-force-provenance-20261128/artifacts/force-red.log) · [Force 回归](../../.worktree/isla-force-provenance-20261128/artifacts/force-green.log)
- **4.1 拒绝出处** `1b970794` 在原有 `--merge-diagnostics` 记录加入原始函数、PC、Sail 源码位置、产生阶段、交付阶段、尝试编号、逻辑臂和子原因。原始拒绝与跨层传播共用事件编号，`rejection_counts` 按事件累计一次。类型化子原因覆盖状态效应和操作数重试，普通原语沿用已有副作用注册表。诊断读取现成信息，新增代码不发起求解。短测发现加载期改写的配置原语也会产生静态拒绝，`61993691` 在这类 IR 指令保留 extern 标识，使诊断输出配置注册名。 [出处红测](../../.worktree/isla-force-provenance-20261128/artifacts/rejection-red.log) · [配置原语名红测](../../.worktree/isla-force-provenance-20261128/artifacts/config-primitive-red.log)

## 验收

| 检查 | 结果 |
| --- | --- |
| `cargo fmt --check`、`git diff --check` | 通过 |
| `cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16` | 1,492 项单测、57 项集成与文档测试通过，0 失败，27 忽略，按过滤条件排除 3 项。S2 区域准入和新增出处测试通过。 [日志](../../.worktree/isla-force-provenance-20261128/artifacts/isla-lib-final.log) |
| `cargo test -p isla -- --test-threads=8` | 372 项通过，其中主库 306 项，0 失败。 [日志](../../.worktree/isla-force-provenance-20261128/artifacts/isla-final.log) |
| `make -o build-isarch solve-MRET -j 8 THREADS=8` | 冒烟测试退出 0，产出 2 条用例，错误和未完成路径均为 0。与 STORE 使用同一个已冻结的 release 二进制。 [命令日志](../../.worktree/isla-force-provenance-20261128/artifacts/mret-smoke.log) · [结果](../../.worktree/isla-force-provenance-20261128/output/rv64_zMRET.json) |

两套最终 Rust 回归使用简报给定的线程数，构建使用本工作树的 `target` 和 `/data1/baiyifan/tmp-codex`。磁盘配额耗尽后，使用 `cargo clean` 清理本工作树可重建产物，保留冻结二进制，使用 Cargo 命令行配置关闭增量编译并将测试调试信息设为级别 1。编码夹具使用工作树根目录的冻结 IR 链接。新增单测触发各子原因，核对记录中的函数和 PC，覆盖子层传播与根层交付共用事件编号，以及配置注册名和 IR 名不同的情况。 [最终库回归](../../.worktree/isla-force-provenance-20261128/artifacts/isla-lib-final.log)

## STORE 短测

正式任务 `STORE_FORCE_PROVENANCE_20261128_RUN2` 由 scheduler 选择 `public-Super-Server`。使用 `merge2h-store` 冻结的 IR 和 TOML，`-T 64`，逐路径与程序限时 300 秒，调度外限 360 秒。程序墙钟 303.45 秒，调度记录 303.69 秒，退出码 124，程序停止原因是 `program-timeout`。缓存为部分结果，写出 1 条正常路径，6 条路径未完成，执行错误为 0。调度器确认进程退出，已核对包装器监督的求解进程和超时进程均已清理。 [命令](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/command.json) · [输入哈希](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/frozen-inputs.sha256) · [调度结果](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/scheduler-run2/results.jsonl) · [部分缓存](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/cache/STORE/manifest.json)

首次提交的本机目录缺少相对 IR 路径，程序在模型加载前退出。补齐冻结输入链接后，该工作树一度达到磁盘配额，另一次调度在派发等待中结束。清理本工作树的可重建编译产物后重新派发，只有正式任务进入 STORE 探索。 [首次退出](../../.worktree/isla-force-provenance-20261128/artifacts/store-short/exit.json) · [派发等待记录](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/scheduler.log)

三条逐事件拒绝明细均带子原因和原始位置，事件编号各异。三个根尝试都在 `vmem_write_addr@106` 开始，并在 `vmem_write_addr@135` 的入口静态准入被拦截，此时尚无逻辑臂。最后一个诊断快照还累计一次程序停止。停机收尾沿用现有逐条明细抑制，程序停止的此次拒绝保存在累计快照。该次数与缓存中六条停止路径采用不同口径。 [明细核对](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/rejection-summary.json) · [最后一个快照](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/raw.log#L81410)

| 主原因 | 子原因 | 事件数 |
| --- | --- | ---: |
| `StateEffect` | `static_reset` 配置原语 `match_reservation` | 3 |
| `StateEffect` | `static_primitive` 注册原语 | 0 |
| `StateEffect` | `zero_byte_write` 零字节写 | 0 |
| `StateEffect` | `opaque_range_overlap` 无法排除与不透明区重叠 | 0 |
| `StateEffect` | `missing_ram_version` 缺少 RAM 版本 | 0 |
| `StateEffect` | `custom_region` 自定义区 | 0 |
| `StateEffect` | `remote_arm_not_transferable` 远端臂指令不可转移 | 0 |
| `StateEffect` | `loop_memory_write` 循环内写内存 | 0 |
| `StateEffect` | `loop_exit_shape` 循环出口指令形状 | 0 |
| `StateEffect` | `loop_register_order` 循环寄存器写次序 | 0 |
| `StateEffect` | `loop_exit_prefix` 已累积的循环出口前缀 | 0 |
| `StateEffect` | `indirect_write_depth` 间接写入的调用深度或全局状态限制 | 0 |
| `RetryOperand` | `write_width` 写宽 | 0 |
| `RetryOperand` | `read_width` 读宽 | 0 |
| `RetryOperand` | `address` 地址 | 0 |
| `RetryOperand` | `integer_conversion` 整数转换 | 0 |
| `RetryOperand` | `condition` 条件 | 0 |
| `RetryOperand` | `guarded_value` 带守卫的值 | 0 |
| `RetryOperand` | `index` 索引 | 0 |
| `RetryOperand` | `scalar` 其他标量操作数 | 0 |
| `ProgramStopped` | `SpeculativeRejectReason::ProgramStopped` 程序限时停止 | 1 |

正式短测使用包含 `1b970794` 的构建。表中的 `match_reservation` 来自明细的 Sail 源码位置与冻结 IR、TOML 的交叉核对。最终版本在 `61993691` 补齐明细的 `primitive` 字段，使用包含实际加载期改写的单测验证。按简报的一次短测范围保留这组计数，零次表示该时间窗内未观测到。 [冻结 IR 调用](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/rv64d.ir#L58868) · [冻结配置](../../.worktree/isla-force-provenance-20261128/artifacts/store-short-run/scenario.toml#L61) · [最终原语名回归](../../.worktree/isla-force-provenance-20261128/artifacts/isla-lib-final.log#L438)

## 遗留

- 第 0 阶段合入后再接续 `run_scenarios.py` 的 `expect_local_rejection` 子原因匹配和 S1 验收。
- 注册原语的 IR 指令只持有实现地址。实现地址共享时，诊断按既有副作用优先级选择最保守的注册项，再按注册名稳定排序。配置原语直接保留 extern 来源。 [注册表](../../.worktree/isla-force-provenance-20261128/isla-lib/src/primop/effects.rs#L308) · [配置原语改写](../../.worktree/isla-force-provenance-20261128/isla-lib/src/ir.rs#L1540)
