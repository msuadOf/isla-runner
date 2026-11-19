## 无 SMT 内存归因

**结论：本次观测的主体是 Rust 区域合并历史的深复制。** 同一冻结 `--no-smt` LOAD 在约 91.63 秒的快照中，RSS **32.959 GiB**，估算 Rust 存活分配 **31.002 GiB**、Z3 **0.579 GiB**；其中 **24.569 GiB** 的分配栈经过 `RegionMergeRecord::clone`，其子集 **24.370 GiB** 还经过 `GuardedRegisterRead::clone`。活动任务、队列、已保留终态数量不变时，循环结束后下游区域继续复制已膨胀的历史，内存仍快速上涨。优先方向是共享不可变合并历史及其读取载荷；本轮只描述，不实施修正。

这是对历史 64 GiB OOM 的机制归因，**没有在 64 GiB 时刻取得堆快照，不能把下面比例直接乘以 64**。本轮数据足以确定已观测阶段的主因，不追加至 OOM。未生成完整 DAG、未做 judge，不签 LOAD/STORE ≤2h。

### 受测条件与预算

工作树 `.worktree/isla-no-smt-20261117`，分支 `fix/fullsym-no-smt-20261117`，HEAD `bf1ef7a2`；使用上轮修订版冻结程序 `raw/no-smt-20261117/inputs/isarch-final`，不是重新构建的主线程序。沿用原 `rv64d.ir`、`raw/merge-iterate-20261116/inputs/current.toml` 和 defer／见证快路／lazy 旧分支配置，T32、本机 `public-Super-Server`，独立 64 GiB scope、swap=0。旧分支所需环境开关保持原值，没有新增 Isla 环境变量／flag，也没有改配置或模型。Z3 官方 d6c9b4fbb／5.4.0，gperftools 2.18.1。

| 探针 | 程序墙钟／逐路径预算 | 包装 | scheduler 外限 | 结果 |
| --- | --- | --- | --- | --- |
| 精确堆剖析 | 60s／60s | 70s | 120s | 约 60.7s 收尾；约 0.5 GiB 存活堆，尚未到热点，观测开销过大 |
| 存活分配采样 | 100s／100s | 110s | 130s | 约 105.8s 确认退出；10 份快照，最后完整堆快照 91.63s，进程末次 RSS 45.990 GiB |

首档提交前已记录预算；精确 profiler 数据不足后才按简报升到 100s，并改用 tcmalloc 内建 `TCMALLOC_SAMPLE_PARAMETER=524288` 的存活对象采样。每约 10s 由外部共享库调用 `GetHeapSample`，同时读分配器属性、`/proc/self/status`、`smaps_rollup`。这避免精确 profiler 对每次分配记录全局栈的高开销，无需触发简报第 3 步的 Isla 源码补充诊断。没有开展生产修改，未重跑区域／去重测试，也不继承其历史 PASS 为本轮新增结果。

另有两次启动问题：第一次缺本机输入链接，返回 127、没有执行程序；第二次外部 observer 请求此版本不支持的 `tcmalloc.metadata_bytes` 属性，启动即 abort／134。已去掉该属性，明确改从 `GetStats` 读取 metadata；没有静默回退。以上失败均保留，不计作模型失败或性能样本。两个有效探针各一次，只在本机执行。

复现入口是原生 scheduler，任务和冻结参数完整保留在 [task-100s.json](raw/nosmt-memory-20261118/task-100s.json)、[batch-100s.json](raw/nosmt-memory-20261118/batch-100s.json)、[launch-100s.sh](raw/nosmt-memory-20261118/launch-100s.sh)。在准备与任务映射相同的本机链接后，用 `scheduler/scripts/run_remote.py --config <本任务scheduler-local.conf> --batch <batch-100s.json> --run-dir <新目录> --queue-depth 1 --continue-on-error --continue-on-timeout` 提交。分配器环境只用于外部诊断；没有修改共享 scheduler 配置或资源覆盖。

### RSS 与堆对账

以下为 **91.63s 同批快照**，百分比分母为 RSS 32.959 GiB。采样数据按 gperftools `heap_v2/524288` 的概率 `1-exp(-对象大小/采样间隔)` 校正；只计存活分配，累计分配不用来对账。互斥分类按分配栈确定；“合并记录／读取足迹向量”保留其范围，未冒充逐对象类型认证。

| 类别 | GiB | 占 RSS |
| --- | ---: | ---: |
| 合并记录载荷深复制 | 24.569 | 74.54% |
| 合并记录／读取足迹向量 | 1.954 | 5.93% |
| 其它表达式复制 | 0.347 | 1.05% |
| 其它事件复制 | 0.004 | 0.01% |
| 其余 Rust 分配 | 4.128 | 12.52% |
| Z3 堆 | 0.578 | 1.76% |
| RSS 减采样存活堆的净差 | 1.379 | 4.18% |

Rust 合计 31.002 GiB，占采样存活堆 98.17%、RSS 94.06%；Z3 占采样存活堆 1.83%。上表的 `GuardedRegisterRead::clone` **包含在**合并记录载荷中，不能再加一次。它携带 `value`、字段访问路径和守卫，深复制不限于守卫表达式。其余 Rust 包含状态 HashMap／值、IR 和栈深上限下未归入明确子类的分配，不能全部判为无用数据。事件缓冲／保存点在其它表达式、事件、容器类别中有贡献，但不是本窗口已识别的主体。

分配器全量计数同时提供另一本账：

- `current_allocated_bytes` **31.930 GiB**，采样总量 **31.581 GiB**，相差 **-1.096%**；10–92s 非空快照的误差在约 -2.49% 至 +2.75%，分配并发使各观测也不是原子快照。
- 空闲 page／central／thread／transfer cache 合计 **1.937 GiB**，其中 central cache 约 1.833 GiB、pageheap 0.078 GiB；metadata **0.204 GiB**。这些是分配器持有的映射容量，**不能全记为已驻留碎片**。
- 分配器未释放映射加 metadata 为 **34.071 GiB**；进程 RSS 为 **32.959 GiB**，净差 **-1.111 GiB**。这是未驻留映射页扣除栈、文件等其它驻留页后的净值；`smaps_rollup` 的文件页约 0.021 GiB、swap=0。没有完整逐映射驻留扫描，不能再把净差唯一拆成某个 arena 或 profiler 开销。
- 可核对的等式：**31.581 采样存活堆 + 0.350 采样／分配尺寸差 + 1.937 分配器空闲容量 + 0.204 metadata − 1.111 映射与 RSS 的净差 ≈ 32.959 GiB**。约 0.001 GiB 的余差来自读取期间并发变化／取整。RSS 减采样堆的 1.379 GiB 已在上表单列，没有全部强行分配给碎片或 Z3。

因此，本窗口不是几十 GiB 的 Z3 AST／Context 持续增长，也不是分配器保留占主导。Z3 初始化的 Context 固定开销占其大部，71–92s 内 Z3 仅约 0.570→0.579 GiB，而 Rust 从 5.813→31.002 GiB。

### 随时间和工作量的增长

| 进程时间 s | RSS GiB | Rust 存活堆 GiB | Z3 GiB | 记录载荷复制 GiB |
| --- | ---: | ---: | ---: | ---: |
| 10.00 | 1.302 | 0.667 | 0.557 | 0.173 |
| 20.10 | 2.388 | 1.673 | 0.562 | 0.669 |
| 30.17 | 3.393 | 2.566 | 0.565 | 1.147 |
| 40.32 | 4.461 | 3.696 | 0.567 | 1.721 |
| 50.46 | 5.311 | 4.465 | 0.567 | 2.099 |
| 60.65 | 6.018 | 5.232 | 0.568 | 2.530 |
| 70.88 | 6.685 | 5.813 | 0.570 | 2.825 |
| 81.12 | 16.725 | 15.129 | 0.577 | 11.378 |
| 91.63 | 32.959 | 31.002 | 0.578 | 24.569 |

![内存归因及返回前沿记录增长](raw/nosmt-memory-20261118/memory-attribution.png)

**任务数与保留终态不是本窗口的增长自变量。** 历史零 check／64 GiB OOM 运行的 15–106s 快照中：活动任务始终 32，resident 始终 82 条／约 0.017 GiB；30s 后队列 census 始终 239 项／约 0.051 GiB，RSS 从 5.855 增至 63.081 GiB。历史末次活动帧／checkpoint／solver 容器分别约 2.206／0.422／0.318 GiB。队列 census 与活动样本最大约 15s 旧，且逻辑分账会重叠，不能将这些数相加当作精确 RSS。

本轮采样运行相同：30s 后活动 32、队列 census 245、resident 81 条／0.0165 GiB，后续仍固定；末次 RSS 45.990 GiB，但活动帧逻辑估算仅约 2.177 GiB。源码 `executor/stats/memory_stats.rs` 的 `records_bytes` 确实递归计记录载荷，不能说“完全没统计合并记录”；缺口在于它只取抽样帧，明确排除 **region work-stack frames**、调用闭包等对象，且有采样时效。堆栈中大量尚存活的中间帧／历史复制不在那一份活动帧 census 内。

32 个循环调用都完成 64 轮提交，提交探针时间为 71.509–81.013s。每个调用有 63 次前沿折叠，对相同折叠序号取 32 调用中位数，`r=1..63`：

- 返回前沿记录数 **`10r² − 6r + 21`**，二次拟合 R²=1，线性仅 0.9383；首项 25、末项 39333。这是**记录条目重复累积的二次增长**，不是独立 DAG 节点数。
- 继续前沿记录数 **`20r + 22`**，线性 R²=1，42→1282。
- 保存声明项与缓冲事件计数近似线性，R² 约 0.99945／0.99998；断言表达式展开树节点近二次，R² 约 0.99999994。声明项／事件个数不能代表其递归载荷字节。
- 64 轮结束后仍快速增大：81.12→91.63s，Rust 15.130→31.002 GiB，记录载荷复制 11.378→24.569 GiB；两者增量中约 **83.1%** 直接归到记录复制。此时轮号已不能解释继续增长，下游区域持有／克隆相同历史是对应的分配栈证据。

RSS 对活动数／resident 数的线性系数在本窗口不可识别，因为它们基本是常量；没有杜撰拟合。Rust 对时间的线性 R² 仅 0.648，二次 0.882，是明显分阶段加速曲线，不能据此宣称渐近指数增长或外推完整运行内存上界。轮次曲线、队列数和堆快照有各自时钟，未把非同时的 census 强配为逐字节对象寿命。

### 源码机制与最小通用修正方向（未实施）

本次源码事实限定在 bf1ef7a2 冻结线：

1. `isla-lib/src/executor/frame.rs` 的 `LocalFrame::clone`、`freeze_frame` 等直接深复制 `region_merge_records: Vec<RegionMergeRecord<B>>`；共享 `local_state: Arc` 不会共享这份 Vec。
2. `merge_record.rs` 的记录与 `GuardedRegisterRead` 派生 Clone，内部包含 `Vec`、`HashSet`、`Val` 和 `Exp`，都会随记录复制继续分配。
3. `region_merge.rs::merge_states` 把左右臂相对 base 的记录后缀逐项 `cloned()` 后追加。`fold_loop_exit` 合并 previous 和 next；代码明确允许两前沿带着先前轮次的共同记录，重复后缀只改新 ID，并没有共享载荷。上述二次条目数正是当前真实窗口的实测结果。
4. 后续 `try_region`／`execute_region` 的帧与区域中间状态继续继承这段历史。关闭记录输出不等于没有这些记录；resident／path-cache 和合并枚举也会消费记录，所以不能直接删掉它们或删守卫来省内存。

**最小方向：把已经完成的合并历史前缀变为不可变共享段，帧与循环前沿只持有前缀引用及本臂新增后缀；读取值／访问路径／守卫载荷也共享。** 需要改父记录／臂／ID 时，只复制小的出现位置元数据或新增映射，保留各臂的条件和记录出现次数。仅将整个 Vec 包一层 `Arc` 后继续 `make_mut`，仍可能每次修改都深复制完整历史，不能算已解决。必须保持事务回滚、作用域、父子关系、读取顺序及缓存／枚举语义；通用实现不按模型、函数名或源码位置特判。次要方向是对重复守卫表达式共享不可变节点，但证据不支持先花精力换 allocator 或回收 Z3 Context。

修复后的最小验证应按固定轮号／固定历史条数比较 live heap 与记录副本数，再补有限 rollback／guard／path-cache／judge 检查。这里只列方向，未实施、未声称收益或正确性 PASS。

### 验证、退出与剩余范围

完成的验证是堆数据格式／分配栈映射／互斥分类求和、概率校正与分配器计数对账、轮次和记录曲线、逐请求退出核对。地址映射使用 ELF 的统一加载基址；Rust 的可执行段比文件 offset 多一页，已按整个镜像基址解析，避免把栈错归到邻近函数。未提交大型中间 JSON，只保留汇总、栈代表和原堆快照在本任务 raw 目录；原始输入／二进制仍引用上轮，不另行复制或重算哈希当门槛。

4 个 scheduler 请求全部 `execution_confirmed=true`，进程组为空、scope inactive／ControlGroup 为空，未触发 scope OOM、无本路在途。100s 探针返回 137 是既定墙钟 TERM 后 kill-after 的收尾；GNU time 记录约 105.4s、RSS 峰 45.947 GiB，末次程序 MEMORY_STATS 45.990 GiB（读取边界不同）；scope journal 仅正常消费结束、Result=success，不能把 137 写成 OOM。包装层／scheduler 保留真实非零结果，未伪装为完整 DAG 成功。

未验证：历史 64 GiB 时刻的精确对象分账、STORE 内存构成、默认 allocator 与 tcmalloc 的性能差、逐对象引用寿命／映射驻留明细、共享历史修正的正确性和实际收益、完整 DAG／judge／两小时目标。采样器仍有观测开销，不能拿本轮墙钟与历史直接算加速比。

证据：[对账与拟合](raw/nosmt-memory-20261118/summary.json)、[对账 CSV](raw/nosmt-memory-20261118/accounting.csv)、[历史 census](raw/nosmt-memory-20261118/historical-memory.csv)、[本轮 census](raw/nosmt-memory-20261118/current-memory.csv)、[轮次增长](raw/nosmt-memory-20261118/round-growth.csv)、[代表分配栈](raw/nosmt-memory-20261118/load-100s-sampled-heap.json)、[工具与受测版本](raw/nosmt-memory-20261118/provenance.json)、[退出审计](raw/nosmt-memory-20261118/exit-audit.json)、[scope 日志](raw/nosmt-memory-20261118/scope-journal.txt)。分析脚本 `analyze-heap.py`、`summarize.py` 与外部 observer 源码均在同一 raw 目录。没有修改 Isla 源码、基础配置、Sail 模型或其它工作树，没有 Git 暂存／提交／合并／push。
