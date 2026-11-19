# SC：区域不允许 + 无 reservation 时谁先报（只读调查结果）

（Codex 会话只读，未能写文件；本文由 Claude 根据 `codex-sc-order.log` 末尾的最终报告整理，证据行号以该日志为准。）

## 结论
- 香山（`3f20ac89e`）：SC 经 `s_pm` 区域检查，被 `atomic=false` 拒绝后直接 `s_finish`，报 cause 7，**不会进入判断 reservation 的 DCache 路径**（reservation 匹配在 `MainPipe.scala:697–700`）。NEMU 用现有探针独立复核：`0x38004000` 的 SC.D 报 cause 7、目的寄存器未写。
- 标准（riscv-isa-manual `facc5459`）：Zalrsc 写明 “No SC.W instruction shall retire unless it passes memory permission checks”；PMA 违例精确陷入为 access fault；PMP 章节点名 store-conditional。**标准不规定内部先后，但限制最终可见结果：不能因为无 reservation 就跳过权限错误直接返回 1。**（“UNSPECIFIED”只针对页表 D 位等隐式访问副作用。）
- Sail（`12ce9bba4`）：`vmem_utils.sail:208` match 不匹配时仍调用 `phys_access_check(StoreConditional,…)`，与香山一致；match 为真的写回路径丢 `StoreConditional`（既知缺口，不归为实现自选）。
- 差分测试建议：保留“区域不允许 + 无 reservation → cause 7”用例，不单列为实现自选差异。

## reservation 建模（附带调查）
- Sail 把四个接口交给模型外：`load_reservation(paddr,宽度)`、`match_reservation(paddr)`、`cancel_reservation()`、`valid_reservation()`。
- Isla 里 `ir.rs:1377` 把这些 extern 替换成 `PrimopReset` 时**丢掉调用参数**，`config.rs:1362` 对 undefined 每次新建符号值，所以仅改 TOML 无法让 match 与地址关联，**必须生成新 IR**。
- 最小方案：在 Isla 用的顺序模型里用普通函数替代四个 extern，增加 `reservation_valid`、`reservation_addr` 两个状态；加入 RISC-V target 的 `reg_list`，复用 `setup_pre_state` 的符号化、前态记录、导出和 judge（`[symbolic_registers]` 路径不支持 bool）；比较粒度按集合掩码（香山按 cache block，`get_block_addr`）；testcase 在被测 SC 前用真实 LR 建立 reservation。
