# 2026-11-29 其余 clause 短档筛查

## 结论

345 个 clause 的 120 秒短档已有 335 个实测结果：206 个完成、98 个到限、10 个出错、21 个当前配置无编码；其余 10 个未启动。600 秒补测已有 8 个结果：3 个完成、4 个到限、1 个 RSS 保护终止。

`FVFMTYPE` 的 600 秒补测在调度外限结束，最后在途函数是 `fp_ge`（`extensions/V/vext_fp_utils_insts.sail:270:20`）。`RIVVTYPE` 未启动 600 秒补测；向量整数类已有 `MVVMATYPE` 的 134.06 秒完成结果，按“每类一个代表”停止补测。

以下复现命令均从仓库根目录执行，先运行：

```bash
source ../../tmp-codex/clause-screen2-20261129/repro.sh
```

## 主题 A 之外的短档代表

| 类别 | 数量 | clause | 在途函数 | Sail 文件与行号 | 复现 |
| --- | ---: | --- | --- | --- | --- |
| 出错 | 1 | `BITYPE` | `hartSupports` | `core/extensions.sail:75:41` | `repro_sched BITYPE 120 clause-screen-20261129` |
| 出错 | 1 | `C_BEQZ` | `jump_to` | `extensions/I/base_insts.sail:59:2` | `repro_sched C_BEQZ 120 clause-screen-20261129` |
| 出错 | 1 | `VFWMACCBF16_VF` | `execute` | `extensions/bfloat16/zvfbfwma_insts.sail:80:2` | `repro_sched VFWMACCBF16_VF 120` |
| 出错 | 5 | `VLSEGTYPE` | `execute` | `extensions/V/vext_mem_insts.sail:96:2` | `repro_sched VLSEGTYPE 120` |
| 出错 | 1 | `VSXSEGTYPE` | `assert_nfields` | `extensions/V/vext_control.sail:82:9` | `repro_sched VSXSEGTYPE 120` |
| 出错 | 1 | `VVTYPE` | `read_vreg_extra` | `extensions/V/vext_control.sail:353:2` | `repro_sched VVTYPE 120` |
| CSR | 4 | `CSRImm` | `hex_bits_12_forwards` | `sail/lib/hex_bits.sail:80:46` | `repro_sched CSRImm 120 clause-screen-20261129` |
| 原子访存 | 1 | `AMO` | `phys_access_check` | `sys/mem.sail:182:14` | `repro_sched AMO 120` |
| PMP／PMA | 13 | `C_FLD` | `pmpCheck` | `pmp/pmp_control.sail:126:11` | `repro_sched C_FLD 120` |
| 译址与页表遍历 | 5 | `C_LBU` | `pt_walk` | `sys/vmem.sail:137:10` | `repro_sched C_LBU 120` |
| CLINT | 1 | `LOADRES` | `zero_extend` | `prelude/prelude.sail:90:29` | `repro_sched LOADRES 120` |
| 浮点 | 18 | `FVFMATYPE` | `riscv_f64_result_bits` | `extensions/FD/softfloat_symbolic_f64.sail:12:3` | `repro_sched FVFMATYPE 120` |
| 向量整数 | 27 | `RIVVTYPE` | `init_masked_source` | `extensions/V/vext_utils_insts.sail:438:11` | `repro_sched RIVVTYPE 120` |
| 向量密码／位操作 | 16 | `VAESDM` | `get_V_bits` | `extensions/V/vext_regs.sail:233:75` | `repro_sched VAESDM 120` |
| 其他已定位 | 1 | `WVXTYPE` | `get_X` | `core/regs.sail:278:61` | `repro_sched WVXTYPE 120` |
| 待定位 | 5 | `F_MADD_TYPE_D` | `accrue_fflags` | `extensions/FD/fdext_regs.sail:523:2` | `repro_sched F_MADD_TYPE_D 120` |

98 个短档到限中，主题 A 为 7 个，CSR 为 4 个，其余已定位为 82 个，待定位为 5 个。主题 A 的 7 个不在上表。

## 600 秒补测

| 结果 | clause | 在途函数 | Sail 文件与行号 | 用时（秒） | 复现 |
| --- | --- | --- | --- | ---: | --- |
| RSS 保护终止 | `AMO` | `pmpCheck` | `pmp/pmp_control.sail:124:6` | 204.52 | `repro_sched AMO 600` |
| 到限 | `C_FLD` | `clint_load` | `sys/platform.sail:76:2` | 603.37 | `repro_sched C_FLD 600` |
| 到限 | `C_FSD` | `clint_store` | `sys/platform.sail:174:12` | 604.03 | `repro_sched C_FSD 600` |
| 完成 | `C_LBU` | — | — | 401.54 | `repro_sched C_LBU 600` |
| 到限 | `FVFMATYPE` | `riscv_f16MulAdd` | `extensions/FD/softfloat_symbolic_f16.sail:43:39` | 671.10 | `repro_sched FVFMATYPE 600` |
| 到限 | `FVFMTYPE` | `fp_ge` | `extensions/V/vext_fp_utils_insts.sail:270:20` | 660.46 | `repro_sched FVFMTYPE 600` |
| 完成 | `MVVMATYPE` | — | — | 134.06 | `repro_sched MVVMATYPE 600` |
| 完成 | `VAESDM` | — | — | 180.68 | `repro_sched VAESDM 600` |

## 全表与归档

[120 秒全表](../../output/clause-screen2b-20261129/results.tsv)、[600 秒表](../../output/clause-screen2b-20261129/results-600.tsv)、[到限函数聚类](../../output/clause-screen2b-20261129/timeout-by-function.tsv)、[原始来源索引](../../output/clause-screen2b-20261129/origins.json)。
