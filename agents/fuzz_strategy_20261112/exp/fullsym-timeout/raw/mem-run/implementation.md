# 内存分账实现与验证

本次实现基于独立 Isla 工作树 `11bc6c2b`，未追合主线；主 agent 已将冻结源码提交为 `9b182bddc5eac4027ea9e239a12a821ce2d9296d`。最终完整任务由主 agent 负责；本文件只记录实现和有限测试。

## 行为

- `isarch --memory-stats` 显式启用，默认关闭；与 `ISLA_STATS`、`--merge-diagnostics` 各自独立。
- 复用 `SnapshotReporter` 的 15 秒线程，stderr 输出 `[MEMORY_STATS] {json}`，JSON `schema=1`、`kind=memory_stats`。探索结束打印一次；诊断模式处理终止信号时也打印。
- 活动登记使用独立执行实例 ID；逻辑 TaskId 只是输出标签，普通 fork 沿用 TaskId 时仍可并发登记。collector 同线程嵌套执行时，guard 保存并恢复外层 TLS；活动数包含尚未释放的父执行实例。
- 多线程调度器的等待线程每 15 秒持现有队列锁做一份排队 census，不改变提交、取队列或预算。活动任务在执行循环及循环区域工作循环协作采样，每个请求 epoch 只遍历一次。重建 checkpoint 和长 SMT 期间可以尚无样本或保持旧样本，输出当前任务数、已采样数及各采样年龄。排队 census 也有年龄，不伪装同步瞬时全量。
- 求解器报告当前表和每个保存点的声明表、位向量集合、函数表 capacity；逐任务输出保存点深度。模型只数活跃 solver 和保存点的缓存引用，多个引用可指向同一模型，不推算模型大小。
- 已完成终态在插入保留集合时估算一次。检查点沿真实 Arc 链去重，集合释放时清零；终态计数不代表成功访存。
- `/proc/self/status` 的 VmRSS／VmHWM 单独记录，单位保留原文 kB。

## 关闭路径

不开 flag 不创建统计 STATE、线程、TLS 任务登记，不遍历任何容器，不调用诊断时钟、不取统计锁。新增热路径仅保留开关读取／分支；终态调用参数中的 size_of/capacity 是常数或 O(1) 读取。原先已开启的 merge 诊断／执行统计线程保持自身行为。

## 估算边界

字节数估算 Rust 容器 capacity 的 payload，递归计入字符串、向量、结构值、寄存器旧写值、SMT Box/Vec 表达式、迹段及合并记录等。SMT 表达式用迭代遍历，诊断不会为长 SMT 表达式链使用递归调用栈。

队列内部对共享帧状态／内存／回溯和 checkpoint 去重；终态集合对共享 checkpoint 去重。各活动任务是不同时间的独立样本，活动任务之间以及队列／终态各类别之间仍可能共享，因此不能把分类字节相加当 RSS。对象地址仅在对应对象仍由集合持有期间用于去重，不改变其存活期。

不包含 Z3 opaque solver／AST／模型、allocator 元数据和未由 capacity 表达的 hash-table 控制区、Arc 头、调用闭包捕获帧、区域工作栈里的其它 frame、自定义内存回调、IR 及部分全局／名字／枚举／性能缓存、tracetool、未初始化类型和 SMT array 类型 box 等。统计器自身的地址去重表／JSON 临时分配也不在业务容器估算内。每行 JSON 的 `excluded` 列出主要缺口；此分账可以比较已覆盖容器的增长，不能把 RSS 减去估算的差额全部归给 Z3。

## TDD 证据

- `tests-red.log`：先加入 3 个核心测试、未实现接口时编译失败，缺失 checkpoint 估算、嵌套值估算和 solver 容器估算接口。
- `tests-green.log`：早期实现的 Accessor 私有导入编译失败，仅作历史失败记录。
- `tests-red-fork.log`：审查发现同逻辑 TaskId 并发登记会冲突；先补真实 `begin_task`／Drop 的跨线程回归，旧实现失败。
- `tests-red-nested.log`：审查发现 collector 嵌套执行会覆盖 TLS；先补真实 guard 的同线程嵌套回归，旧实现失败。
- `tests-green-final.log`：修补后最终有限测试 9/9 通过（子进程测试本身包括 on/off 两次隔离执行）。覆盖共享 checkpoint 去重、嵌套值 capacity、逐层保存点及不增加 SMT 查询、独立 flag 周期输出／关闭不分配 STATE 和不输出、非零队列 census、缺采样覆盖／采样年龄和活动任务释放；新增同 TaskId 跨线程登记、嵌套 guard 退出后恢复 TLS。
- `tests-reporter.log`：原 merge 诊断／SnapshotReporter 直接相关回归 6/6 通过，包含周期输出、关闭、SIGTERM 与观测不改语义。
- `cargo fmt --all -- --check`、`git diff --check` 通过。

新增生命周期回归调用实际统计 guard，覆盖真实登记／清理实现，未构造完整 executor 父子 fork 或完整汇编映射 collector。这是上述两点的有限回归，不表示开启 flag 的所有程序入口已经做整程序验证。保存点测试验证层数及不新增查询，尚未逐项比对 capacity 数字或缓存引用数量；没有做诊断开启时的性能无损证明，也没有跑本轮 64GiB 完整配置任务。

测试命令：

```sh
CARGO_TARGET_DIR=target-timeout LIBRARY_PATH=<官方 Z3 lib> LD_LIBRARY_PATH=<官方 Z3 lib> cargo test -j4 -p isla-lib memory_stats --lib
```

## 最终构建与交付

- `build-release.log`：`CARGO_TARGET_DIR=target-timeout ... cargo build --release --bin isarch -j4` 退出 0，耗时 3 分 24 秒；产生 12 条编译警告，不宣称无警告构建。
- 二进制：`.worktree/isla-timeout-20261115/target-timeout/release/isarch`。运行时使用本轮官方 Z3 库路径。
- `cli-help.log`：该 release 二进制 `--help` 退出 0，列出 `--memory-stats`。
- 构建后最后一次 `cargo fmt --all -- --check` 和 `git diff --check` 均退出 0。源码冻结后未再修改。
- 实现 agent 没有提交、合并、推送或启动性能长跑；Git 提交和 64GiB scheduler 复验由主 agent 负责。所有本子任务 cargo 进程已退出，没有脱离会话的进程。

本次源码涉及 `README.md`、`src/isarch_main.rs`、`src/isarch/exec.rs`、`isla-lib/src/executor.rs`、`executor/region_merge.rs`、`executor/stats.rs`、`executor/stats/merge_diagnostics.rs`、新增 `executor/stats/memory_stats.rs`、`smt.rs`、`smt/transaction.rs`、`register.rs` 与 `memory.rs`。
