# 实施前定位与方案

以 Isla `ddddefc8`、整合探针 `aac06dcc` 和简报指定的还原 IR 为准。原始日志见 [第二轮 LOAD](../merge-all-20261118/round2/merge_all_20261118_r2_final_nosmt_120s_load_masked/raw.log)。

## translateDataAddr

- IR pc 53 检查 `misaligned_pma_check` 的 `Some`。命中臂跳到 pc 67，返回 `Err(e, ())`。另一臂走 pc 60–66，写临时槽 `$1 = Ok(paddr, ())` 再复制到 `return`。两边的 `return` 都已初始化，两个具体 `Ctor` 携带各自唯一的活动载荷。
- 真正不兼容的是 `$1`。成功臂的 `Ok` 载荷是结构 `(paddr, ())`，其中 `paddr` 是符号 BV64。提前返回臂从未赋值，仍是 `UVal::Uninit`。`region_merge.rs:1207–1215` 先将它符号化。`primop_util.rs:760–771` 为每个候选标签造载荷，`Ok` 的动态宽度位向量因未获知长度，在 `:792` 生成 `Poison`。`Err` 候选是符号异常值加 unit。这些候选属于补造的临时槽。
- `primop_util.rs:833` 比较位宽，符号 BV64 与 Poison 一侧不等。结构字段上的拒绝再由 `:876–879` 上报为 `IncompatibleUnionPayload`。`region_merge.rs:1267` 将其计为 `union_payload`。日志中的路径是 `<Ok…>.tuple#%bv_%unit0`，原始槽形状是 `Ctor`／`Uninit`。
- 对普通局部槽，复用完整 CFG 的读分析，证明当前内容在被读前已被完整覆盖、重建或本帧终止。保留槽位身份，以便后续普通赋值仍命中局部槽。可读或证明不全的槽继续使用原严格行为。对表示中确有 Poison 的联合载荷，只有标签证明其不活动，且可见使用保持标签检查时，才能选取有活动载荷的一侧。

## clint_store

- IR pc 92 区分 `MTIMECMP_BASE_HI && width == 4` 与后续 `MTIME` 地址分派。前臂读改写 `mtimecmp`，再由 `clint_dispatch` 读 `mip.bits`、`mtimecmp`、`mtime` 并写 `mip`。后续成功子臂写或读改写 `mtime`，再进入同一个 dispatch，未映射子臂返回 `Err`。dispatch 还可读 `menvcfg` 和 `stimecmp`。
- `region_merge.rs:1354` 校验非全局模式共同读序，`:1368` 校验写入偏序，`:1403–1404` 校验全局模式中含字段路径的首次前态读取偏序。现有 `register_sequence` 日志共用一个标签。全局足迹会过滤写后的内部读，具体命中哪一种校验还需把已记录的执行顺序与 IR 对照。
- 保留当前访问偏序实现。本轮只调查并报告递归无序模式的方案与消费者影响。
