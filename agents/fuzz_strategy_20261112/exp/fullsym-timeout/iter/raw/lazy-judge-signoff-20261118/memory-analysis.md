# resident 内存只读分析

## 结论

本轮 96GiB 开启侧没有进入 resident 恢复或 judge：包装 310 秒到期时仍在探索，不能验证扩大内存是否解决历史 judge OOM。新运行采样 RSS 峰 5.307GiB，scope 峰 5.340GiB；历史开启侧 28.041GiB 是 OOM 前最后可读进程峰，实际峰上界仍未知。

源码确认：每条保留路径先持一份 checkpoint/样本路径/区域记录；进入 resident 后，每条路径还各持一份恢复后的 native solver。checkpoint 不保存活动 solver 或延迟 guard AST 栈。历史总内存较大不能直接解释成每路径占用更大。

## 受测源码

只读 `.worktree/isla-lazy-z3-scope-20261117`，HEAD `96549e16`。本轮沿用原冻结程序，没有重新构建；源码与冻结程序的来源关系沿用既有 `source.json`，本次没有把当前 HEAD 当作新的二进制一致性证明。位置如下（均以该工作树为根）：

- `src/isarch/exec.rs:2025–2046`：完成路径构造 `ResidentPath`，保存 `checkpoint(&mut solver)`、`SamplePath`、区域记录、签名等，放入共享 Vec；整个 `start_multi` 返回后才开始 resident。
- `src/isarch/resident.rs:17–23`：`ResidentPath` 没有 Solver 字段；checkpoint 与样本/区域记录独立保存。
- `isla-lib/src/smt.rs:213–218`：Checkpoint 只有 num、next_var、`Arc<Option<Trace>>`。克隆 checkpoint 共享执行记录链，不是复制整个 Z3 solver。
- `isla-lib/src/smt.rs:3404–3408`：checkpoint 要求 transaction_depth=0，清掉最近事务提交缓存，再给执行记录创建 checkpoint。因此不能说“每个 checkpoint 还持有尚未结束的 lazy guard AST/缓冲断言栈”。最终已提交的断言/定义仍在执行记录中，不能把它们漏掉。
- `src/isarch/resident.rs:61–81`：每个 worker 创建一个 Context；把分配到的所有路径逐个 `Solver::from_checkpoint`，全部放进 restored Vec。T32 为最多32个 Context、每条路径一个 native solver，同一 worker 的 solver 共用 Context。
- `isla-lib/src/smt.rs:2964–2995`：从 checkpoint 新建 solver，并重放执行记录中的事件；`smt.rs:2374–2413` 初始化 deferred_region_queries=false、deferred_assertions=None，事务缓冲、条件栈和 savepoints 为空。恢复时没有原活动 lazy AST 栈的副本。
- `src/isarch/resident.rs:84–99,133–159`：先让所有路径判 sample0，再让所有路径判 sample1；restored Vec 一直活到本批次结束。路径即使已经拒绝一个输入，它的 solver 仍然保留。
- `isla-lib/src/executor/samples.rs:467–525`：judge 用事务绑定前态、check、生成后态并做唯一性验证后回滚；`smt/transaction.rs:80–83` 要求 deferred_region_queries=true 才启用 lazy scope。恢复的普通 judge 不满足这个条件，因此不能把历史增长直接归因于 judge 在保留 lazy 条件栈。
- `isla-lib/src/smt.rs:1778–1786`：Solver drop 减少 native solver/model 的引用。只回滚输入绑定并不等于释放整个 solver；Z3 求解内部状态和 Context/分配器的存储也不能按 Rust 容器大小估计。

历史日志显示恢复前 RSS 约4GiB、判定期间达到24–28GiB，结合全部 solver 同时存活这一事实，支持“恢复后多 solver 及求解内部存储同时驻留”是优先调查对象；没有 native heap 按对象归因，不能给 solver/AST/缓存各自分配精确字节数，也不能宣称泄漏。

## 历史每路径均摊

采用两侧现有完整日志中的最大 VmHWM，再除各自 SAVED 的路径数；详见 `historical-memory-comparison.json`。这是全进程峰的均摊，包含共享 IR、Context、分配器等，并不是单个路径对象大小。

| 历史侧 | 路径数 | 已采到进程峰 GiB | 进程峰/路径 MiB | resident 逻辑量 GiB | resident 逻辑量/路径 KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 关闭 | 1419 | 23.810760 | 17.182677 | 0.730374 | 539.713 |
| 开启 | 1923 | 28.041336 | 14.932048 | 1.076809 | 587.164 |

已采到的全进程峰均摊是开启侧约少2.251MiB/路径（约13.1%），没有支持“开启侧每路径多占内存”的结论；开启侧路径数多35.5%，且在 OOM 前截断、判定进度不同，不能据均摊反推内存效率提升。逻辑保留量均摊约增加47.45KiB/路径（8.8%），但它不包含 Z3 不透明存储，也不能解释约28GiB的进程峰。

## 最小通用方案（只描述，未实施）

优先把 resident 的循环顺序改成路径/小批次在外、两份输入在内：每个 worker 每次只恢复一条路径，依次调用原有 judge_only 判完全部输入，然后释放 solver，再处理下一条。仍遍历全部路径，所有 worker 继续共用同一个 SampleChecker；接纳计数、重复接纳拒绝、guard_unique、post_unique 和输出逻辑全部沿用。这样最多同时存活约 T32 条恢复 solver，而非全部 N 条。记录每输入总耗时/CPU及跨路径接纳计数需要调整汇总方式，不能保留原逐输入屏障后误报计时。

如果同一 Context 保留大量已失去引用的存储，采用有界小批次并在批末一起销毁 solver 与 Context；此时也可逐步消耗原 ResidentPath，释放不再需要的样本和记录。执行记录中的 Arc 共享仍按最后引用释放，不保证立刻等量降低 RSS。该方案不改前态、模型、PMP或判定公式。

本轮没有为“与输入无关”设计新过滤器。只有现有接口能提供已证明安全的拒绝条件，才能在完整恢复前跳过路径；不能用近似特征、哈希或未验证预筛来少判路径。后续选项是独立任务实现上述有界恢复，或明确授权更长的单次观察窗口；本轮不实现、不重跑。
