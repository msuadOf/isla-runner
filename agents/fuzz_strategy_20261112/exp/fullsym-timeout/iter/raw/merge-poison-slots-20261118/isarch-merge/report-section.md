### 并入最新 isarch

**可合入 isarch（开关缺省关闭）。** 最终候选为 `perf/merge-poison-slots-20261118@fe60a503`。先合并 `f983744c`，保留 `0bc1af75` 的共享核心和内层拒绝局部化，解决三处冲突后得到 `5961614e`。准备构建时主线推进至 `bebb68fd`，继续同步并在该版本单独构建对照基线。候选没有并回 `isarch`。

递归和平铺都经 `finish_arrivals` 到 `region_engine.rs` 的 `merge_states`。Poison 槽判定只接在该共享的局部状态合并点，保留上游的片段保留与拒绝计数。新增回归复用 `strategies()`，覆盖递归、平铺有序和平铺无序，比较返回关系和覆盖，并确认无条件解包仍产生错误。寄存器读写次序规则沿用上游，`register_sequence` 的放宽由平铺合并任务负责。 [验证命令、版本和日志](raw/merge-poison-slots-20261118/isarch-merge/validation.md)

- **回归通过。** 串行和 8 线程区域组各 152 项通过、5 项既有忽略。内层合并失败组 13 项全部通过。有限域 5、去重 24、共享历史 5、配置 69、区域 CLI 7 项通过。两版 release、格式和 Git 空白检查通过。
- **默认关闭对照通过。** 同一本机、T32、同一 IR 和 TOML，以 `ITYPE/0x00000013` 比较 `bebb68fd` 与 `fe60a503`。两侧退出 0，各输出 1 条、48,948 字节，经 `cmp` 逐字节一致。逐路径 30 秒，程序／调度外限 40／60 秒。 [字节对照](raw/merge-poison-slots-20261118/isarch-merge/default-comparison.json)
- **PMP=2 两输入有限签收通过。** 使用最终候选、默认递归及 `--merge-poison-slots=true`，复用前轮 IR、配置和两份 LOAD 输入。本机 T32，逐路径 30 秒，程序／调度外限 120／135 秒。42.43 秒结束，9 条路径对两输入的 18 次绑定均完成。样本 0 未接纳，样本 1 唯一接纳，后态和守卫赋值均唯一。与欠账验证的前后态、访存、返回值和其余语义字段逐项相同。路径签名和守卫记录有变化，守卫向量长度为 87 对 99。探索仍为 `partial`，有 6 条逐路径超时，程序退出 1。签收范围限于两份输入和已收集路径。 [逐字段比较](raw/merge-poison-slots-20261118/isarch-merge/judge-pmp2/comparison.json)

三项调度任务都已确认退出，指定工作树干净。 [调度记录](raw/merge-poison-slots-20261118/isarch-merge/scheduler-results.json)
