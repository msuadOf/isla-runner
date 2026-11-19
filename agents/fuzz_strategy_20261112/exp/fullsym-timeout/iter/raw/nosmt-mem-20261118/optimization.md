# 归因后的单项内存优化

10分钟堆快照 19.36 GiB，终态收集的 to_vec 数组约 15.18 GiB，continuous flat 约 0.93 GiB。addr2line -i 将被内联的 to_vec 指回 exec.rs:2067。该结构是已有合并记录的位置元数据连续副本，读取载荷已共享；不是旧版本的读取载荷深复制。

沿用 MergeHistory，LocalFrame::region_merge_records 返回其共享历史引用，终态直接 clone 历史根。SamplePath 的读取守卫遍历和统计自然使用分段迭代；ResidentPath 持有同一历史。真正需要切片的 judge 等入口沿用原 Deref 连续视图，缓存格式不变。一次只做此项内存优化。

附带修复：try_region 在私有 candidate_frame 上推演，只有出口义务及可行性通过、solver commit 后才发布帧；拒绝时原帧未变。旧代码在 finish_region 后会先发布帧、再拒绝并回滚 solver。红测证明出口拒绝后 pc=4（预期0），该问题可留下已撤销声明的符号。

性能对照沿用同一 baseline 冻结二进制前5分钟（load-long）；候选5分钟同 allocator／采样／T32／配置，程序300s，包装330s，scheduler360s。对照仅短窗，不推断完整 LOAD/STORE 可在80 GiB内完成。
