# vec-errors18

## 结论

| clause | 分类 | Sail 文件与行号 | 函数 | 冻结记录 |
| --- | --- | --- | --- | --- |
| `BITYPE` | (b)，已由 `edc514af` 覆盖 | `core/extensions.sail:75:41` | `hartSupports` | 1 条，4.509 秒；当前复测退出 0 |
| `C_BEQZ` | (b)，已由 `edc514af` 覆盖 | `extensions/I/base_insts.sail:59:2` | `jump_to` | 1 条，8.1832 秒；当前复测退出 0 |
| `CSRImm` | 当前为到限，不再归为出错 | `sail/lib/hex_bits.sail:80:46` | `hex_bits_12_forwards` | 1 条，130.3067 秒，退出 124 |
| `VLSEGTYPE` | (a) 24 个失败叶；冻结 IR 的另 4 个叶为 (c) | `extensions/V/vext_mem_insts.sail:96:2`；`extensions/V/vext_control.sail:82:9` | `execute`；`assert_nfields` | 1 条运行、28 个错误叶，120 秒 |
| `VSXSEGTYPE` | (c)，冻结 IR 编码域遗漏 | `extensions/V/vext_control.sail:82:9` | `assert_nfields` | 1 条运行、4 个错误叶，120 秒 |
| `VVTYPE` | (a) | `extensions/V/vext_control.sail:353:2` | `read_vreg` | 1 条运行、4 个错误叶（含 1 条 assertion-filtered），121.8546 秒 |
| `VFWMACCBF16_VF` | (a) | `extensions/bfloat16/zvfbfwma_insts.sail:80:2` | `execute` | 1 条运行、1 个错误叶，155.4347 秒 |

`VLSEGTYPE` 的“5 项”是原筛查汇总数；冻结目录只有 1 条 `VLSEGTYPE` 运行记录，且该记录有 28 个错误叶，二者未混用。

当前基点已包含 `c7b974156` 的映射整数域保留修复。冻结 IR 未包含该修复；本轮没有修改 Sail 模型，也没有采用会展开完整译码器的运行时回环方案。提交 `41faba8d` 增加了带约束别名的映射回归覆盖。

## 复现与验证

冻结筛查复现（仓库根目录）：

```bash
source ../../tmp-codex/clause-screen2-20261129/repro.sh
repro_sched VLSEGTYPE 120 clause-screen2-20261129
repro_sched VSXSEGTYPE 120 clause-screen2-20261129
repro_sched VVTYPE 120 clause-screen2-20261129
repro_sched VFWMACCBF16_VF 120 clause-screen2-20261129
```

当前映射域回归（通过）：

```bash
dune runtest --root .worktree/isla-vec-errors18-20261129 isla-sail
```

工作树：`.worktree/isla-vec-errors18-20261129`；分支：`perf/vec-errors18-20261129`；基点：`bf1a85fa`；本轮提交：`41faba8d`。
