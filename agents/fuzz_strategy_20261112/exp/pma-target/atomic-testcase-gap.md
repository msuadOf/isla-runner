# C：前置 LR 的缺口和最小改法

本轮不实现。指定起点 Isla `56bae3f2` 的 Rust fuzz 入口没有 testcase 汇编生成器或前置指令机制：`src/isarch/fuzz/difftest.rs:run` 把样本写成 certified.jsonl，再用 Command::new("python3") 调 worker；它不生成汇编。当前独立分支只继承该入口，不合其他特性、不改历史 Python。调查没有把 Python 的历史行为当成 Rust 当前生成规则。

最小后续改法须落在 `src/isarch/fuzz/`：

1. 接入 Rust testcase 生成器时，增加“前置指令序列”，放在陷阱／翻译／PMP／内存初始化完成、被测 SC 之前。输入从样本的保类型 `pre_registers.reservation_valid`（bool）和 `reservation_addr`（物理地址位宽）读取；根据被测指令解码判定 SC 及 W/D 宽度，不靠 con 标志。
2. 有效位为 false 不插 LR。为 true 时插同宽 LR，地址必须落在 reservation_addr 对应集合中；默认精确地址，香山集合为 64 字节。物理前态地址不能直接当作 LR 的虚拟地址，须沿现有地址翻译／页表构造找到可用映射。
3. 在生成前按同版模型检查前置 LR 的自然对齐、完整宽度的 PMA/PMP、页表、可读性与 reservability；设备／不可 reserve 区不能硬插。不满足时明确拒绝生成该 testcase 并记录原因，不能改样本期望结果去凑。有效但与 SC 地址不同的情况也要保留，用另一集合内的合法 LR 建立状态。
4. 使用生成器已有临时寄存器机制；LR 结果写 x0，LR 地址寄存器须在 LR 前准备且不破坏被测 SC 的前态。恢复借用的寄存器／scratch、建立 SC 的最终特权状态时，不得发生 trap 或取消 reservation。LR 与 SC 之间不执行潜在 fault 的访存；若跨特权切换会取消，必须在最终上下文执行 LR。
5. 开启单步 observer：前置 LR 若 trap，立即作为 testcase 准备失败；不能让陷阱处理后继续 SC。核对实际 LR 建立的物理集合与要求的前态，并保证对照模型也执行同一前置序列。
6. TDD 最小集：SC.W／SC.D 的有效匹配、无效、有效不同集合；同一 block 不同地址；LR 本身不对齐／不可读／不可 reserve；scratch 与 SC 源／目的寄存器冲突；分页 LR 的 VA≠PA。先做生成与模型重放，再做一条硬件 smoke，不跑 campaign。

B 的单指令模型现在能表达这些前态，并不表示既有差分入口已经能在硬件上建立它们。带有效 reservation 的 SC 样本在 C 补齐前不能宣称已完成硬件 testcase 验证。本轮未运行 emu。
