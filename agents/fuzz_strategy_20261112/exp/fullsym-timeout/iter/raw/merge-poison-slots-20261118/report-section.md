## 联合体未激活槽合并与 register_sequence

`merge_poison_slots` 已在独立候选 `37f56282` 实现，默认关闭。还原 IR 的 120 秒对照中，`translateDataAddr` pc 53 的首发 `union_payload` 降为 0，LOAD 原有 42 次，STORE 原有 24 次。开启后窗口内的任务和已结束区域根也减少，因此成功率按各自已结束的根计，固定工作量下的加速幅度仍未测。

### 原因与合并规则

`translateDataAddr` 的 `Some(e)` 臂直接返回 `Err(e, ())`。`None()` 臂写入 `$1 = Ok(paddr, ())` 后返回。`return` 在两臂均已初始化。实际被拒绝的槽是 `$1`，在提前返回臂仍为 `UVal::Uninit`。原合并器在 `ddddefc8` 的 `region_merge.rs:1207–1215` 为它构造符号联合体，并为每个候选标签初始化载荷。动态宽度位向量 `%bv` 类型未提供位宽，`primop_util.rs:792` 生成 Poison。成功臂已持有符号 BV64，位宽比较在 `primop_util.rs:833` 拒绝这对值。拒绝经 `primop_util.rs:876–879` 标为 `IncompatibleUnionPayload`。 [实施前定位与原始证据](raw/merge-poison-slots-20261118/location.md)

候选复用完整控制流和活跃性数据，只有旧内容在被读前必然被完整覆盖、重建或随帧结束，才跳过普通局部槽的内容合并。槽位和类型仍在，后续赋值照常命中该局部槽。对于实际包含 Poison 的联合局部值，先证明臂守卫内相应标签不可能匹配，再证明下游每次读取经该构造子的匹配分支。既有合并随后取另一臂的活动载荷，标签仍按臂条件组成 ITE。无条件解包、槽位逃逸、地址可能被引用或证明不足时保留原严格规则及拒绝计数。寄存器、全局槽和逃逸的返回值沿用严格规则。有、无 Z3 共享结构判定和合并逻辑。TOML 入口是 `[execution_limits.path_merge]` 的 `merge_poison_slots`，CLI 为 `--merge-poison-slots=true/false`。

### 还原 IR 对照

同一探针二进制 `fca69a8a` 在指定树中临时合并候选 `37f56282` 与整合第二轮 `aac06dcc`。本机 T32、PMP=64、无 SMT、步数与嵌套深度不限、逐路径 1200 秒。程序／调度外限依次为 30／45 秒、120／135 秒。八个窗口最后记录的求解检查数均为 0。统计范围是访存调用内的最外层区域根，截止时尚在进行的根不计入成功率分母。

| 程序窗口 | 指令 | 关闭时成功／结束 | 开启时成功／结束 | pc 53 首发 `union_payload` 关 → 开 |
| --- | --- | ---: | ---: | ---: |
| 30 秒 | LOAD | 86／128（67.19%） | 86／128（67.19%） | 0 → 0 |
| 30 秒 | STORE | 20／44（45.45%） | 20／44（45.45%） | 0 → 0 |
| 120 秒 | LOAD | 310／394（78.68%） | 100／142（70.42%） | 42 → 0 |
| 120 秒 | STORE | 197／295（66.78%） | 66／110（60.00%） | 24 → 0 |

LOAD 的 42 次包括 28 次后代与 14 次根自身。STORE 的 24 次包括 16 次后代与 8 次根自身。每组关闭侧还各记录了 3 条 `$1` 原始槽明细，开启侧均为 0。LOAD 120 秒开启后只剩臂执行阶段首发，`satp_mode_width_forwards` pc 21 的 `exit` 28 次，`translationMode` pc 63 的 `region_escaped` 14 次。STORE 开启后臂执行 24 次，主要是同一 SATP 宽度分派的 `exit` 16 次。其余首发为 `vmem_write_addr` pc 135（`sys/vmem_utils.sail:246:21`）准入阶段 `state_effect` 12 次，以及 `clint_store` pc 92 后代状态合并阶段 `register_sequence` 8 次。STORE 的 `state_effect` 在关闭侧已出现 8 次。 [逐根首发、截尾和原始统计](raw/merge-poison-slots-20261118/analysis.json)

120 秒的最后运行快照中，LOAD 提交任务 108 → 66，保留终态候选 7 → 7。STORE 提交任务 103 → 36，保留终态候选 34 → 12。八项均按程序限时以 124 退出，调度确认全部结束，无执行错误或 RSS 终止。进程峰值 RSS 约 5.40 GiB。LOAD 关闭侧尾部有一条截断 JSON，按已配对的根起止统计。此对照未产出完整 clause 的 DAG，终态候选数量不能用于认证覆盖。 [预算与配置](raw/merge-poison-slots-20261118/budgets.md) · [调度退出记录](raw/merge-poison-slots-20261118/scheduler-results.json)

### PMP=2 两输入 judge

STORE 的终态候选数变化，触发一次有限语义对照。采用欠账验证的原 IR、TOML 和两份固定 LOAD 输入，沿用已验证的默认递归短窗，设置 `--merge-poison-slots=true`。本机 T32，逐路径 30 秒，程序／外限 120／135 秒。选择默认递归短窗是因为欠账验证的 defer/lazy 模式在本机耗时约 600 秒，超出本轮预算。

35.12 秒结束，恢复 9 条路径，完成 18 个路径与输入的绑定。样本 0 未接纳，样本 1 只接纳一次，后态及守卫赋值均唯一。与历史欠账验证逐字段比较，前后态寄存器、访存、返回值及其余语义字段全部相同。Sample 内部的路径签名有变化，外层路径签名、守卫顺序、向量和赋值也不同，守卫数为 87 对 99。调度确认退出 1，探索摘要为 `partial`，含 6 条逐路径超时。有限签收范围是这两份 LOAD 输入和已收集的路径，120 秒 STORE 的全域等价仍未验证。 [逐字段比较和运行摘要](raw/merge-poison-slots-20261118/judge-pmp2/comparison.json)

### register_sequence 的原因和待选方案

`clint_store` pc 92 对应高半字 `mtimecmp` 的地址和宽度检查。高半字臂先读改写 `mtimecmp`，再进入 dispatch 读 `mip.bits`。后续的 `mtime` 子臂先写或读改写 `mtime`，到 dispatch 时先读 `mip.bits`，再读原 `mtimecmp`。按前态足迹过滤和去重规则，这两臂形成 `mtimecmp → mip.bits` 与 `mip.bits → mtimecmp` 的共同读偏序环。日志里的统一标签未携带边，具体读环由还原 IR 和访问算法重建。

建议在递归中显式复用平铺的 `ordered_events=false` 语义，保持各臂内部执行和 SMT 定义顺序，用完整守卫记录前态读足迹和后态写出。按寄存器分别校验也是可选方案，会移除跨寄存器顺序边，需要另行约定事件消费者的语义。两种方案都可能改变路径缓存事件次序、DAG 守卫和路径签名。judge 和 `--check-samples` 要验证接纳与前后态等价，依赖精确事件顺序的消费者需要保持有序配置。本轮保留原校验，方案待决。 [访问细节、风险和消费者清单](raw/merge-poison-slots-20261118/register-sequence.md)

### 回归和交付

先写失败测试，死槽和 guarded Poison 两项复现原拒绝，最终四项新增测试全部通过。串行和 8 线程区域组各 128 通过、5 项既有忽略。嵌套失败组 7 通过、6 项既有忽略，去重 24、共享历史 5、配置 67、区域 CLI 7 通过。格式、Git 空白检查和整合探针 release 构建通过。九项调度请求均已确认退出。指定工作树已切回 `perf/merge-poison-slots-20261118`，干净。 [验证命令与日志](raw/merge-poison-slots-20261118/validation.md)
