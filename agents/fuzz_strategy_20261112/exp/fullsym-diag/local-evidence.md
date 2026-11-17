# 本机T32诊断：处理后表格

来源为 `inputs/local-runtime-summary.json`；每项仅取最后一组完整快照，不拼接重试或T4结果。完整快照不等于探索完成；终止时在途区域／查询的成本未进入直方图。区域耗时包含嵌套，查询耗时是各线程完成查询的计时之和，均不能直接当进程墙钟占比。

| 项目 | 退出 | 监督秒 | DAG | 正常/模型异常 | fork | 成功合并 | 拒绝 | 完成查询/线程秒 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ecfg_load | 0 | 32.999 | complete | 146/0 | 145 | 1834 | 88 | 10562/59.935 |
| instruction_load | 0 | 221.74 | complete | 1312/0 | 1313 | 17109 | 790 | 99653/2976.226 |
| priv_load | 1 | 2.682 | 未写出 | 0/0 | 4 | 0 | 0 | 12/0.037 |
| satp_load | 0 | 44.589 | complete | 147/0 | 146 | 1858 | 89 | 10682/115.652 |
| pmp_load | 0 | 46.153 | complete | 146/0 | 145 | 1834 | 88 | 10562/75.995 |
| clint_load | 0 | 57.2 | complete | 146/0 | 145 | 1834 | 88 | 10561/46.643 |
| combined5_load | 124 | 360.012 | 未写出 | 2313/153 | 2638 | 32178 | 2686 | 190111/8470.579 |
| fullsym_load | 124 | 360.019 | 未写出 | 2318/132 | 3879 | 38786 | 8836 | 240090/8317.845 |
| ecfg_store | 0 | 34.132 | complete | 146/0 | 145 | 1840 | 88 | 10520/105.244 |
| fullsym_store | 124 | 360.022 | 未写出 | 3724/173 | 5929 | 59667 | 11832 | 367688/8150.049 |

## ecfg_load

快照6，诊断计时31.641秒；完整组7，缺组0，坏行0。区域调用1922，嵌套调用1531，在途区域0，负缓存命中4；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 68 | 46.90% | 72 | 0 | 72 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 63 | 43.45% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 3 | 2.07% | 3 | 0 | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 3 | 2.07% | 3 | 0 | 3 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 2 | 1.38% | 3 | 1 | 2 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 2 | 1.38% | 5 | 1 | 4 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 2 | 1.38% | 2 | 0 | 2 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 1 | 0.69% | 1 | 0 | 1 |
| vmem_read_addr@4 | sys/vmem_utils.sail 131:4 - 132:65 | 1 | 0.69% | 1 | 0 | 1 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 78 | 88.64% |
| state_effect | 8 | 9.09% |
| union_payload | 2 | 2.27% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 78 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 8 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 2 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 72 | {"reject_incompatible_state": 72} |
| pt_walk@226 | 4 | {"ok_merged": 1, "reject_incompatible_state": 4} |
| translate_TLB_miss@79 | 3 | {"reject_state_effect": 3} |
| translate_TLB_miss@103 | 3 | {"reject_state_effect": 3} |
| pt_walk@210 | 2 | {"ok_merged": 1, "reject_incompatible_state": 2} |
| pt_walk@345 | 2 | {"reject_union_payload": 2} |
| translateAddr@102 | 1 | {"reject_state_effect": 1} |
| vmem_read_addr@4 | 1 | {"reject_state_effect": 1} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 1834 | 16.64/92 | 62.77 | [10, 100) | [100, 1000) | 1.050 | 146.458 |
| reject_incompatible_state | 78 | 17.51/134 | 39.47 | [100, 1000) | [100, 1000) | 0.639 | 8.003 |
| reject_union_payload | 2 | 58.00/58 | 18.16 | [10, 100) | [100, 1000) | 0.118 | 0.094 |
| reject_state_effect | 8 | 0.00/0 | 未知 | [0, 1) | [1000, 10000) | 3.120 | 0.000 |

真实查询：完成10562，平均5.675毫秒，最长0.117秒；p50毫秒桶[1, 10)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=59.67；最大已发布断言=102，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 2016 | 9.484 | 15.82% | 0.068 |
| core/range_util.sail 22:23 - 22:60 | 1512 | 7.247 | 12.09% | 0.040 |
| core/range_util.sail 22:2 - 22:60 | 1578 | 6.437 | 10.74% | 0.052 |
| sys/mem.sail 91:8 - 91:22 | 560 | 6.417 | 10.71% | 0.102 |
| 0:0 - 0:0 | 218 | 5.382 | 8.98% | 0.099 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 319 | 5.195 | 8.67% | 0.100 |
| core/range_util.sail 22:23 - 22:39 | 1009 | 4.433 | 7.40% | 0.034 |
| core/range_util.sail 22:2 - 22:20 | 949 | 4.221 | 7.04% | 0.033 |
| sys/mem.sail 83:4 - 83:10 | 288 | 3.673 | 6.13% | 0.117 |
| core/range_util.sail 22:42 - 22:60 | 505 | 2.419 | 4.04% | 0.045 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| vmem_read_addr@4 | reject_state_effect | 3.120 | 0 | 0.000 |
| matching_pma_bits_range@22 | ok_merged | 1.050 | 92 | 0.675 |
| matching_pma_bits_range@22 | ok_merged | 1.019 | 92 | 0.634 |
| matching_pma_bits_range@22 | ok_merged | 1.018 | 92 | 0.659 |
| matching_pma_bits_range@22 | ok_merged | 1.012 | 92 | 0.645 |

## instruction_load

快照43，诊断计时219.727秒；完整组44，缺组0，坏行0。区域调用17899，嵌套调用13779，在途区域0，负缓存命中65；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 612 | 46.61% | 648 | 0 | 648 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 567 | 43.18% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 27 | 2.06% | 27 | 0 | 27 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 27 | 2.06% | 27 | 0 | 27 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 18 | 1.37% | 27 | 9 | 18 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 18 | 1.37% | 45 | 9 | 36 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 18 | 1.37% | 18 | 0 | 18 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 9 | 0.69% | 9 | 0 | 9 |
| vmem_read_addr@4 | sys/vmem_utils.sail 131:4 - 132:65 | 7 | 0.53% | 7 | 0 | 7 |
| width_enc_forwards@9 | 1517:0 - 0:0 | 2 | 0.15% | 0 | 0 | 0 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 702 | 88.86% |
| state_effect | 70 | 8.86% |
| union_payload | 18 | 2.28% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 702 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 70 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 18 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 648 | {"reject_incompatible_state": 648} |
| pt_walk@226 | 36 | {"ok_merged": 9, "reject_incompatible_state": 36} |
| translate_TLB_miss@79 | 27 | {"reject_state_effect": 27} |
| translate_TLB_miss@103 | 27 | {"reject_state_effect": 27} |
| pt_walk@210 | 18 | {"ok_merged": 9, "reject_incompatible_state": 18} |
| pt_walk@345 | 18 | {"reject_union_payload": 18} |
| translateAddr@102 | 9 | {"reject_state_effect": 9} |
| vmem_read_addr@4 | 7 | {"reject_state_effect": 7} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 17109 | 16.13/92 | 66.67 | [100, 1000) | [1000, 10000) | 5.881 | 6575.424 |
| reject_incompatible_state | 702 | 17.33/134 | 43.10 | [100, 1000) | [1000, 10000) | 3.628 | 248.886 |
| reject_union_payload | 18 | 58.00/58 | 22.04 | [100, 1000) | [1000, 10000) | 1.253 | 9.249 |
| reject_state_effect | 70 | 0.00/0 | 未知 | [0, 1) | [1, 10) | 0.002 | 0.000 |

真实查询：完成99653，平均29.866毫秒，最长0.749秒；p50毫秒桶[10, 100)，p99毫秒桶[100, 1000)。启动查询的平均断言＋assumptions=63.83；最大已发布断言=108，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 18144 | 476.900 | 16.02% | 0.354 |
| core/range_util.sail 22:23 - 22:60 | 13608 | 358.148 | 12.03% | 0.353 |
| core/range_util.sail 22:2 - 22:60 | 14202 | 325.918 | 10.95% | 0.235 |
| core/range_util.sail 22:2 - 22:20 | 8541 | 276.087 | 9.28% | 0.538 |
| sys/platform.sail 30:4 - 30:30 | 1233 | 266.089 | 8.94% | 0.739 |
| core/range_util.sail 22:23 - 22:39 | 9081 | 241.939 | 8.13% | 0.552 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 2871 | 196.906 | 6.62% | 0.579 |
| 0:0 - 0:0 | 2523 | 194.733 | 6.54% | 0.749 |
| sys/mem.sail 91:8 - 91:22 | 5040 | 170.645 | 5.73% | 0.681 |
| sys/mem.sail 83:4 - 83:10 | 2592 | 82.749 | 2.78% | 0.279 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| matching_pma_bits_range@22 | ok_merged | 5.881 | 92 | 4.376 |
| matching_pma_bits_range@22 | ok_merged | 5.600 | 92 | 4.180 |
| matching_pma_bits_range@22 | ok_merged | 5.496 | 92 | 4.093 |
| matching_pma_bits_range@22 | ok_merged | 5.382 | 92 | 3.961 |
| matching_pma_bits_range@22 | ok_merged | 5.371 | 92 | 4.037 |

## priv_load

快照0，诊断计时0.873秒；完整组1，缺组0，坏行0。区域调用0，嵌套调用0，在途区域0，负缓存命中0；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| get_xLPE@1 | extensions/cfi/zicfilp_regs.sail 25:4 - 25:11 | 1 | 25.00% | 0 | 0 | 0 |
| get_xLPE@6 | extensions/cfi/zicfilp_regs.sail 26:4 - 26:14 | 1 | 25.00% | 0 | 0 | 0 |
| get_xLPE@11 | extensions/cfi/zicfilp_regs.sail 27:4 - 27:8 | 1 | 25.00% | 0 | 0 | 0 |
| get_xLPE@26 | extensions/cfi/zicfilp_regs.sail 31:4 - 31:21 | 1 | 25.00% | 0 | 0 | 0 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |

| 实际拒绝位置 | 次数 |
| --- | --- |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |

真实查询：完成12，平均3.044毫秒，最长0.011秒；p50毫秒桶[0, 1)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=2.17；最大已发布断言=3，最大assumptions=1，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| 0:0 - 0:0 | 4 | 0.032 | 88.65% | 0.011 |
| extensions/cfi/zicfilp_regs.sail 25:4 - 25:11 | 2 | 0.002 | 6.02% | 0.001 |
| extensions/cfi/zicfilp_regs.sail 26:4 - 26:14 | 2 | 0.001 | 1.87% | 0.000 |
| extensions/cfi/zicfilp_regs.sail 31:4 - 31:21 | 2 | 0.001 | 1.78% | 0.000 |
| extensions/cfi/zicfilp_regs.sail 27:4 - 27:8 | 2 | 0.001 | 1.68% | 0.000 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |

## satp_load

快照8，诊断计时42.860秒；完整组9，缺组0，坏行0。区域调用1947，嵌套调用1551，在途区域0，负缓存命中4；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 69 | 47.26% | 73 | 0 | 73 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 63 | 43.15% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 3 | 2.05% | 3 | 0 | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 3 | 2.05% | 3 | 0 | 3 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 2 | 1.37% | 3 | 1 | 2 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 2 | 1.37% | 5 | 1 | 4 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 2 | 1.37% | 2 | 0 | 2 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 1 | 0.68% | 1 | 0 | 1 |
| vmem_read_addr@4 | sys/vmem_utils.sail 131:4 - 132:65 | 1 | 0.68% | 1 | 0 | 1 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 79 | 88.76% |
| state_effect | 8 | 8.99% |
| union_payload | 2 | 2.25% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 79 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 8 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 2 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 73 | {"reject_incompatible_state": 73} |
| pt_walk@226 | 4 | {"ok_merged": 1, "reject_incompatible_state": 4} |
| translate_TLB_miss@79 | 3 | {"reject_state_effect": 3} |
| translate_TLB_miss@103 | 3 | {"reject_state_effect": 3} |
| pt_walk@210 | 2 | {"ok_merged": 1, "reject_incompatible_state": 2} |
| pt_walk@345 | 2 | {"reject_union_payload": 2} |
| translateAddr@102 | 1 | {"reject_state_effect": 1} |
| vmem_read_addr@4 | 1 | {"reject_state_effect": 1} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 1858 | 16.65/92 | 65.07 | [10, 100) | [1000, 10000) | 2.405 | 295.623 |
| reject_incompatible_state | 79 | 17.39/134 | 42.28 | [100, 1000) | [1000, 10000) | 1.434 | 15.804 |
| reject_union_payload | 2 | 58.00/58 | 21.16 | [100, 1000) | [100, 1000) | 0.194 | 0.172 |
| reject_state_effect | 8 | 0.00/0 | 未知 | [0, 1) | [1000, 10000) | 6.072 | 0.000 |

真实查询：完成10682，平均10.827毫秒，最长0.252秒；p50毫秒桶[1, 10)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=62.09；最大已发布断言=105，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 2044 | 19.747 | 17.07% | 0.074 |
| core/range_util.sail 22:23 - 22:60 | 1533 | 14.824 | 12.82% | 0.072 |
| core/range_util.sail 22:2 - 22:60 | 1599 | 13.665 | 11.82% | 0.088 |
| sys/mem.sail 91:8 - 91:22 | 568 | 13.618 | 11.77% | 0.252 |
| core/range_util.sail 22:23 - 22:39 | 1022 | 8.899 | 7.69% | 0.053 |
| core/range_util.sail 22:2 - 22:20 | 956 | 8.837 | 7.64% | 0.061 |
| 0:0 - 0:0 | 218 | 8.689 | 7.51% | 0.177 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 319 | 8.580 | 7.42% | 0.140 |
| sys/mem.sail 83:4 - 83:10 | 292 | 5.691 | 4.92% | 0.102 |
| core/range_util.sail 22:42 - 22:60 | 511 | 3.482 | 3.01% | 0.056 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| vmem_read_addr@4 | reject_state_effect | 6.072 | 0 | 0.000 |
| matching_pma_bits_range@22 | ok_merged | 2.405 | 92 | 1.622 |
| matching_pma_bits_range@22 | ok_merged | 2.103 | 92 | 1.440 |
| matching_pma_bits_range@22 | ok_merged | 2.098 | 92 | 1.373 |
| matching_pma_bits_range@22 | ok_merged | 2.051 | 92 | 1.334 |

## pmp_load

快照8，诊断计时44.032秒；完整组9，缺组0，坏行0。区域调用1922，嵌套调用1531，在途区域0，负缓存命中4；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 68 | 46.90% | 72 | 0 | 72 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 63 | 43.45% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 3 | 2.07% | 3 | 0 | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 3 | 2.07% | 3 | 0 | 3 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 2 | 1.38% | 3 | 1 | 2 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 2 | 1.38% | 5 | 1 | 4 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 2 | 1.38% | 2 | 0 | 2 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 1 | 0.69% | 1 | 0 | 1 |
| vmem_read_addr@4 | sys/vmem_utils.sail 131:4 - 132:65 | 1 | 0.69% | 1 | 0 | 1 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 78 | 88.64% |
| state_effect | 8 | 9.09% |
| union_payload | 2 | 2.27% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 78 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 8 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 2 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 72 | {"reject_incompatible_state": 72} |
| pt_walk@226 | 4 | {"ok_merged": 1, "reject_incompatible_state": 4} |
| translate_TLB_miss@79 | 3 | {"reject_state_effect": 3} |
| translate_TLB_miss@103 | 3 | {"reject_state_effect": 3} |
| pt_walk@210 | 2 | {"ok_merged": 1, "reject_incompatible_state": 2} |
| pt_walk@345 | 2 | {"reject_union_payload": 2} |
| translateAddr@102 | 1 | {"reject_state_effect": 1} |
| vmem_read_addr@4 | 1 | {"reject_state_effect": 1} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 1834 | 16.64/92 | 62.77 | [10, 100) | [1000, 10000) | 1.672 | 195.847 |
| reject_incompatible_state | 78 | 17.51/134 | 39.47 | [100, 1000) | [100, 1000) | 0.747 | 8.560 |
| reject_union_payload | 2 | 58.00/58 | 18.16 | [100, 1000) | [100, 1000) | 0.128 | 0.124 |
| reject_state_effect | 8 | 0.00/0 | 未知 | [0, 1) | [1000, 10000) | 3.816 | 0.000 |

真实查询：完成10562，平均7.195毫秒，最长0.149秒；p50毫秒桶[1, 10)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=59.67；最大已发布断言=102，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 2016 | 12.525 | 16.48% | 0.043 |
| core/range_util.sail 22:23 - 22:60 | 1512 | 9.710 | 12.78% | 0.095 |
| core/range_util.sail 22:2 - 22:60 | 1578 | 8.847 | 11.64% | 0.054 |
| sys/mem.sail 91:8 - 91:22 | 560 | 6.999 | 9.21% | 0.105 |
| 0:0 - 0:0 | 218 | 6.258 | 8.24% | 0.139 |
| core/range_util.sail 22:23 - 22:39 | 1009 | 6.180 | 8.13% | 0.042 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 319 | 6.047 | 7.96% | 0.149 |
| core/range_util.sail 22:2 - 22:20 | 949 | 5.697 | 7.50% | 0.042 |
| sys/mem.sail 83:4 - 83:10 | 288 | 3.695 | 4.86% | 0.085 |
| core/range_util.sail 22:42 - 22:60 | 505 | 3.061 | 4.03% | 0.044 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| vmem_read_addr@4 | reject_state_effect | 3.816 | 0 | 0.000 |
| matching_pma_bits_range@22 | ok_merged | 1.672 | 92 | 1.089 |
| matching_pma_bits_range@22 | ok_merged | 1.389 | 92 | 0.861 |
| matching_pma_bits_range@22 | ok_merged | 1.358 | 92 | 0.843 |
| matching_pma_bits_range@22 | ok_merged | 1.337 | 92 | 0.832 |

## clint_load

快照10，诊断计时55.392秒；完整组11，缺组0，坏行0。区域调用1922，嵌套调用1531，在途区域0，负缓存命中4；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 68 | 46.90% | 72 | 0 | 72 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 63 | 43.45% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 3 | 2.07% | 3 | 0 | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 3 | 2.07% | 3 | 0 | 3 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 2 | 1.38% | 3 | 1 | 2 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 2 | 1.38% | 5 | 1 | 4 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 2 | 1.38% | 2 | 0 | 2 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 1 | 0.69% | 1 | 0 | 1 |
| vmem_read_addr@4 | sys/vmem_utils.sail 131:4 - 132:65 | 1 | 0.69% | 1 | 0 | 1 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 78 | 88.64% |
| state_effect | 8 | 9.09% |
| union_payload | 2 | 2.27% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 78 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 8 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 2 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 72 | {"reject_incompatible_state": 72} |
| pt_walk@226 | 4 | {"ok_merged": 1, "reject_incompatible_state": 4} |
| translate_TLB_miss@79 | 3 | {"reject_state_effect": 3} |
| translate_TLB_miss@103 | 3 | {"reject_state_effect": 3} |
| pt_walk@210 | 2 | {"ok_merged": 1, "reject_incompatible_state": 2} |
| pt_walk@345 | 2 | {"reject_union_payload": 2} |
| translateAddr@102 | 1 | {"reject_state_effect": 1} |
| vmem_read_addr@4 | 1 | {"reject_state_effect": 1} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 1834 | 16.64/92 | 62.77 | [10, 100) | [100, 1000) | 1.293 | 118.770 |
| reject_incompatible_state | 78 | 17.51/134 | 39.47 | [100, 1000) | [1000, 10000) | 1.625 | 7.794 |
| reject_union_payload | 2 | 58.00/58 | 18.16 | [10, 100) | [100, 1000) | 0.108 | 0.094 |
| reject_state_effect | 8 | 0.00/0 | 未知 | [0, 1) | [1000, 10000) | 3.679 | 0.000 |

真实查询：完成10561，平均4.417毫秒，最长0.081秒；p50毫秒桶[1, 10)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=59.67；最大已发布断言=102，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 2016 | 7.547 | 16.18% | 0.019 |
| core/range_util.sail 22:23 - 22:60 | 1512 | 5.581 | 11.96% | 0.021 |
| core/range_util.sail 22:2 - 22:60 | 1578 | 5.111 | 10.96% | 0.019 |
| sys/mem.sail 91:8 - 91:22 | 560 | 4.582 | 9.82% | 0.050 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 319 | 4.129 | 8.85% | 0.058 |
| 0:0 - 0:0 | 217 | 3.942 | 8.45% | 0.081 |
| core/range_util.sail 22:23 - 22:39 | 1009 | 3.588 | 7.69% | 0.017 |
| core/range_util.sail 22:2 - 22:20 | 949 | 3.452 | 7.40% | 0.017 |
| sys/mem.sail 83:4 - 83:10 | 288 | 2.504 | 5.37% | 0.040 |
| core/range_util.sail 22:42 - 22:60 | 505 | 2.062 | 4.42% | 0.022 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| vmem_read_addr@4 | reject_state_effect | 3.679 | 0 | 0.000 |
| pt_walk@210 | reject_incompatible_state | 1.625 | 134 | 0.866 |
| pt_walk@226 | reject_incompatible_state | 1.559 | 115 | 0.832 |
| matching_pma_bits_range@22 | ok_merged | 1.293 | 92 | 0.713 |
| pt_walk@226 | reject_incompatible_state | 1.218 | 115 | 0.587 |

## combined5_load

快照70，诊断计时356.765秒；完整组71，缺组0，坏行0。区域调用34939，嵌套调用26463，在途区域75，负缓存命中442；在途查询23，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 951 | 36.05% | 1114 | 0 | 1113 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 689 | 26.12% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 180 | 6.82% | 180 | 0 | 180 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 180 | 6.82% | 180 | 0 | 180 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 99 | 3.75% | 135 | 36 | 99 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 99 | 3.75% | 234 | 36 | 198 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 81 | 3.07% | 81 | 0 | 81 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 54 | 2.05% | 54 | 0 | 54 |
| check_PTE_permission@22 | sys/vmem_pte.sail 147:4 - 147:8 | 45 | 1.71% | 108 | 0 | 108 |
| check_PTE_permission@25 | sys/vmem_pte.sail 150:4 - 150:14 | 45 | 1.71% | 153 | 0 | 153 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 1356 | 50.48% |
| region_escaped | 828 | 30.83% |
| state_effect | 448 | 16.68% |
| union_payload | 54 | 2.01% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 1356 |
| check_PTE_permission@58: sys/vmem_pte.sail 153:25 - 153:97 | 540 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 448 |
| architecture_bits_backwards@42: core/types.sail 61:20 - 61:87 | 198 |
| privLevel_bits_forwards@133: core/types.sail 78:22 - 78:99 | 90 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 54 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 1113 | {"reject_incompatible_state": 1113} |
| check_PTE_permission@48 | 198 | {"reject_region_escaped": 198} |
| pt_walk@226 | 198 | {"ok_merged": 36, "reject_incompatible_state": 162, "reject_region_escaped": 36} |
| translate_TLB_miss@79 | 180 | {"reject_state_effect": 180} |
| translate_TLB_miss@103 | 180 | {"reject_state_effect": 180} |
| check_PTE_permission@25 | 153 | {"reject_region_escaped": 153} |
| check_PTE_permission@22 | 108 | {"reject_region_escaped": 108} |
| pt_walk@210 | 99 | {"ok_merged": 36, "reject_incompatible_state": 81, "reject_region_escaped": 18} |
| architecture_bits_backwards@35 | 90 | {"reject_region_escaped": 90} |
| pt_walk@345 | 81 | {"reject_region_escaped": 27, "reject_union_payload": 54} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 32178 | 14.90/92 | 37.23 | [100, 1000) | [1000, 10000) | 17.661 | 18650.721 |
| reject_region_escaped | 828 | 6.98/58 | 26.20 | [10, 100) | [1000, 10000) | 10.920 | 254.410 |
| reject_incompatible_state | 1356 | 28.38/134 | 29.45 | [100, 1000) | [1000, 10000) | 22.505 | 1076.107 |
| reject_union_payload | 54 | 58.00/62 | 25.14 | [1000, 10000) | >=10000 | 10.349 | 105.875 |
| reject_state_effect | 448 | 0.00/0 | 未知 | [0, 1) | [1, 10) | 0.004 | 0.000 |

真实查询：完成190111，平均44.556毫秒，最长1.990秒；p50毫秒桶[10, 100)，p99毫秒桶[100, 1000)。启动查询的平均断言＋assumptions=34.96；最大已发布断言=58，最大assumptions=5，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 31416 | 1342.207 | 15.85% | 1.146 |
| core/range_util.sail 22:2 - 22:60 | 24438 | 990.336 | 11.69% | 0.788 |
| core/range_util.sail 22:23 - 22:60 | 22064 | 952.117 | 11.24% | 1.484 |
| core/range_util.sail 22:2 - 22:20 | 14944 | 678.460 | 8.01% | 1.566 |
| core/range_util.sail 22:23 - 22:39 | 15236 | 654.348 | 7.72% | 1.930 |
| sys/mem.sail 91:8 - 91:22 | 8259 | 433.815 | 5.12% | 0.899 |
| sys/platform.sail 30:4 - 30:30 | 1899 | 400.601 | 4.73% | 1.990 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 3553 | 390.889 | 4.61% | 1.795 |
| 0:0 - 0:0 | 4061 | 375.366 | 4.43% | 1.633 |
| sys/mem.sail 83:4 - 83:10 | 4454 | 228.931 | 2.70% | 0.704 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |
| prelude/errors.sail:21.41-21.106 | 153 |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| pt_walk@226 | reject_incompatible_state | 22.505 | 115 | 16.995 |
| pt_walk@226 | reject_incompatible_state | 22.143 | 115 | 16.518 |
| pt_walk@226 | reject_incompatible_state | 21.653 | 115 | 16.028 |
| pt_walk@226 | reject_incompatible_state | 19.366 | 115 | 14.414 |
| matching_pma_bits_range@22 | ok_merged | 17.661 | 92 | 13.451 |

## fullsym_load

快照70，诊断计时356.702秒；完整组71，缺组0，坏行0。区域调用47696，嵌套调用34651，在途区域74，负缓存命中672；在途查询20，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 533 | 13.74% | 1247 | 0 | 1243 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 487 | 12.55% | 977 | 480 | 487 |
| clint_load@38 | sys/platform.sail 76:2 - 125:3 | 405 | 10.44% | 811 | 0 | 810 |
| checked_mem_read@13 | sys/mem.sail 202:6 - 207:7 | 405 | 10.44% | 533 | 127 | 405 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 283 | 7.30% | 895 | 115 | 770 |
| clint_load@74 | sys/platform.sail 89:7 - 125:3 | 220 | 5.67% | 767 | 0 | 766 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 191 | 4.92% | 191 | 0 | 191 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 191 | 4.92% | 191 | 0 | 191 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 142 | 3.66% | 144 | 0 | 142 |
| clint_load@128 | sys/platform.sail 109:7 - 125:3 | 128 | 3.30% | 852 | 0 | 852 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 7139 | 80.79% |
| region_escaped | 913 | 10.33% |
| state_effect | 678 | 7.67% |
| union_payload | 106 | 1.20% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 2400 |
| clint_load@128: sys/platform.sail 109:7 - 125:3 | 2395 |
| clint_load@146: sys/platform.sail 115:7 - 125:3 | 2221 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 678 |
| check_PTE_permission@58: sys/vmem_pte.sail 153:25 - 153:97 | 598 |
| architecture_bits_backwards@42: core/types.sail 61:20 - 61:87 | 198 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 106 |
| privLevel_bits_forwards@133: core/types.sail 78:22 - 78:99 | 90 |
| satp_mode_width_forwards@11: sys/vmem.sail 329:2 - 329:6 | 81 |
| clint_load@74: sys/platform.sail 89:7 - 125:3 | 42 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 1243 | {"reject_incompatible_state": 1243} |
| clint_load@128 | 852 | {"reject_incompatible_state": 852} |
| clint_load@38 | 810 | {"reject_incompatible_state": 810} |
| pt_walk@226 | 770 | {"ok_merged": 115, "reject_incompatible_state": 710, "reject_region_escaped": 60} |
| clint_load@74 | 766 | {"reject_incompatible_state": 766} |
| clint_load@146 | 522 | {"reject_incompatible_state": 522} |
| clint_load@110 | 495 | {"reject_incompatible_state": 495} |
| pt_walk@210 | 487 | {"ok_merged": 480, "reject_incompatible_state": 447, "reject_region_escaped": 40} |
| clint_load@92 | 438 | {"reject_incompatible_state": 438} |
| checked_mem_read@13 | 405 | {"ok_merged": 127, "reject_incompatible_state": 405} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 38786 | 7.24/82 | 29.10 | [100, 1000) | [1000, 10000) | 7.741 | 9365.652 |
| reject_region_escaped | 913 | 9.25/58 | 26.92 | [10, 100) | [1000, 10000) | 4.378 | 234.686 |
| reject_incompatible_state | 7139 | 22.49/74 | 28.64 | [100, 1000) | [1000, 10000) | 10.725 | 5410.812 |
| reject_union_payload | 106 | 58.30/62 | 27.38 | [1000, 10000) | [1000, 10000) | 3.568 | 166.615 |
| reject_state_effect | 678 | 0.00/0 | 未知 | [0, 1) | [1, 10) | 0.004 | 0.000 |

真实查询：完成240090，平均34.645毫秒，最长1.234秒；p50毫秒桶[10, 100)，p99毫秒桶[100, 1000)。启动查询的平均断言＋assumptions=27.79；最大已发布断言=53，最大assumptions=5，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 15063 | 608.645 | 7.32% | 0.711 |
| core/range_util.sail 22:23 - 22:60 | 11300 | 463.901 | 5.58% | 0.723 |
| core/range_util.sail 22:2 - 22:60 | 11325 | 432.073 | 5.19% | 1.234 |
| core/range_util.sail 22:2 - 22:20 | 7864 | 312.403 | 3.76% | 0.783 |
| sys/mem.sail 91:8 - 91:22 | 7125 | 267.617 | 3.22% | 0.631 |
| core/range_util.sail 22:23 - 22:39 | 7611 | 227.459 | 2.73% | 0.489 |
| sys/mem.sail 83:4 - 83:10 | 4980 | 199.820 | 2.40% | 0.928 |
| 1062:0 - 0:0 | 6368 | 188.523 | 2.27% | 0.299 |
| sys/platform.sail 103:10 - 103:40 | 4440 | 172.052 | 2.07% | 0.602 |
| 0:0 - 0:0 | 2560 | 153.849 | 1.85% | 0.828 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |
| prelude/errors.sail:21.41-21.106 | 132 |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| pt_walk@210 | reject_incompatible_state | 10.725 | 70 | 8.181 |
| pt_walk@210 | reject_incompatible_state | 10.341 | 70 | 7.841 |
| pt_walk@210 | reject_incompatible_state | 9.537 | 70 | 6.719 |
| pt_walk@210 | reject_incompatible_state | 9.011 | 70 | 6.057 |
| pt_walk@210 | reject_incompatible_state | 8.394 | 70 | 5.952 |

## ecfg_store

快照6，诊断计时31.202秒；完整组7，缺组0，坏行0。区域调用1928，嵌套调用1534，在途区域0，负缓存命中4；在途查询0，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 68 | 46.90% | 72 | 0 | 72 |
| add_to_TLB@141 | sys/vmem_tlb.sail 160:2 - 160:12 | 63 | 43.45% | 0 | 0 | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 3 | 2.07% | 3 | 0 | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 3 | 2.07% | 3 | 0 | 3 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 2 | 1.38% | 3 | 1 | 2 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 2 | 1.38% | 5 | 1 | 4 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 2 | 1.38% | 2 | 0 | 2 |
| translateAddr@102 | sys/vmem.sail 391:2 - 421:3 | 1 | 0.69% | 1 | 0 | 1 |
| vmem_write_addr@3 | sys/vmem_utils.sail 183:2 - 184:63 | 1 | 0.69% | 1 | 0 | 1 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 78 | 88.64% |
| state_effect | 8 | 9.09% |
| union_payload | 2 | 2.27% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 78 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 8 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 2 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 72 | {"reject_incompatible_state": 72} |
| pt_walk@226 | 4 | {"ok_merged": 1, "reject_incompatible_state": 4} |
| translate_TLB_miss@79 | 3 | {"reject_state_effect": 3} |
| translate_TLB_miss@103 | 3 | {"reject_state_effect": 3} |
| pt_walk@210 | 2 | {"ok_merged": 1, "reject_incompatible_state": 2} |
| pt_walk@345 | 2 | {"reject_union_payload": 2} |
| translateAddr@102 | 1 | {"reject_state_effect": 1} |
| vmem_write_addr@3 | 1 | {"reject_state_effect": 1} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 1840 | 16.60/92 | 62.74 | [10, 100) | [1000, 10000) | 1.964 | 287.357 |
| reject_incompatible_state | 78 | 17.51/134 | 39.47 | [100, 1000) | [1000, 10000) | 1.157 | 12.045 |
| reject_union_payload | 2 | 58.00/58 | 18.16 | [10, 100) | [100, 1000) | 0.220 | 0.170 |
| reject_state_effect | 8 | 0.00/0 | 未知 | [0, 1) | [1000, 10000) | 4.609 | 0.000 |

真实查询：完成10520，平均10.004毫秒，最长0.157秒；p50毫秒桶[1, 10)，p99毫秒桶[10, 100)。启动查询的平均断言＋assumptions=59.55；最大已发布断言=102，最大assumptions=7，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 2016 | 17.754 | 16.87% | 0.058 |
| core/range_util.sail 22:23 - 22:60 | 1512 | 14.255 | 13.55% | 0.076 |
| core/range_util.sail 22:2 - 22:60 | 1578 | 13.662 | 12.98% | 0.048 |
| sys/mem.sail 91:8 - 91:22 | 560 | 9.451 | 8.98% | 0.157 |
| core/range_util.sail 22:23 - 22:39 | 1009 | 9.218 | 8.76% | 0.069 |
| core/range_util.sail 22:2 - 22:20 | 949 | 8.661 | 8.23% | 0.074 |
| sys/vmem_tlb.sail 160:2 - 160:12 | 319 | 8.063 | 7.66% | 0.136 |
| 0:0 - 0:0 | 151 | 6.132 | 5.83% | 0.137 |
| sys/mem.sail 83:4 - 83:10 | 288 | 5.155 | 4.90% | 0.068 |
| core/range_util.sail 22:42 - 22:60 | 505 | 3.703 | 3.52% | 0.045 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| vmem_write_addr@3 | reject_state_effect | 4.609 | 0 | 0.000 |
| matching_pma_bits_range@22 | ok_merged | 1.964 | 92 | 1.309 |
| matching_pma_bits_range@22 | ok_merged | 1.913 | 92 | 1.181 |
| matching_pma_bits_range@22 | ok_merged | 1.883 | 92 | 1.240 |
| matching_pma_bits_range@22 | ok_merged | 1.870 | 92 | 1.234 |

## fullsym_store

快照65，诊断计时357.029秒；完整组66，缺组0，坏行0。区域调用71564，嵌套调用49747，在途区域65，负缓存命中1518；在途查询20，完成且中断的查询0。

前十普通fork位置；同一位置的合并计数含推演内调用，不能除以fork数作成功率。

| 函数/pc | Sail位置 | fork | 占全部fork | 合并调用 | 成功 | 拒绝 |
| --- | --- | --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 768 | 12.95% | 1684 | 0 | 1684 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 602 | 10.15% | 1222 | 617 | 602 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 450 | 7.59% | 1235 | 177 | 1052 |
| clint_load@38 | sys/platform.sail 76:2 - 125:3 | 440 | 7.42% | 880 | 0 | 880 |
| checked_mem_read@13 | sys/mem.sail 202:6 - 207:7 | 440 | 7.42% | 440 | 0 | 440 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 399 | 6.73% | 399 | 0 | 399 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 396 | 6.68% | 396 | 0 | 396 |
| clint_load@74 | sys/platform.sail 89:7 - 125:3 | 356 | 6.00% | 1094 | 0 | 1092 |
| checked_mem_write@6 | sys/mem.sail 265:4 - 265:11 | 328 | 5.53% | 328 | 0 | 328 |
| checked_mem_write@13 | sys/mem.sail 267:6 - 272:7 | 327 | 5.52% | 327 | 0 | 327 |

| 拒绝原因 | 次数 | 占拒绝 |
| --- | --- | --- |
| incompatible_state | 8488 | 71.74% |
| region_escaped | 1634 | 13.81% |
| state_effect | 1525 | 12.89% |
| union_payload | 185 | 1.56% |

| 实际拒绝位置 | 次数 |
| --- | --- |
| clint_load@128: sys/platform.sail 109:7 - 125:3 | 3303 |
| pmaCheck@3: sys/mem.sail 83:4 - 83:10 | 3122 |
| check_PTE_permission@58: sys/vmem_pte.sail 153:25 - 153:97 | 1494 |
| clint_load@146: sys/platform.sail 115:7 - 125:3 | 1375 |
| htif_store@400: sys/platform.sail 321:18 - 321:59 | 870 |
| sail_mem_write@44: .worktree/runner-memory-enum/output/memory-enum-20261107/toolchain/sail-src/lib/concurrency_interface/read_write_v1.sail 241:20 - 241:68 | 655 |
| clint_store@146: sys/platform.sail 180:9 - 190:3 | 414 |
| pt_walk@345: sys/vmem.sail 140:12 - 144:13 | 185 |
| clint_store@110: sys/platform.sail 168:9 - 190:3 | 126 |
| clint_load@74: sys/platform.sail 89:7 - 125:3 | 112 |

| 区域入口 | 拒绝次数 | 结果分类 |
| --- | --- | --- |
| pmaCheck@3 | 1684 | {"reject_incompatible_state": 1684} |
| clint_load@128 | 1219 | {"reject_incompatible_state": 1219} |
| clint_load@74 | 1092 | {"reject_incompatible_state": 1092} |
| pt_walk@226 | 1052 | {"ok_merged": 177, "reject_incompatible_state": 916, "reject_region_escaped": 136} |
| clint_load@38 | 880 | {"reject_incompatible_state": 880} |
| pt_walk@210 | 602 | {"ok_merged": 617, "reject_incompatible_state": 522, "reject_region_escaped": 80} |
| check_PTE_permission@48 | 487 | {"reject_region_escaped": 487} |
| checked_mem_read@13 | 440 | {"reject_incompatible_state": 440} |
| translate_TLB_miss@79 | 399 | {"reject_state_effect": 399} |
| check_PTE_permission@25 | 398 | {"reject_region_escaped": 398} |

逐区域成本含嵌套；断言平均数是完成查询所见断言＋assumptions，不是变量数。

| 结果 | 完成次数 | 每次查询均值/最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 | 累计SMT秒（重叠） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ok_merged | 59667 | 6.92/82 | 34.48 | [10, 100) | [1000, 10000) | 7.245 | 8155.278 |
| reject_region_escaped | 1634 | 10.48/58 | 32.65 | [10, 100) | [1000, 10000) | 4.225 | 330.210 |
| reject_incompatible_state | 8488 | 26.82/185 | 35.06 | [100, 1000) | [1000, 10000) | 16.957 | 4780.315 |
| reject_state_effect | 1525 | 0.00/0 | 未知 | [0, 1) | [0, 1) | 0.003 | 0.000 |
| reject_union_payload | 185 | 57.94/62 | 30.61 | [1000, 10000) | [1000, 10000) | 5.658 | 192.288 |

真实查询：完成367688，平均22.166毫秒，最长1.045秒；p50毫秒桶[10, 100)，p99毫秒桶[100, 1000)。启动查询的平均断言＋assumptions=33.64；最大已发布断言=58，最大assumptions=5，两者不一定来自同次查询。变量／AST数未测。

| 真实查询位置 | 完成数 | 累计线程秒 | 占已完成SMT计时 | 最长秒 |
| --- | --- | --- | --- | --- |
| sys/pma.sail 112:6 - 114:52 | 20424 | 505.946 | 6.21% | 0.333 |
| core/range_util.sail 22:23 - 22:60 | 15195 | 374.413 | 4.59% | 0.704 |
| core/range_util.sail 22:2 - 22:60 | 15332 | 354.553 | 4.35% | 0.520 |
| core/range_util.sail 22:2 - 22:20 | 10761 | 287.134 | 3.52% | 0.470 |
| 1062:0 - 0:0 | 12896 | 245.808 | 3.02% | 0.195 |
| sys/mem.sail 91:8 - 91:22 | 9900 | 217.041 | 2.66% | 0.299 |
| core/range_util.sail 22:23 - 22:39 | 10375 | 185.238 | 2.27% | 0.345 |
| 0:0 - 0:0 | 3541 | 161.935 | 1.99% | 0.613 |
| sys/mem.sail 83:4 - 83:10 | 6736 | 160.102 | 1.96% | 0.453 |
| sys/platform.sail 30:4 - 30:30 | 2811 | 143.674 | 1.76% | 0.407 |

| 已接纳模型异常抛出位置 | 次数 |
| --- | --- |
| prelude/errors.sail:21.41-21.106 | 173 |

wall最贵的已完成区域前五（可嵌套，不能相加）：

| 函数/pc | 结果 | wall秒 | 查询数 | 包含的SMT秒 |
| --- | --- | --- | --- | --- |
| clint_store@38 | reject_incompatible_state | 16.957 | 185 | 12.291 |
| clint_store@38 | reject_incompatible_state | 14.330 | 185 | 10.582 |
| clint_store@74 | reject_incompatible_state | 13.657 | 147 | 9.903 |
| clint_store@38 | reject_incompatible_state | 13.420 | 185 | 9.840 |
| clint_store@38 | reject_incompatible_state | 13.181 | 185 | 9.057 |

