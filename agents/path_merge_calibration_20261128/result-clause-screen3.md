# 最新主线 345 项 clause 筛查

345 项短档中，217 项完成、98 项到限、7 项出错、23 项无编码。 上轮到限转完成 11 项，回退 8 项。 执行器在 30 个站点未证成拆片所需的符号有限域，逐处核对 Sail 源码均有迭代上界。

## 短档变化

| 结果 | 上轮 | 本轮 | 差值 |
| --- | ---: | ---: | ---: |
| 完成 | 206 | 217 | +11 |
| 到限 | 98 | 98 | +0 |
| 出错 | 10 | 7 | -3 |
| 无编码 | 21 | 23 | +2 |
| 待实跑 | 10 | 0 | -10 |

| 上轮 | 本轮 | 项数 | clause |
| --- | --- | ---: | --- |
| 出错 | 到限 | 1 | `VSXSEGTYPE` |
| 出错 | 完成 | 1 | `C_BEQZ` |
| 出错 | 无编码 | 1 | `BITYPE` |
| 到限 | 完成 | 11 | `F_MADD_TYPE_D`、`MASKTYPEV`、`MVVMATYPE`、`MVVTYPE`、`MVXMATYPE`、`RIVVTYPE`、`VANDN_VX`、`VMSOF_M`、`VROL_VV`、`VROL_VX`、`VVMTYPE` |
| 待实跑 | 到限 | 2 | `NITYPE`、`RFWVVTYPE` |
| 待实跑 | 完成 | 7 | `MOVETYPEI`、`MVVCOMPRESS`、`ORCB`、`RTYPEW`、`SHA256SUM0`、`SHIFTIOP`、`SM4ED` |
| 待实跑 | 无编码 | 1 | `SHA512SIG1H` |

上轮已执行的 335 项分两份冻结 TOML。本轮统一使用 retest42 的全符号 TOML，另更新了 IR 和 isarch。节点可有变化，共享机负载也会影响墙钟。 [上轮配置差异](../../output/clause-screen2b-20261129/scenario.diff) · [上轮筛查](result-clause-screen2.md)

## 回退清单

| clause | 上轮用时（秒） | 本轮结果 | 本轮用时（秒） | 位置 | 原因 | 复现 |
| --- | ---: | --- | ---: | --- | --- | --- |
| `CLMULR` | 9.11 | 到限 | 125.25 | `get_X@16` `core/regs.sail:278:61` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CLMULR 120` |
| `CPOPW` | 7.63 | 到限 | 157.39 | — | 调度外限 | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CPOPW 120` |
| `CTZ` | 10.01 | 到限 | 150.02 | — | 调度外限 | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CTZ 120` |
| `VAESEM` | 106.81 | 到限 | 121.50 | `execute@45613` `extensions/vector_crypto/zvkned_insts.sail:218:6` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESEM 120` |
| `VAESKF1_VI` | 60.13 | 到限 | 121.45 | `aes_decode_rcon@42` `extensions/K/types_kext.sail:101:2` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESKF1_VI 120` |
| `VAESKF2_VI` | 81.69 | 到限 | 121.02 | `sbox_lookup@6` `extensions/K/types_kext.sail:200:2` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESKF2_VI 120` |
| `VSHA2MS_VV` | 68.35 | 到限 | 121.57 | `execute@47601` `extensions/vector_crypto/zvknhab_insts.sail:44:4` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSHA2MS_VV 120` |
| `ZVKSHA2TYPE` | 73.64 | 到限 | 121.76 | `execute@48293` `extensions/vector_crypto/zvknhab_insts.sail:187:4` | program-timeout | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py ZVKSHA2TYPE 120` |

标量三项出现在原数据盘的异常时段。`CLMULR`、`CTZ` 的 250 ms RSS 采样分别中断约 90、147 秒，`CPOPW` 的最后阶段是缓存校验，Sail 探索阶段已结束。三个短档到限仍计入上表，耗时包含主机停顿。 [CLMULR 采样](../../output/clause-screen3-20261201/cases/120/CLMULR/evidence/rss.tsv) · [CPOPW 阶段日志](../../output/clause-screen3-20261201/cases/120/CPOPW/evidence/raw.log) · [CTZ 采样](../../output/clause-screen3-20261201/cases/120/CTZ/evidence/rss.tsv)

## 出错项

新出现 0 项，旧错误信号变化 0 项。当前运行的首个错误或断言位置如下。

| clause | 变化 | 分类 | 首个位置 | 错误信息 | 复现 |
| --- | --- | --- | --- | --- | --- |
| `VFWMACCBF16_VF` | 沿用 | Sail 断言 | `execute` `extensions/bfloat16/zvfbfwma_insts.sail:80:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VFWMACCBF16_VF 120` |
| `VLSEGFFTYPE` | 沿用 | Sail 断言 | `execute` `extensions/V/vext_mem_insts.sail:177:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLSEGFFTYPE 120` |
| `VLSEGTYPE` | 沿用 | Sail 断言 | `execute` `extensions/V/vext_mem_insts.sail:96:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLSEGTYPE 120` |
| `VLSSEGTYPE` | 沿用 | Sail 断言 | `execute` `extensions/V/vext_mem_insts.sail:303:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLSSEGTYPE 120` |
| `VSSEGTYPE` | 沿用 | Sail 断言 | `execute` `extensions/V/vext_mem_insts.sail:238:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSSEGTYPE 120` |
| `VSSSEGTYPE` | 沿用 | Sail 断言 | `execute` `extensions/V/vext_mem_insts.sail:365:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSSSEGTYPE 120` |
| `VVTYPE` | 沿用 | Sail 断言 | `read_vreg_extra` `extensions/V/vext_control.sail:353:2` | Assertion failure | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VVTYPE 120` |

### 完成与无编码代表

- `ADDIW` 完成，7.26 秒。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py ADDIW 120`。
- `AES32DSI` 无编码，4.51 秒。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py AES32DSI 120`。

## 到限聚类与 600 秒补测

短档到限按最后在途函数聚为 49 组。通用的 `execute` 按 Sail 文件细分，样本缺失时保留缺口。 每组选 1 项，未定位函数组追加 `CTZ`，核对两个在磁盘异常时段触发外限的标量 clause。同组优先确认短档回退，其次看旧错误转到限。 `VAESDM`、`AMO`、`FVFMATYPE`、`FVFMTYPE` 复用 [retest42](result-retest42.md) 的既有诊断。

| 短档站点组 | 项数 | 短档代表与 Sail 位置 | 600 秒代表 | 600 秒结果／用时 | 600 秒末位置 | 复现 |
| --- | ---: | --- | --- | --- | --- | --- |
| execute / extensions/V/vext_vm_insts.sail | 7 | `VIMSTYPE` `execute@35824` `extensions/V/vext_vm_insts.sail:705:4` | `VIMSTYPE` | 到限／601.74 秒 | `execute@35824` `extensions/V/vext_vm_insts.sail:705:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VIMSTYPE 600` |
| execute / extensions/vector_crypto/zvbb_insts.sail | 7 | `VCLZ_V` `execute@41471` `extensions/vector_crypto/zvbb_insts.sail:256:4` | `VCLZ_V` | 到限／604.30 秒 | `execute@41471` `extensions/vector_crypto/zvbb_insts.sail:256:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VCLZ_V 600` |
| pt_walk | 6 | `VSXSEGTYPE` `pt_walk@119` `sys/vmem.sail:99:9` | `VSXSEGTYPE` | 出错／550.11 秒 | `clint_store@250` `sys/platform.sail:169:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSXSEGTYPE 600` |
| accrue_fflags | 5 | `FVFTYPE` `accrue_fflags@14` `extensions/FD/fdext_regs.sail:523:6` | `FVFTYPE` | 到限／630.27 秒 | `accrue_fflags@4` `extensions/FD/fdext_regs.sail:522:10` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVFTYPE 600` |
| pmpCheck | 5 | `C_FSD` `pmpCheck@80` `pmp/pmp_control.sail:123:6` | `C_FSD` | 到限／605.08 秒 | `pmpCheck@95` `pmp/pmp_control.sail:126:11` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_FSD 600` |
| bool_bit_forwards | 4 | `VICMPTYPE` `bool_bit_forwards@5` `prelude/prelude.sail:104:2` | `VICMPTYPE` | 到限／602.90 秒 | `bool_bit_forwards@5` `prelude/prelude.sail:104:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VICMPTYPE 600` |
| execute / extensions/V/vext_arith_insts.sail | 4 | `MASKTYPEX` `execute@16881` `extensions/V/vext_arith_insts.sail:925:14` | `MASKTYPEX` | 完成／269.33 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py MASKTYPEX 600` |
| execute / extensions/vector_crypto/zvkned_insts.sail | 4 | `VAESEM` `execute@45613` `extensions/vector_crypto/zvkned_insts.sail:218:6` | `VAESEM` | 到限／607.14 秒 | `execute@45651` `extensions/vector_crypto/zvkned_insts.sail:213:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESEM 600` |
| pmpMatchAddr | 3 | `C_FSDSP` `pmpMatchAddr@15` `pmp/pmp_control.sail:66:4` | `C_FSDSP` | 到限／605.64 秒 | `privLevel_bits_forwards@22` `core/types.sail:73:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_FSDSP 600` |
| pmpRangeMatch | 3 | `C_LWSP` `pmpRangeMatch@11` `pmp/pmp_control.sail:50:2` | `C_LWSP` | 到限／607.53 秒 | `pmpCheck@80` `pmp/pmp_control.sail:123:6` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_LWSP 600` |
| riscv_f64_result_bits | 3 | `FVVTYPE` `riscv_f64_result_bits@2` `extensions/FD/softfloat_symbolic_f64.sail:12:3` | `FVVTYPE` | 到限／630.23 秒 | `fp_max@67` `extensions/V/vext_fp_utils_insts.sail:229:19` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVVTYPE 600` |
| bf16_to_f32 | 2 | `VFWCVTBF16_F_F_V` `bf16_to_f32@127` `extensions/bfloat16/zfbfmin_utils.sail:24:2` | `VFWCVTBF16_F_F_V` | 到限／630.15 秒 | `bf16_to_f32@94` `extensions/bfloat16/zfbfmin_utils.sail:20:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VFWCVTBF16_F_F_V 600` |
| csr_name_map_backwards | 2 | `FWVVTYPE` `csr_name_map_backwards@1049` `pmp/pmp_regs.sail:228:41` | `FWVVTYPE` | 到限／623.58 秒 | `csr_name_map_backwards@1275` `extensions/V/vext_fp_insts.sail:230:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FWVVTYPE 600` |
| csr_name_map_forwards | 2 | `CSRImm` `csr_name_map_forwards@4447` `postlude/csr_end.sail:9:30` | `CSRImm` | 到限／609.46 秒 | `hex_bits_12_forwards@6` `sail/lib/hex_bits.sail:80:46` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CSRImm 600` |
| execute / extensions/vector_crypto/zvkg_insts.sail | 2 | `VGHSH_VV` `execute@44705` `extensions/vector_crypto/zvkg_insts.sail:38:4` | `VGHSH_VV` | 到限／601.84 秒 | `execute@44705` `extensions/vector_crypto/zvkg_insts.sail:38:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VGHSH_VV 600` |
| execute / extensions/vector_crypto/zvknhab_insts.sail | 2 | `VSHA2MS_VV` `execute@47601` `extensions/vector_crypto/zvknhab_insts.sail:44:4` | `VSHA2MS_VV` | 完成／455.64 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSHA2MS_VV 600` |
| execute / extensions/vector_crypto/zvksed_insts.sail | 2 | `VSM4K_VI` `execute@46751` `extensions/vector_crypto/zvksed_insts.sail:37:4` | `VSM4K_VI` | 完成／554.07 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSM4K_VI 600` |
| phys_access_check | 2 | `C_LBU` `phys_access_check@15` `sys/mem.sail:183:5` | `C_LBU` | 完成／488.16 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_LBU 600` |
| zero_extend | 2 | `NITYPE` `zero_extend@0` `prelude/prelude.sail:90:29` | `NITYPE` | 到限／603.76 秒 | `execute@18691` `extensions/V/vext_arith_insts.sail:1236:6` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py NITYPE 600` |
| 未定位函数 | 2 | `CPOPW` — | `CPOPW` | 完成／12.41 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CPOPW 600` |
| 同组 | — | `CTZ` 外限前无在途样本 | `CTZ` | 完成／15.91 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CTZ 600` |
| _get_Fcsr_FFLAGS | 1 | `FVVMATYPE` `_get_Fcsr_FFLAGS@1` `extensions/V/vext_fp_insts.sail:150:4` | `FVVMATYPE` | 到限／630.39 秒 | `riscv_f64_result_bits@2` `extensions/FD/softfloat_symbolic_f64.sail:12:3` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVVMATYPE 600` |
| aes_decode_rcon | 1 | `VAESKF1_VI` `aes_decode_rcon@42` `extensions/K/types_kext.sail:101:2` | `VAESKF1_VI` | 完成／283.13 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESKF1_VI 600` |
| assert_vector_num_elem_upto_128 | 1 | `VXTYPE` `assert_vector_num_elem_upto_128@4` `extensions/V/vext_control.sail:124:2` | `VXTYPE` | 到限／608.43 秒 | `execute@14926` `extensions/V/vext_arith_insts.sail:569:8` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VXTYPE 600` |
| canonical_NaN | 1 | `RFVVTYPE` `canonical_NaN@5` `extensions/FD/fdext_regs.sail:22:8` | `RFVVTYPE` | 到限／630.48 秒 | `f_is_NaN@43` `extensions/V/vext_fp_utils_insts.sail:151:10` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py RFVVTYPE 600` |
| execute / extensions/V/vext_mask_insts.sail | 1 | `VFIRST_M` `execute@32528` `extensions/V/vext_mask_insts.sail:149:4` | `VFIRST_M` | 到限／626.94 秒 | `execute@32528` `extensions/V/vext_mask_insts.sail:149:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VFIRST_M 600` |
| execute / extensions/Zicbom/zicbom_insts.sail | 1 | `ZICBOM` `execute@50405` `extensions/Zicbom/zicbom_insts.sail:119:4` | `ZICBOM` | 完成／102.80 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py ZICBOM 600` |
| execute / extensions/Zicbop/zicbop_insts.sail | 1 | `ZICBOP` `execute@82` `extensions/Zicbop/zicbop_insts.sail:51:6` | `ZICBOP` | 完成／227.83 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py ZICBOP 600` |
| fp_ge | 1 | `FVFMTYPE` `fp_ge@64` `extensions/V/vext_fp_utils_insts.sail:270:20` | — | 已有诊断 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVFMTYPE 120` |
| get_X | 1 | `CLMULR` `get_X@16` `core/regs.sail:278:61` | `CLMULR` | 完成／13.29 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py CLMULR 600` |
| get_fixed_rounding_incr | 1 | `MVXTYPE` `get_fixed_rounding_incr@78` `extensions/V/vext_utils_insts.sail:634:4` | `MVXTYPE` | 完成／296.40 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py MVXTYPE 600` |
| ieee_has_overflow | 1 | `VFUNARY0` `ieee_has_overflow@0` `core/ieee_fp_exceptions.sail:73:65` | `VFUNARY0` | 到限／630.15 秒 | `ieee_pack_shared_flags@42` `core/ieee_fp_exceptions.sail:80:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VFUNARY0 600` |
| ieee_operand_invalid | 1 | `FWVVMATYPE` `ieee_operand_invalid@2` `core/ieee_fp_exceptions.sail:56:2` | `FWVVMATYPE` | 到限／630.32 秒 | `_get_Fcsr_FFLAGS@10` `extensions/V/vext_fp_insts.sail:302:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FWVVMATYPE 600` |
| ieee_pack_shared_flags | 1 | `VFWUNARY0` `ieee_pack_shared_flags@10` `core/ieee_fp_exceptions.sail:81:2` | `VFWUNARY0` | 到限／604.00 秒 | `write_vreg_extra@77` `extensions/V/vext_control.sail:476:27` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VFWUNARY0 600` |
| init_masked_source | 1 | `RMVVTYPE` `init_masked_source@58` `extensions/V/vext_utils_insts.sail:438:11` | `RMVVTYPE` | 完成／266.10 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py RMVVTYPE 600` |
| masktypei_result | 1 | `MASKTYPEI` `masktypei_result@42` `extensions/V/vext_arith_insts.sail:1363:11` | `MASKTYPEI` | 完成／216.46 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py MASKTYPEI 600` |
| pmaCheck | 1 | `VLRETYPE` `pmaCheck@19` `sys/mem.sail:90:8` | `VLRETYPE` | 出错／476.17 秒 | `pt_walk@14` `sys/vmem.sail:87:23` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLRETYPE 600` |
| pmpAddrMatchType_encdec_backwards | 1 | `C_SWSP` `pmpAddrMatchType_encdec_backwards@9` `pmp/pmp_regs.sail:28:2` | `C_SWSP` | 到限／605.10 秒 | `checked_mem_write@6` `sys/mem.sail:287:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_SWSP 600` |
| pmpReadAddrReg | 1 | `VLXSEGTYPE` `pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2` | `VLXSEGTYPE` | 出错／294.35 秒 | `pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLXSEGTYPE 600` |
| process_vsre | 1 | `VSRETYPE` `process_vsre@114` `extensions/V/vext_mem_insts.sail:601:8` | `VSRETYPE` | 到限／603.94 秒 | `pmpCheck@83` `pmp/pmp_control.sail:124:6` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSRETYPE 600` |
| pte_has_reserved_encoding | 1 | `C_FLD` `pte_has_reserved_encoding@105` `sys/vmem_pte.sail:102:5` | `C_FLD` | 到限／606.50 秒 | `pmpRangeMatch@16` `pmp/pmp_control.sail:52:10` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_FLD 600` |
| range_subset | 1 | `LOAD_FP` `range_subset@13` `core/range_util.sail:22:2` | `LOAD_FP` | 到限／606.71 秒 | `pt_walk@14` `sys/vmem.sail:87:23` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py LOAD_FP 600` |
| riscv_f16ToF32 | 1 | `RFWVVTYPE` `riscv_f16ToF32@15` `extensions/FD/softfloat_symbolic_f16.sail:132:39` | `RFWVVTYPE` | 到限／630.14 秒 | `execute@37456` `extensions/V/vext_fp_red_insts.sail:139:4` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py RFWVVTYPE 600` |
| riscv_f32_symbolic_bits | 1 | `FVFMATYPE` `riscv_f32_symbolic_bits@2` `extensions/FD/softfloat_symbolic_f32.sail:12:2` | — | 已有诊断 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVFMATYPE 120` |
| riscv_pack_ieee_flags | 1 | `FVVMTYPE` `riscv_pack_ieee_flags@41` `extensions/FD/softfloat_symbolic.sail:15:38` | `FVVMTYPE` | 到限／630.47 秒 | `ieee_exception_facts@1` `core/ieee_fp_exceptions.sail:63:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py FVVMTYPE 600` |
| sbox_lookup | 1 | `VAESKF2_VI` `sbox_lookup@6` `extensions/K/types_kext.sail:200:2` | `VAESKF2_VI` | 完成／205.26 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VAESKF2_VI 600` |
| signed_saturation | 1 | `NVTYPE` `signed_saturation@19` `extensions/V/vext_utils_insts.sail:673:16` | `NVTYPE` | 到限／601.58 秒 | `execute@13740` `extensions/V/vext_arith_insts.sail:358:6` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py NVTYPE 600` |
| translateAddrWithPBMT | 1 | `C_SB` `translateAddrWithPBMT@13` `sys/vmem.sail:388:2` | `C_SB` | 完成／287.25 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py C_SB 600` |
| translationException | 1 | `STORECON` `translationException@37` `sys/vmem_ptw.sail:65:26` | `STORECON` | 出错／510.40 秒 | `pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2` | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py STORECON 600` |
| 未定位函数 / extensions/V/vext_utils_insts.sail | 1 | `WVXTYPE` `extensions/V/vext_utils_insts.sail:32:2` | `WVXTYPE` | 完成／140.87 秒 | — | `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py WVXTYPE 600` |

600 秒补测 16 完成、28 到限、4 出错。

接续环境中完成的标量回退项为 `CLMULR` 13.29 秒、`CPOPW` 12.41 秒、`CTZ` 15.91 秒。

- `STORECON` 为RSS 保护终止，`pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2`。日志记录 触及 16 GiB 筛查上限。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py STORECON 600`。
- `VLRETYPE` 为OOM，`pt_walk@14` `sys/vmem.sail:87:23`。日志记录 本任务 RSS scope OOM。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLRETYPE 600`。
- `VLXSEGTYPE` 为RSS 保护终止，`pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2`。日志记录 触及 16 GiB 筛查上限。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VLXSEGTYPE 600`。
- `VSXSEGTYPE` 为RSS 保护终止，`clint_store@250` `sys/platform.sail:169:4`。日志记录 触及 16 GiB 筛查上限。复现 `python3 output/clause-screen3-20261201/resume-home/scripts/repro.py VSXSEGTYPE 600`。

在途位置来自最后一份非空 `merge_inflight` 快照。取耗时最长的在途任务及该任务最近登记的帧。无快照时记录最后的路径进度或已返回查询。全表包括登记年龄、其他任务站点和来源。 标为相邻 IR PC 的行号取最近带源码位置的指令。

### 符号循环控制量

| 函数 | Sail 位置 | 判定 | 涉及 clause |
| --- | --- | --- | ---: |
| `execute` | `extensions/V/vext_arith_insts.sail:1495:2` | `finite_domain_unproven` | 1 |
| `execute` | `extensions/vector_crypto/zvbb_insts.sail:343:6` | `finite_domain_unproven` | 1 |
| `init_masked_source` | `extensions/V/vext_utils_insts.sail:434:2` | `finite_domain_unproven` | 2 |
| `process_vlre` | `extensions/V/vext_mem_insts.sail:533:4` | `finite_domain_unproven` | 1 |
| `process_vlre` | `extensions/V/vext_mem_insts.sail:545:2` | `finite_domain_unproven` | 1 |
| `process_vlre` | `extensions/V/vext_mem_insts.sail:546:4` | `finite_domain_unproven` | 1 |
| `process_vlseg` | `extensions/V/vext_mem_insts.sail:66:2` | `finite_domain_unproven` | 1 |
| `process_vlseg` | `extensions/V/vext_mem_insts.sail:69:6` | `finite_domain_unproven` | 1 |
| `process_vlseg` | `extensions/V/vext_mem_insts.sail:77:6` | `finite_domain_unproven` | 1 |
| `process_vlsegff` | `extensions/V/vext_mem_insts.sail:132:2` | `finite_domain_unproven` | 1 |
| `process_vlsegff` | `extensions/V/vext_mem_insts.sail:135:8` | `finite_domain_unproven` | 1 |
| `process_vlsegff` | `extensions/V/vext_mem_insts.sail:156:8` | `finite_domain_unproven` | 1 |
| `process_vlsseg` | `extensions/V/vext_mem_insts.sail:273:2` | `finite_domain_unproven` | 1 |
| `process_vlsseg` | `extensions/V/vext_mem_insts.sail:276:6` | `finite_domain_unproven` | 1 |
| `process_vlsseg` | `extensions/V/vext_mem_insts.sail:284:6` | `finite_domain_unproven` | 1 |
| `process_vlxseg` | `extensions/V/vext_mem_insts.sail:407:6` | `finite_domain_unproven` | 1 |
| `process_vlxseg` | `extensions/V/vext_mem_insts.sail:415:6` | `finite_domain_unproven` | 1 |
| `process_vm` | `extensions/V/vext_mem_insts.sail:658:2` | `finite_domain_unproven` | 1 |
| `process_vsre` | `extensions/V/vext_mem_insts.sail:594:4` | `finite_domain_unproven` | 1 |
| `process_vsre` | `extensions/V/vext_mem_insts.sail:609:2` | `finite_domain_unproven` | 1 |
| `process_vsseg` | `extensions/V/vext_mem_insts.sail:210:2` | `finite_domain_unproven` | 1 |
| `process_vsseg` | `extensions/V/vext_mem_insts.sail:213:6` | `finite_domain_unproven` | 1 |
| `process_vssseg` | `extensions/V/vext_mem_insts.sail:337:2` | `finite_domain_unproven` | 1 |
| `process_vssseg` | `extensions/V/vext_mem_insts.sail:340:6` | `finite_domain_unproven` | 1 |
| `process_vsxseg` | `extensions/V/vext_mem_insts.sail:475:6` | `finite_domain_unproven` | 1 |
| `read_vreg_seg` | `extensions/V/vext_utils_insts.sail:591:2` | `finite_domain_unproven` | 7 |
| `read_vreg_seg` | `extensions/V/vext_utils_insts.sail:594:2` | `finite_domain_unproven` | 5 |
| `read_vreg_seg` | `extensions/V/vext_utils_insts.sail:596:4` | `finite_domain_unproven` | 7 |
| `vmem_read_addr` | `sys/vmem_utils.sail:198:4` | `finite_domain_unproven` | 5 |
| `vmem_write_addr` | `sys/vmem_utils.sail:272:4` | `finite_domain_unproven` | 3 |

[Sail 循环上界核查](../../output/clause-screen3-20261201/resume-home/reports/loop-review.md) · [逐项日志](../../output/clause-screen3-20261201/resume-home/reports/loop-control-unproven.json)

## 区域推演拒绝统计

上轮短档保留 335 份终态统计。本轮短档有 329 份终态统计及 14 份可用周期快照。

逐原因比较使用两轮均写出 `SPECULATION_REJECT_STATS` 的 319 个同一 clause。 表中为累计拒绝事件，程序到限时也可能写出终态统计。全表另含可用周期快照及 600 秒档数据。

| 拒绝原因 | 上轮同项 | 本轮同项 | 差值 |
| --- | ---: | ---: | ---: |
| `UnknownFiniteDomain` | 1,060,528 | 858,725 | -201,803 |
| `UnknownDeferredMode` | 68,348 | 71,873 | +3,525 |
| `RetryOperand` | 26,479 | 16,280 | -10,199 |
| `ProgramStopped` | 17,995 | 17,913 | -82 |
| `StateEffect` | 1,942 | 2,742 | +800 |
| `IncompatibleState` | 133 | 168 | +35 |
| 合计 | 1,175,425 | 967,701 | -207,724 |

下表列出两轮计数差最大的已报告站点。每项最多输出 30 个站点，整组未展开到站点的拒绝量为 17,901 → 17,853。

| 原因 | 函数 | Sail 位置 | 上轮同项 | 本轮同项 |
| --- | --- | --- | ---: | ---: |
| `UnknownFiniteDomain` | `csr_name_map_forwards` | `/home/baiyifan/.opam/default/bin/../share/sail/lib/hex_bits.sail:62:46` | 1,055,443 | 852,643 |
| `UnknownDeferredMode` | `read_CSR` | `postlude/csr_end.sail:17:78` | 65,010 | 70,616 |
| `RetryOperand` | `execute` | `extensions/V/vext_vm_insts.sail:257:6` | 1,663 | 198 |
| `RetryOperand` | `execute` | `extensions/vector_crypto/zvbb_insts.sail:672:6` | 2,171 | 724 |
| `RetryOperand` | `execute` | `extensions/vector_crypto/zvbb_insts.sail:619:6` | 2,155 | 711 |
| `UnknownDeferredMode` | `execute` | `extensions/V/vext_regs.sail:244:30` | 1,397 | 0 |
| `RetryOperand` | `execute` | `extensions/V/vext_vm_insts.sail:60:6` | 1,052 | 70 |
| `RetryOperand` | `execute` | `extensions/V/vext_vm_insts.sail:776:6` | 1,080 | 126 |
| `RetryOperand` | `execute` | `extensions/V/vext_vm_insts.sail:122:6` | 921 | 70 |
| `RetryOperand` | `execute` | `extensions/vector_crypto/zvbb_insts.sail:725:8` | 2,186 | 1,344 |

## 配置与证据

- isarch `9a5aebd36d2a41488d6d883a08176e518f146132`，从冻结的 detached worktree 用 Cargo release 构建。 Rust 1.93.1、Z3 5.4.0.0 `d6c9b4fbb`。 [构建日志](../../output/clause-screen3-20261201/build/build.log) · [版本记录](../../output/clause-screen3-20261201/provenance.txt)
- 新 RV64D IR 用 Sail `446fb477`、Sail-RISC-V `2edce019`，VLEN 128、ELEN 64。采用 VSXSEGTYPE 目录的全符号 TOML。 [IR 来源](result-ir-regen27.md) · [TOML](../../output/ir-regen27-20261130/VSXSEGTYPE/scenario.toml)
- `-T 32 --tastic default --path-merging --path-cache-only`，单路径限时 7200 秒。短档程序／外限 120／150 秒，补测 600／630 秒。 每项 16 GiB RSS，scheduler 按条目设置上限，本机另每 250 ms 采样，4090 同时使用内存 scope。 [实际命令](../../output/clause-screen3-20261201/run-node-compatible.py) · [RSS 策略](../../output/clause-screen3-20261201/resource-limits.json)
- 复用 fix48 的控制器，短档与补测优先级 `-100`，进程 `nice -n 10`， 在本机及 4090 的剩余预约槽位运行。构建使用本机的 12 核预约。 [调度证据](../../output/clause-screen3-20261201/resume-home/reports/queue-snapshots.json) · [短档批次](../../output/clause-screen3-20261201/batch-120.json)
- 完成要求退出 0、DAG 完整且已认证，执行汇总无错误、未完成或超时。无编码由 `no-encoding-in-current-config` 确认。
- 4090 的首批包装器尝试因 Python 导入路径及预建目录在 isarch 启动前退出。指定工作目录为导入路径、允许使用预建目录后，补跑缺项。共享控制器因本机退出证据缺失和 4090 owner 租约失效停派，第一次接续又遇到数据盘配额错误。确认两台无残留后，运行状态和产物迁至 /home。接续使用独立运行目录和 180 秒租约，4090 优先。 [第一次接续](../../output/clause-screen3-20261201/resume/handoff.json) · [迁盘记录](../../output/clause-screen3-20261201/resume-home/retry3/handoff.json)
- 运行时段 2026-12-01 04:34:02 +0800 至 2026-12-01 08:39:31 +0800。 短档节点分布 public-Super-Server 288、public-4090server 57。
- 600 秒批次记录每项的独立工作目录和调度参数。 [补测批次](../../output/clause-screen3-20261201/resume-home/reports/batch-600.json)
- 正式接续队列 257 项短档、48 项补测均已收尾，节点预约归零。 [控制器退出记录](../../output/clause-screen3-20261201/resume-home/retry3/scheduler/ended.json) · [节点终态](../../output/clause-screen3-20261201/resume-home/retry3/scheduler/status.json)

[345 项短档全表](../../output/clause-screen3-20261201/resume-home/reports/results.tsv) · [逐项对照](../../output/clause-screen3-20261201/resume-home/reports/comparison.tsv) · [回退表](../../output/clause-screen3-20261201/resume-home/reports/regressions.tsv) · [到限全表](../../output/clause-screen3-20261201/resume-home/reports/timeout-by-function.tsv) · [600 秒补测全表](../../output/clause-screen3-20261201/resume-home/reports/results-600.tsv) · [按原因统计](../../output/clause-screen3-20261201/resume-home/reports/reject-by-reason.tsv) · [按站点统计](../../output/clause-screen3-20261201/resume-home/reports/reject-by-site.tsv) · [统计覆盖与截断量](../../output/clause-screen3-20261201/resume-home/reports/reject-coverage.json) · [全部尝试](../../output/clause-screen3-20261201/resume-home/reports/attempts.tsv)。
