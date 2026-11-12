# Z3 全局内存计数最小补丁独立审查（2026-11-11）

结论：**需修一项，当前候选不能记为整体 PASS**。默认多线程实现符合原代码意图，修改没有扩大到求解算法；但新增的 `.load()` 破坏了 Z3 原有单线程配置的编译。下列为本次增量的全部问题，未发现其他需修项。

## 范围与参照

- 原始源码：`.worktree/integration-run-20261110/z3-source-d6c9b4fbb/z3-d6c9b4fbb`，来源记录为官方 `d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f`。
- 候选源码：`.worktree/integration-run-20261110/z3-atomic-memory-candidate`；补丁：`.worktree/integration-run-20261110/z3-atomic-memory.patch`。
- 候选构建：`.worktree/integration-run-20261110/z3-atomic-memory-build`，Release、`Z3_SINGLE_THREADED=OFF`、C++20、GCC。
- 以 `diff -qr` 比较两个实际源码目录，只有 `src/util/memory_manager.cpp` 不同。`diff -u` 确认只有计数器声明与 getter 两处修改，与补丁一致。未用父仓 `git diff` 代替源码比较，未审查 Isla 或调度器的历史修改。

## 需修项 R1：单线程配置无法编译（P2）

位置：候选 `src/util/memory_manager.cpp:188`。

`src/util/mutex.h:15–17` 在 `SINGLE_THREAD` 下定义 `atomic<T>` 为普通 `T`；`CMakeLists.txt:257–265` 保留并支持 `Z3_SINGLE_THREADED=ON`。因此该配置中的 `g_memory_alloc_size` 实际为 `long long`，没有 `.load()` 成员。

实际语法编译结果：原始源码加 `-DSINGLE_THREAD` 退出 0；候选源码同配置退出 1，报错如下：

```text
memory_manager.cpp:188:39: error: request for member ‘load’ in ‘g_memory_alloc_size’,
which is of non-class type ‘atomic<long long int>’ {aka ‘long long int’}
```

最小修复：getter 使用 `long long r = g_memory_alloc_size;`。多线程配置下，这是 `std::atomic<long long>` 的默认顺序一致性读取；单线程配置下，这是普通整数读取。原有负值归零处理保持。无需扩大修改到 `mutex.h`、分配器或构建配置。

本报告不修改候选源码。修复由主 agent 同轮完成，并记录两种配置的编译结果及候选重建结果；这里不预先给修后版本签 PASS。

## 已核实的正确性与最小性

| 检查点 | 证据与判断 |
| --- | --- |
| 所有读写 | 全源码搜索确认 `g_memory_alloc_size` 仅在该文件出现，没有地址逃逸、引用别名、裸整数读写或其他翻译单元的外部访问。多线程读写均经 `std::atomic` 的操作或转换完成。 |
| 多线程更新 | `synchronize_counters()` 的更新仍位于 `g_memory_mux` 保护内（候选第274–283行）；`+=` 是默认顺序一致性的原子读改写。并发 getter 只有读取，不会破坏更新之间的互斥。 |
| 内存上限和峰值 | 更新后的峰值统计、`g_memory_max_size` 检查、最大分配次数检查、异常触发条件及锁范围均保留。getter 不承担发布其他字段的职责，也不提供多个统计字段的一致快照。移除其加锁后，不应把一次 getter 读取当作更新临界区已经全部完成的证明。 |
| 计数含义 | getter 仍读取同一个全局计数，仍将负值归零；线程本地累计及 `SYNCH_THRESHOLD=100000` 均未改。返回值继续是估计值，不是每个线程尚未汇总分配量的精确总和。 |
| 初始化与生命周期 | 计数器为静态对象并显式初始化为0；原子整数值构造支持常量初始化。未新增动态分配、初始化依赖或引用持有者。`initialize()`、`finalize()`、重新初始化流程与计数器不重置的既有行为均未修改；原子对象也不依赖被泄漏保活的全局分配锁。 |
| 单线程其余路径 | 分配、重分配、释放中的加减和上限检查适用于 `atomic<T> = T`，本次唯一配置兼容性问题是 getter 的显式 `.load()`。 |
| 条件编译 | `PROFILE_MEMORY` 的输出依赖整数转换；实际多线程语法编译通过。未新增只在该配置触发的编译问题。 |
| 求解行为范围 | tactic、SAT/SMT 算法、求解参数、内存限制值及 getter 的调用点均无源码增量。资源读取的并发时点可以改变，不据此承诺执行轨迹或资源耗尽时点完全一致。 |

去掉的是 getter 对 `g_memory_mux` 的争用；`std::atomic<long long>` 是否在所有目标平台由无锁指令实现，不能由本机结果外推。本次无需为此扩大补丁。

## 有限验证与结果

本轮实际执行以下检查，没有启动 isarch 或监控，没有修改现用 Z3 安装，也没有 Git 写操作。

1. 对原始和候选 `memory_manager.cpp` 使用候选 Ninja 编译参数中的宏、头文件路径、C++20 与警告选项，去掉目标文件及依赖文件输出，改为 `-fsyntax-only`：原始单线程 **PASS**；候选单线程 **FAIL（R1）**；候选多线程 **PASS**；候选多线程加 `-DPROFILE_MEMORY` **PASS**。这一检查只验证该翻译单元，不代表完整单线程构建通过。
2. 在候选构建目录运行 `timeout 20 ./test-z3 small_object_allocator object_allocator`：**2 passed, 0 failed**。这覆盖已有分配器回归，不替代全量 Z3 回归。
3. 对现有 `z3-memory-counter-bench` 显式设置候选目录的 `LD_LIBRARY_PATH`，`ldd` 确认实际加载该目录的 `libz3.so.5.4`。32线程、每线程10万次真实 C API 读取全部一致：单线程0.000400101秒，并发0.00262867秒，基准自检 **PASS**。它没有并发分配者，只能证明固定计数下的读取一致及局部争用改善。
4. 既有 `z3-memory-counter-red.json`／`green.json` 记录并发0.118276秒→0.00192059秒。本轮独立复跑支持局部改善；这些数值不证明整条 clause 提速，也不证明整条求解完成。

另核实：`test-z3 memory` 虽退出0，但 `memory` 未注册在现有测试入口；该命令没有运行 `src/test/memory.cpp`，不能登记为内存上限或 OOM 验证通过。本轮上限检查结论来自逐行比较与锁内数据流核查，未做动态 OOM、ThreadSanitizer、跨平台或完整 Z3 测试。

## 主agent同轮修复与复验（独审后补记）

R1已按审查建议将getter改为隐式读取`long long r = g_memory_alloc_size;`，多线程仍为默认seq_cst原子转换，单线程为普通读取。实际同一翻译单元单线程修前exit1、修后exit0；多线程与PROFILE_MEMORY语法检查均exit0。Release重建exit0（4.35秒）；分配器既有2项与真实C API并发读取基准通过。证据为实测`z3-atomic-r1-checks.json`及对应日志，补丁已更新。没有扩大到更新锁、上限检查、求解参数或算法。依用户“同轮修复后不反复审查”的规则，此处记录主agent复验，不改写上面的独立审查原结论。

候选已可用于后续隔离对照；2026-11-11新决定要求先用官方Z3恢复普通批量，故未部署到活动运行、未修改现用安装。将在批次空档或Claude确认后再切候选库做F64／FWVV对照。
