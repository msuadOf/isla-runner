# 缺前态样本回放未接纳的原因（只读调查，2026-11-23）

## 结论

1. **`mip` 修复已生效。** 新回放在 462.361 秒写出 `SAMPLE_CHECK_REPORT`，日志里没有“缺少前态寄存器：mip”。
2. **0 条接纳是样本与缓存不配对，不是 `mip` 再被拒。** 样本和缓存同为 LOAD，但样本签名 `12698696437574433904` 不在 LOAD 缓存的 189 个路径签名里。缓存是 `partial`，所以 `completed=false`，不表示回放超时。
3. 现有 artifacts 没有“缺 `mip` 且签名匹配”的组合。要验证修复，应从同一 LOAD 缓存导出一个样本，删掉其 `pre_registers.mip`，用同一缓存跑 `--check-samples`。
4. `smt::dedup::tests::region_util_defer_range_obligation_preserves_error_domain` 的失败由 isla `21b1efa` 引入：安全值 `wide == 5` 被精确有限域证明可表示，直接成功，不再返回 `Z3Unknown`。最小修复：测试改为 `enabled || safe` 时期待 `Ok(Val::Symbolic(_))`，仅 disabled 且越界输入期待 `Err(ExecError::Z3Unknown)`。

来源：Codex 只读调查（沙箱不允许建文件，由 Claude 按其结论成文）。
