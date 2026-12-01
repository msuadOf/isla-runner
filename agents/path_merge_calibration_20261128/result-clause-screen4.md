# 最新 isarch 主线 345 项 clause 重筛（screen4）

345 项短档中，**224 项完成、76 项到限、22 项出错、23 项无编码**。 对照 screen3 原报告，到限转完成 16 项，完成后回退 9 项。 回退为 `MASKTYPEV`、`MVVCOMPRESS`、`MVVTYPE`、`VAESZ_VS`、`VCLMUL_VX`、`VIOTA_M`、`VMVRTYPE`、`VSM3C_VI`、`VSM3ME_VV`。

## 短档变化

| 结果 | screen3 原报告 | screen3 按本轮口径 | screen4 | 对比原报告 |
| --- | --- | --- | --- | --- |
| 完成 | 217 | 217 | 224 | +7 |
| 到限 | 98 | 105 | 76 | -22 |
| 出错 | 7 | 0 | 22 | +15 |
| 无编码 | 23 | 23 | 23 | +0 |

| screen3 原报告 | screen4 | 项数 | Clause |
| --- | --- | --- | --- |
| 出错 | 到限 | 7 | `VFWMACCBF16_VF`、`VLSEGFFTYPE`、`VLSEGTYPE`、`VLSSEGTYPE`、`VSSEGTYPE`、`VSSSEGTYPE`、`VVTYPE` |
| 到限 | 出错 | 19 | `MASKTYPEI`、`NITYPE`、`NVTYPE`、`NXTYPE`、`VAESDF`、`VAESDM`、`VAESEF`、`VAESEM`、`VAESKF1_VI`、`VAESKF2_VI`、`VFUNARY0`、`VGHSH_VV`、`VGMUL_VV`、`VITYPE`、`VSHA2MS_VV`、`VSM4K_VI`、`VXTYPE`、`ZVKSHA2TYPE`、`ZVKSM4RTYPE` |
| 到限 | 完成 | 16 | `CLMULR`、`CPOPW`、`CSRImm`、`CSRReg`、`CTZ`、`MASKTYPEX`、`VFIRST_M`、`VFWCVTBF16_F_F_V`、`VIMCTYPE`、`VIMTYPE`、`VROR_VX`、`VVMCTYPE`、`VXMCTYPE`、`VXMTYPE`、`WVXTYPE`、`ZICBOP` |
| 完成 | 出错 | 3 | `MVVCOMPRESS`、`VAESZ_VS`、`VIOTA_M` |
| 完成 | 到限 | 6 | `MASKTYPEV`、`MVVTYPE`、`VCLMUL_VX`、`VMVRTYPE`、`VSM3C_VI`、`VSM3ME_VV` |

短档出错项包括 13 项 栈溢出、3 项 panic、3 项 不支持、2 项 执行错误、1 项 RSS 保护终止。

[screen3 报告](result-clause-screen3.md) · [345 项逐项对比](../../output/clause-screen4-20261201/reports/comparison.tsv) · [短档全表](../../output/clause-screen4-20261201/reports/results-120.tsv)

## 回退清单

| Clause | screen3 秒 | screen4 结果／秒 | 未完成路径 | 首个差异站点与证据 | 末次在途／首错 | 复现 |
| --- | --- | --- | --- | --- | --- | --- |
| `MASKTYPEV` | 102.89 | 到限／120.69 | 1 | `extensions/V/vext_arith_insts.sail:419:4`，最早记录到明显增加的同位置原生查询 exit_obligations，0 → 401 次，0.00 → 7.80 线程秒 | `execute@13937` `extensions/V/vext_arith_insts.sail:419:4` | `python3 output/clause-screen4-20261201/scripts/repro.py MASKTYPEV 120` |
| `MVVCOMPRESS` | 11.04 | 出错／11.58 | — | `isla-lib/src/primop_util/merge_terms.rs:35:18`，最早可确认的阶段差异是探索未完成，位置取最后在途／首错 | `isla-lib/src/primop_util/merge_terms.rs:35:18` | `python3 output/clause-screen4-20261201/scripts/repro.py MVVCOMPRESS 120` |
| `MVVTYPE` | 106.03 | 到限／128.45 | 2 | `execute@19693` `extensions/V/vext_arith_insts.sail:1543:2`，同一 IR 站点首次出现的新区域结果 UnknownFiniteDomain → success（screen4 日志第 302195 行） | `execute@19796` `extensions/V/vext_arith_insts.sail:1566:55` | `python3 output/clause-screen4-20261201/scripts/repro.py MVVTYPE 120` |
| `VAESZ_VS` | 98.90 | 出错／10.02 | — | `execute@46577` `extensions/vector_crypto/zvkned_insts.sail:374:2`，同一循环入口的首次拆片取值数 2 → 33 | `extensions/vector_crypto/zvkned_insts.sail:374:2` | `python3 output/clause-screen4-20261201/scripts/repro.py VAESZ_VS 120` |
| `VCLMUL_VX` | 10.01 | 到限／121.33 | 1 | `execute@43995` `extensions/vector_crypto/zvbc_insts.sail:87:24`，screen4 记录循环入口拆出 4 个取值，screen3 日志无该入口拆片 | `write_vreg_extra@116` `extensions/V/vext_control.sail:478:2` | `python3 output/clause-screen4-20261201/scripts/repro.py VCLMUL_VX 120` |
| `VIOTA_M` | 15.79 | 出错／9.27 | 0 | `execute@33118` `extensions/V/vext_mask_insts.sail:314:2`，同一 IR 站点首次出现的新区域结果 UnknownFiniteDomain → success（screen4 日志第 1396 行） | `extensions/V/vext_mask_insts.sail:333:15` | `python3 output/clause-screen4-20261201/scripts/repro.py VIOTA_M 120` |
| `VMVRTYPE` | 11.80 | 到限／120.68 | 4 | `execute@19535` `extensions/V/vext_arith_insts.sail:1488:2`，同一循环入口的首次拆片取值数 3 → 4 | `execute@19604` `extensions/V/vext_arith_insts.sail:1496:16` | `python3 output/clause-screen4-20261201/scripts/repro.py VMVRTYPE 120` |
| `VSM3C_VI` | 33.29 | 到限／121.37 | 2 | `execute@49206` `extensions/vector_crypto/zvksh_insts.sail:86:2`，同一循环入口的首次拆片取值数 2 → 17 | `set_V_bits@8` `extensions/V/vext_regs.sail:244:45` | `python3 output/clause-screen4-20261201/scripts/repro.py VSM3C_VI 120` |
| `VSM3ME_VV` | 44.81 | 到限／126.90 | 2 | `execute@48779` `extensions/vector_crypto/zvksh_insts.sail:38:2`，同一循环入口的首次拆片取值数 2 → 17 | `execute@48703` `extensions/vector_crypto/zvksh_insts.sail:23:2` | `python3 output/clause-screen4-20261201/scripts/repro.py VSM3ME_VV 120` |

首个差异优先取两版共同站点中首次出现的新区域结果。其次检查循环入口的拆片记录及原生查询变化。查询按 Sail 位置和用途配对，累计耗时需增加至少 5 个线程秒。并行 worker 的先后顺序会变，表中站点记录可观察差异。 [回退证据](../../output/clause-screen4-20261201/reports/regressions.tsv)

## Sail 断言与出错

screen3 的 7 项旧「出错」都有程序到限记录。旧结果中未完成路径大于 0，按本轮口径全部重归为到限。screen4 以实际 DAG 和收尾证据重新判定。

| Clause | screen3 断言点 | screen3 未完成 | screen4 结果／未完成／断言叶 |
| --- | --- | --- | --- |
| `VFWMACCBF16_VF` | `extensions/bfloat16/zvfbfwma_insts.sail:80:2` | 1 | 到限／1／1 |
| `VLSEGFFTYPE` | `extensions/V/vext_mem_insts.sail:177:2` | 80 | 到限／80／24 |
| `VLSEGTYPE` | `extensions/V/vext_mem_insts.sail:96:2` | 80 | 到限／80／24 |
| `VLSSEGTYPE` | `extensions/V/vext_mem_insts.sail:303:2` | 80 | 到限／80／24 |
| `VSSEGTYPE` | `extensions/V/vext_mem_insts.sail:238:2` | 85 | 到限／80／24 |
| `VSSSEGTYPE` | `extensions/V/vext_mem_insts.sail:365:2` | 85 | 到限／80／24 |
| `VVTYPE` | `extensions/V/vext_control.sail:353:2` | 346 | 到限／778／0 |

[断言口径原始证据](../../output/clause-screen4-20261201/reports/screen3-assertions.json)

Sail 断言是模型内的合法终态。SymbolicLength 是执行器在位宽仍为符号值时返回的错误，归入「不支持」。 [原语实现](../../.worktree/isla-clause-screen4-20261201/isla-lib/src/primop.rs#L3237)

| Clause／秒档 | 类别及错误信息 | 首个出错位置或最后在途位置 | 复现 |
| --- | --- | --- | --- |
| `MASKTYPEI`／120 | panic／thread 'main' (187393) panicked at isla-lib/src/executor/path_cache/validate.rs:823:9: 缓存路径签名重复 | `isla-lib/src/executor/path_cache/validate.rs:823:9`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py MASKTYPEI 120` |
| `MVVCOMPRESS`／120 | panic／thread '<unnamed>' (1265269) panicked at isla-lib/src/primop_util/merge_terms.rs:35:18: internal error: entered unreachable code: 汇合只定义值、守卫和连接 | `isla-lib/src/primop_util/merge_terms.rs:35:18`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py MVVCOMPRESS 120` |
| `NITYPE`／120 | 不支持／Symbolic (bit)vector length in get_slice_int | `prelude/prelude.sail:139:32`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py NITYPE 120` |
| `NVTYPE`／120 | 不支持／Symbolic (bit)vector length in get_slice_int | `prelude/prelude.sail:139:32`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py NVTYPE 120` |
| `NXTYPE`／120 | 不支持／Symbolic (bit)vector length in get_slice_int | `prelude/prelude.sail:139:32`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py NXTYPE 120` |
| `VAESDF`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:41:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESDF 120` |
| `VAESDM`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:98:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESDM 120` |
| `VAESEF`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:156:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESEF 120` |
| `VAESEM`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:213:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESEM 120` |
| `VAESKF1_VI`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:253:5`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESKF1_VI 120` |
| `VAESKF2_VI`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:307:5`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESKF2_VI 120` |
| `VAESZ_VS`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkned_insts.sail:374:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VAESZ_VS 120` |
| `VFUNARY0`／120 | 执行错误／Error: push canceled | `execute@26223` `extensions/V/vext_fp_insts.sail:418:2`，出错前最后在途位置：merge_inflight #6，task=295，登记年龄 1.018 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py VFUNARY0 120` |
| `VGHSH_VV`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkg_insts.sail:23:5`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VGHSH_VV 120` |
| `VGMUL_VV`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvkg_insts.sail:69:5`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VGMUL_VV 120` |
| `VIOTA_M`／120 | 执行错误／Type error: prefix_popcount output width Symbolic(Sym { id: 1730 }) | `extensions/V/vext_mask_insts.sail:333:15`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py VIOTA_M 120` |
| `VITYPE`／120 | RSS 保护终止／触及 16 GiB RSS 门槛 | `get_shift_amount@36` `extensions/V/vext_utils_insts.sail:607:34`，出错前最后在途位置：merge_inflight #6，task=297，登记年龄 0.17 秒，相邻 IR PC 37 | `python3 output/clause-screen4-20261201/scripts/repro.py VITYPE 120` |
| `VSHA2MS_VV`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvknhab_insts.sail:43:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VSHA2MS_VV 120` |
| `VSM4K_VI`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvksed_insts.sail:23:5`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py VSM4K_VI 120` |
| `VXTYPE`／120 | panic／thread '<unnamed>' (1229063) panicked at isla-lib/src/smt/no_smt.rs:425:37: no entry found for key | `isla-lib/src/smt/no_smt.rs:425:37`，首个可用出错位置 | `python3 output/clause-screen4-20261201/scripts/repro.py VXTYPE 120` |
| `ZVKSHA2TYPE`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvknhab_insts.sail:186:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py ZVKSHA2TYPE 120` |
| `ZVKSM4RTYPE`／120 | 栈溢出／fatal runtime error: stack overflow, aborting | `extensions/vector_crypto/zvksed_insts.sail:98:2`，出错前最后在途位置：最后已返回的 SMT 查询 | `python3 output/clause-screen4-20261201/scripts/repro.py ZVKSM4RTYPE 120` |
| `AMO`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `read_ram@16` `core/phys_mem_interface.sail:131:6`，出错前最后在途位置：merge_inflight #21，task=308，登记年龄 1.04 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py AMO 600` |
| `FVFMTYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `execute@36390` `extensions/V/vext_fp_vm_insts.sail:110:2`，出错前最后在途位置：merge_inflight #35，task=281，登记年龄 17.308 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FVFMTYPE 600` |
| `FVVTYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `execute@24600` `extensions/V/vext_fp_insts.sail:42:2`，出错前最后在途位置：merge_inflight #32，task=302，登记年龄 4.524 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FVVTYPE 600` |
| `FWFTYPE`／600 | OOM／16 GiB scope OOM | `execute@30229` `extensions/V/vext_fp_insts.sail:1278:2`，出错前最后在途位置：merge_inflight #16，task=281，登记年龄 166.131 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWFTYPE 600` |
| `FWVFMATYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `execute@29941` `extensions/V/vext_fp_insts.sail:1208:2`，出错前最后在途位置：merge_inflight #30，task=283，登记年龄 44.321 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWVFMATYPE 600` |
| `FWVFTYPE`／600 | OOM／16 GiB scope OOM | `execute@29689` `extensions/V/vext_fp_insts.sail:1137:2`，出错前最后在途位置：merge_inflight #27，task=282，登记年龄 124.662 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWVFTYPE 600` |
| `FWVTYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `execute@25995` `extensions/V/vext_fp_insts.sail:349:2`，出错前最后在途位置：merge_inflight #13，task=278，登记年龄 38.683 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWVTYPE 600` |
| `FWVVMATYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `float_decompose@39` `sail/lib/float/common.sail:67:17`，出错前最后在途位置：merge_inflight #30，task=280，登记年龄 0.07 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWVVMATYPE 600` |
| `FWVVTYPE`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `execute@25412` `extensions/V/vext_fp_insts.sail:206:2`，出错前最后在途位置：merge_inflight #17，task=281，登记年龄 68.285 秒 | `python3 output/clause-screen4-20261201/scripts/repro.py FWVVTYPE 600` |
| `STORECON`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `privLevel_bits_forwards@22` `core/types.sail:73:2`，出错前最后在途位置：merge_inflight #31，task=275，登记年龄 0.085 秒，相邻 IR PC 21 | `python3 output/clause-screen4-20261201/scripts/repro.py STORECON 600` |
| `VFUNARY1`／600 | RSS 保护终止／触及 16 GiB RSS 门槛 | `csr_name_map_backwards@954` `pmp/pmp_regs.sail:219:41`，出错前最后在途位置：merge_inflight #26，task=281，登记年龄 4.87 秒，相邻 IR PC 951 | `python3 output/clause-screen4-20261201/scripts/repro.py VFUNARY1 600` |

## 600 秒重点复测

### STORECON 与分段访存

| Clause | screen3 → screen4 结果／秒 | 峰值 RSS GiB | 提交任务数 | 活动峰值 | 排队峰值 | 未完成路径 |
| --- | --- | --- | --- | --- | --- | --- |
| `STORECON` | 出错／510.40 → 出错／528.70 | 16.04 → 16.01 | 22 → 20 | 22 → 20 | 0 → 0 | — |
| `VLXSEGTYPE` | 出错／294.35 → 到限／603.76 | 15.98 → 14.03 | 176 → 176 | 32 → 32 | 144 → 144 | 176 |
| `VSXSEGTYPE` | 出错／550.11 → 到限／603.30 | 15.97 → 13.70 | 176 → 176 | 32 → 32 | 144 → 144 | 176 |
| `VLRETYPE` | 出错／476.17 → 到限／603.32 | 15.94 → 9.41 | 16 → 16 | 16 → 16 | 0 → 0 | 16 |

screen3 四项都因内存保护退出。本轮跑到程序收尾或外限的有 `VLXSEGTYPE`、`VSXSEGTYPE`、`VLRETYPE`。

本轮仍触发内存保护的有 `STORECON`。

提交任务数与排队峰值仍和 screen3 一致的有 `VLXSEGTYPE`、`VSXSEGTYPE`、`VLRETYPE`。

提交任务数与排队峰值取 MERGE_STATS，提前终止时取最后可用快照。活动峰值取 MEMORY_STATS。 峰值 RSS 取子进程回收值、/proc 高水位和日志高水位中的最大值。scope OOM 时以停止前观测为下界。 [screen3 内存证据](../../output/clause-screen4-20261201/reports/screen3-pmp-evidence.json) · [分叉与内存诊断](result-pmp-rss50.md)

### AMO

| 档位 | 结果／秒 | 未完成 | 峰值 RSS GiB | checked_mem_read@13 全部原生查询 次／线程秒 | translateAddr 全部原生查询 次／线程秒 | translateAddr 分支可行性｜出口义务 次／线程秒 |
| --- | --- | --- | --- | --- | --- | --- |
| screen3 引用 retest42（1200 秒） | 到限／1212.97 | 164 | 26.69 | 33／13342.45 | 20／4273.80 | 10／4249.48｜10／24.33 |
| screen3 二进制补跑（600 秒） | 出错／356.74 | — | 16.04 | 0／0.00 | 0／0.00 | 0／0.00｜0／0.00 |
| screen4（600 秒） | 出错／339.31 | — | 16.08 | 0／0.00 | 10／25.75 | 0／0.00｜10／25.75 |

screen4 600 秒档在 339.31 秒触发 RSS 保护终止，缺少最终未完成路径数。 最后一次内存快照为 32 个活动任务、132 个排队任务。 120 秒档写出部分 DAG，记录 164 条未完成路径。

120 秒档两版的未完成路径数为 164 → 164。

两站点为 sys/mem.sail:224:6 与 sys/vmem.sail:442:4。计数取已经返回并记录的原生查询，耗时按线程累加。 程序停止或 RSS 保护可能截断正在执行的查询。retest42 用另一版本和 32 GiB 上限，同档另补跑 screen3 二进制。 [历史 AMO 数据](result-retest42.md) · [各档查询和退出证据](../../output/clause-screen4-20261201/reports/attempts.json)

### 浮点向量

| Clause | screen3 600 秒结果／秒 | screen3 数据 | screen4 600 秒结果／秒 | 未完成 | screen4 最后在途或首错 |
| --- | --- | --- | --- | --- | --- |
| `FVFMATYPE` | 到限／645.26 | 同节点补跑 | 到限／602.46 | 24 | `float_decompose@69` `sail/lib/float/common.sail:71:17` |
| `FVFMTYPE` | 到限／645.37 | 同节点补跑 | 出错／550.89 | — | `execute@36390` `extensions/V/vext_fp_vm_insts.sail:110:2` |
| `FVFTYPE` | 到限／630.27 | 原档 | 到限／603.93 | 39 | `float_decompose@83` `sail/lib/float/common.sail:69:10` |
| `FVVMATYPE` | 到限／630.39 | 原档 | 到限／602.87 | 24 | `csr_name_map_backwards@359` `core/interrupt_regs.sail:170:41` |
| `FVVMTYPE` | 到限／630.47 | 原档 | 完成／261.40 | 0 | — |
| `FVVTYPE` | 到限／630.23 | 原档 | 出错／508.73 | — | `execute@24600` `extensions/V/vext_fp_insts.sail:42:2` |
| `FWFTYPE` | 缺测 | 缺测 | 出错／275.32 | — | `execute@30229` `extensions/V/vext_fp_insts.sail:1278:2` |
| `FWVFMATYPE` | 缺测 | 缺测 | 出错／475.89 | — | `execute@29941` `extensions/V/vext_fp_insts.sail:1208:2` |
| `FWVFTYPE` | 缺测 | 缺测 | 出错／430.29 | — | `execute@29689` `extensions/V/vext_fp_insts.sail:1137:2` |
| `FWVTYPE` | 缺测 | 缺测 | 出错／219.97 | — | `execute@25995` `extensions/V/vext_fp_insts.sail:349:2` |
| `FWVVMATYPE` | 到限／630.32 | 原档 | 出错／472.08 | — | `float_decompose@39` `sail/lib/float/common.sail:67:17` |
| `FWVVTYPE` | 到限／623.58 | 原档 | 出错／289.61 | — | `execute@25412` `extensions/V/vext_fp_insts.sail:206:2` |
| `RFVVTYPE` | 到限／630.48 | 原档 | 到限／602.57 | 4 | `execute@37222` `extensions/V/vext_fp_red_insts.sail:60:4` |
| `RFWVVTYPE` | 到限／630.14 | 原档 | 到限／601.43 | 1 | `execute@37456` `extensions/V/vext_fp_red_insts.sail:139:4` |
| `VFNCVTBF16_F_F_W` | 缺测 | 缺测 | 完成／526.32 | 0 | — |
| `VFNUNARY0` | 缺测 | 缺测 | 到限／603.43 | 20 | `write_vreg_extra@16` `extensions/V/vext_control.sail:472:23` |
| `VFUNARY1` | 缺测 | 缺测 | 出错／421.14 | — | `csr_name_map_backwards@954` `pmp/pmp_regs.sail:219:41` |
| `VFWMACCBF16_VF` | 缺测 | 缺测 | 到限／648.83 | — | `execute@51490` `extensions/bfloat16/zvfbfwma_insts.sail:82:2` |
| `VFWMACCBF16_VV` | 缺测 | 缺测 | 到限／605.66 | 1 | `execute@51251` `extensions/bfloat16/zvfbfwma_insts.sail:27:2` |
| `VFWUNARY0` | 到限／604.00 | 原档 | 到限／602.99 | 16 | `vregidx_offset_range@9` `extensions/V/vext_regs.sail:16:91` |

screen3 原档覆盖 9 项，FVFMATYPE 和 FVFMTYPE 同节点补跑已收尾。其余 9 项按追加指令取消，表中记为「缺测」。 [历史浮点补测](result-retest42.md) · [补测全表](../../output/clause-screen4-20261201/reports/results-600.tsv)

## 到限聚类

600 秒档 9 项完成、20 项到限、11 项出错。

按短档最后在途 Sail 函数聚为 30 类。通用 execute 按 Sail 文件细分。 每类取 1–2 个代表，优先覆盖重点项、回退项及有历史同档结果的项。浮点向量另补测短档到限项。

| 短档卡点 | 项数 | 600 秒代表 | 结果／秒，未完成路径，最后在途或首错 |
| --- | --- | --- | --- |
| csr_name_map_backwards | 8 | `FVVMTYPE`、`FVVTYPE` | 完成／261.40，0 条，— · 出错／508.73，— 条，`execute@24600` `extensions/V/vext_fp_insts.sail:42:2` |
| pt_walk | 7 | `VSXSEGTYPE`、`AMO` | 到限／603.30，176 条，`write_ram@6` `core/phys_mem_interface.sail:89:21` · 出错／339.31，— 条，`read_ram@16` `core/phys_mem_interface.sail:131:6` |
| pmpMatchAddr | 6 | `VLRETYPE` | 到限／603.32，16 条，`physaddrbits_zero_extend@0` `core/phys_mem_interface.sail:71:67` |
| execute / extensions/V/vext_arith_insts.sail | 5 | `MASKTYPEV` | 完成／235.68，0 条，— |
| execute / extensions/vector_crypto/zvbb_insts.sail | 5 | `VCLZ_V` | 到限／607.45，3596 条，`execute@41471` `extensions/vector_crypto/zvbb_insts.sail:256:4` |
| write_vreg_extra | 5 | `FVFTYPE`、`VFWUNARY0` | 到限／603.93，39 条，`float_decompose@83` `sail/lib/float/common.sail:69:10` · 到限／602.99，16 条，`vregidx_offset_range@9` `extensions/V/vext_regs.sail:16:91` |
| execute / extensions/V/vext_vm_insts.sail | 4 | `VICMPTYPE` | 完成／316.53，0 条，— |
| pmaCheck | 4 | `STORECON`、`VLXSEGTYPE` | 出错／528.70，— 条，`privLevel_bits_forwards@22` `core/types.sail:73:2` · 到限／603.76，176 条，`mem_read_request_is_ifetch<b,u,RRISCV_strong_access>@1` `sail/lib/concurrency_interface/read_write_v1.sail:124:10` |
| pmpCheck | 3 | `C_LW` | 到限／605.40，1 条，`pmpCheck@80` `pmp/pmp_control.sail:123:6` |
| execute / extensions/V/vext_fp_insts.sail | 2 | `FWFTYPE`、`FWVTYPE` | 出错／275.32，— 条，`execute@30229` `extensions/V/vext_fp_insts.sail:1278:2` · 出错／219.97，— 条，`execute@25995` `extensions/V/vext_fp_insts.sail:349:2` |
| execute / extensions/V/vext_fp_red_insts.sail | 2 | `RFVVTYPE`、`RFWVVTYPE` | 到限／602.57，4 条，`execute@37222` `extensions/V/vext_fp_red_insts.sail:60:4` · 到限／601.43，1 条，`execute@37456` `extensions/V/vext_fp_red_insts.sail:139:4` |
| float_decompose | 2 | `FVVMATYPE`、`FVFMATYPE` | 到限／602.87，24 条，`csr_name_map_backwards@359` `core/interrupt_regs.sail:170:41` · 到限／602.46，24 条，`float_decompose@69` `sail/lib/float/common.sail:71:17` |
| phys_access_check | 2 | `C_FLD` | 到限／605.49，1 条，`pmpMatchAddr@95` `pmp/pmp_control.sail:89:33` |
| pmpReadAddrReg | 2 | `C_FSD` | 到限／606.14，1 条，`pte_is_invalid@43` `sys/vmem_pte.sail:88:5` |
| set_V_bits | 2 | `VFNUNARY0` | 到限／603.43，20 条，`write_vreg_extra@16` `extensions/V/vext_control.sail:472:23` |
| translateAddrWithPBMT | 2 | `C_LBU` | 完成／309.11，0 条，— |
| translateDataAddr | 2 | `C_LH` | 完成／359.44，0 条，— |
| _get_Fcsr_FFLAGS | 1 | `FWVVTYPE` | 出错／289.61，— 条，`execute@25412` `extensions/V/vext_fp_insts.sail:206:2` |
| accrue_fflags | 1 | `VFWMACCBF16_VF` | 到限／648.83，— 条，`execute@51490` `extensions/bfloat16/zvfbfwma_insts.sail:82:2` |
| assert_vector_num_elem | 1 | `VFWMACCBF16_VV` | 到限／605.66，1 条，`execute@51251` `extensions/bfloat16/zvfbfwma_insts.sail:27:2` |
| bool_bit_backwards | 1 | `VSSSEGTYPE` | 到限／604.42，80 条，`phys_access_check@9` `sys/mem.sail:182:5` |
| checked_mem_read | 1 | `VSRETYPE` | 到限／604.52，4 条，`pmpReadAddrReg@42` `pmp/pmp_regs.sail:75:2` |
| execute / extensions/Zicbom/zicbom_insts.sail | 1 | `ZICBOM` | 完成／122.95，0 条，— |
| execute / extensions/bfloat16/zvfbfmin_insts.sail | 1 | `VFNCVTBF16_F_F_W` | 完成／526.32，0 条，— |
| execute / extensions/vector_crypto/zvksh_insts.sail | 1 | `VSM3ME_VV` | 到限／606.82，208 条，`execute@48703` `extensions/vector_crypto/zvksh_insts.sail:23:2` |
| ieee_is_snan | 1 | `FVFMTYPE` | 出错／550.89，— 条，`execute@36390` `extensions/V/vext_fp_vm_insts.sail:110:2` |
| init_masked_source | 1 | `RMVVTYPE` | 完成／226.08，0 条，— |
| pmpAddrMatchType_encdec_backwards | 1 | `C_LHU` | 完成／476.09，0 条，— |
| rsqrt7 | 1 | `VFUNARY1` | 出错／421.14，— 条，`csr_name_map_backwards@954` `pmp/pmp_regs.sail:219:41` |
| vmem_read_addr | 1 | `LOADRES` | 到限／603.21，5 条，`read_ram@16` `core/phys_mem_interface.sail:131:6` |

600 秒档与 screen3 原补测有 21 个相同 clause。 出错 → 出错 1 项、出错 → 到限 3 项、到限 → 出错 3 项、到限 → 到限 9 项、到限 → 完成 2 项、完成 → 完成 3 项。

程序停止时汇报未完成路径。外限或保护终止前缺少计数时表中为「—」。 [到限逐项与 Sail 行号](../../output/clause-screen4-20261201/reports/timeout-by-function.tsv) · [代表选择](../../output/clause-screen4-20261201/reports/followup-selection.json)

## 区域推演拒绝原因

120 秒档有 312 个相同 clause 的两轮终态统计可以配对，600 秒档存档可配对 9 项。 screen4 短档有 327 份终态统计、4 份可用周期快照。 配对表按 [SPECULATION_REJECT_STATS] 累计值计算。时间预算内推进量不同会改变计数。

| 秒档 | 拒绝原因 | screen3 同项 | screen4 同项 | 差值 |
| --- | --- | --- | --- | --- |
| 120 | `UnknownFiniteDomain` | 858,642 | 9,191 | -849,451 |
| 120 | `UnknownDeferredMode` | 71,884 | 15 | -71,869 |
| 120 | `RetryOperand` | 19,496 | 23,139 | +3,643 |
| 120 | `ProgramStopped` | 17,888 | 2,168 | -15,720 |
| 120 | `StateEffect` | 2,742 | 2,934 | +192 |
| 120 | `IncompatibleState` | 168 | 165 | -3 |
| 600 | `UnknownFiniteDomain` | 5,169 | 5,787 | +618 |
| 600 | `RetryOperand` | 766 | 5,882 | +5,116 |
| 600 | `ProgramStopped` | 86 | 92 | +6 |
| 600 | `IncompatibleState` | 12 | 28 | +16 |
| 600 | `UnknownDeferredMode` | 1 | 0 | -1 |
| 600 | `StateEffect` | 0 | 32 | +32 |
| 600 | `Arbitrary` | 0 | 0 | +0 |

短档中拒绝次数变化最大的 8 个可定位站点如下。每项日志最多展开 30 个站点。

| 拒绝原因 | 函数与 Sail 位置 | screen3 → screen4 |
| --- | --- | --- |
| `UnknownFiniteDomain` | `csr_name_map_forwards` `sail/lib/hex_bits.sail:62:46` | 852,643 → 0 |
| `UnknownDeferredMode` | `read_CSR` `postlude/csr_end.sail:17:78` | 70,616 → 0 |
| `RetryOperand` | `execute` `extensions/V/vext_arith_insts.sail:1496:4` | 0 → 10,651 |
| `RetryOperand` | `write_vreg_extra` `extensions/V/vext_control.sail:473:37` | 0 → 6,666 |
| `RetryOperand` | `init_masked_source` `extensions/V/vext_utils_insts.sail:444:14` | 5,334 → 0 |
| `RetryOperand` | `execute` `extensions/V/vext_arith_insts.sail:1236:6` | 3,052 → 0 |
| `RetryOperand` | `execute` `extensions/V/vext_arith_insts.sail:778:6` | 2,673 → 0 |
| `RetryOperand` | `execute` `extensions/V/vext_arith_insts.sail:358:6` | 2,666 → 0 |

短档同项 UnknownFiniteDomain 为 858,642 → 9,191 次。 最大降幅见于 csr_name_map_forwards，RetryOperand 的新增主要见于 execute 和 write_vreg_extra。

[拒绝原因全表](../../output/clause-screen4-20261201/reports/reject-by-reason.tsv) · [按站点](../../output/clause-screen4-20261201/reports/reject-by-site.tsv) · [统计覆盖及截断量](../../output/clause-screen4-20261201/reports/reject-coverage.json)

## 配置与证据

- isarch 固定为启动时主线 `e91f33eefa70c547ddf4dc74ac285299b59be3ff`。在 detached worktree 执行 `cargo build --release --locked --offline --config profile.release.debug=false -j12 --bin isarch`。Rust 1.93.1、Z3 5.4.0 d6c9b4fbb。 [构建日志](../../output/clause-screen4-20261201/build.log)
- 复用 screen3 的 345 项清单、ir-regen27-20261130/rv64d.ir 和 VSXSEGTYPE/scenario.toml。 Sail-RISC-V 2edce019、Sail 446fb477、VLEN 128、ELEN 64。IR SHA-256 `9df191a643bd5b8dee7a13086d81469534a5a7ed95a9c4be3d5eca1ac0b5cd27` 引自生成记录。 [IR 来源](result-ir-regen27.md) · [全符号 TOML](../../output/ir-regen27-20261130/VSXSEGTYPE/scenario.toml)
- `-T 32 --tastic default --path-merging --path-cache-only`，单路径限时 7,200 秒。短档程序／外限 120／165 秒，600 秒档 600／645 秒，都给 45 秒收尾。screen3 的外限为 150／630 秒。 每项 RSS 上限 16 GiB，本机轮询 RSS，4090 同时使用 16 GiB memory scope。 scheduler 优先派给 4090。预热时 4090 短暂并跑 2 项，随后将本机和 4090 的并发分别限制为 3 项和 1 项，为 crypto-regress50 留余量。 共享节点负载会影响墙钟。 [复现脚本](../../output/clause-screen4-20261201/scripts/repro.py) · [短档批次](../../output/clause-screen4-20261201/batch-120.json) · [调度节点](../../output/clause-screen4-20261201/nodes.toml)
- 时段 2026-12-01T20:13:28+08:00 至 2026-12-01T23:19:04+08:00。短档节点分布 public-4090server 82、public-Super-Server 263。 600 秒档节点分布 public-4090server 9、public-Super-Server 31。 [调度退出凭据](../../output/clause-screen4-20261201/reports/queue-status.json) · [首批节点预约归零](../../output/clause-screen4-20261201/reports/scheduler-status.json) · [续批节点预约归零](../../output/clause-screen4-20261201/reports/baseline-extra-status.json)
- 完成要求 DAG 为 complete 且未完成路径为 0。正常终态、Sail 异常终态和 Sail 断言叶均可合法收尾。 当前实现写 complete 仍要求摘要 errors=0。本轮未遇到只含断言叶、未完成为 0 且清单仍为 partial 的结果。 终态、根、叶数量只用于定位。 [DAG 清单实现](../../.worktree/isla-clause-screen4-20261201/src/isarch/path_cache/publish.rs#L262)
- 本机内存盘暂存日志和 DAG，以避开历史数据盘配额中断。报告保留逐项结果和处理后的取证数据。 本轮为只读运行。 [逐项诊断](../../output/clause-screen4-20261201/evidence) · [全部尝试](../../output/clause-screen4-20261201/reports/attempts.tsv)

补测清单生成时监控脚本缺少导入，修复并重启监控后正常提交。短档的调度退出记录和补测使用的输入均已留存。 [监控日志](../../output/clause-screen4-20261201/monitor.log)

根据追加指令，取消 screen3 续批的 9 项，其中 4 项在途、5 项排队。 scheduler 已确认在途进程退出，两批 controller 均已退出，节点预约均为 0，本任务内存盘目录已清理。 [取消清单](../../output/clause-screen4-20261201/reports/baseline-extra-cutoff.json) · [清理核对](../../output/clause-screen4-20261201/reports/cleanup.json)

[600 秒批次](../../output/clause-screen4-20261201/batch-600.json) · [screen3 同档补跑首批](../../output/clause-screen4-20261201/batch-baseline-600.json) · [screen3 浮点同档补跑续批](../../output/clause-screen4-20261201/batch-baseline-extra-600.json)
