# 其他拒绝位置：旧全局 top30 中可见的子集

槽失败只发生在值合并处。region_escaped 与 state_effect 发生在效应或执行边界检查处，两臂槽／形态／差异类别均不适用，不能补成 missing_arm；union_payload 的槽形态另见主报告。位置数据来自末周期快照，旧接口全局只保留前30项；各类别的尾部无法从日志恢复。

## region_escaped

全部 2233 次，表内 2107 次；未列出的尾部 126 次。分母为本类别全部次数。

| 入口 → 实际拒绝位置 | 次数 | 占本类 |
| --- | ---: | ---: |
| `check_PTE_permission@48 → check_PTE_permission@58` | 597 | 26.74% |
| `check_PTE_permission@25 → check_PTE_permission@58` | 499 | 22.35% |
| `check_PTE_permission@22 → check_PTE_permission@58` | 401 | 17.96% |
| `pt_walk@226 → check_PTE_permission@58` | 190 | 8.51% |
| `pt_walk@210 → check_PTE_permission@58` | 118 | 5.28% |
| `pt_walk@345 → check_PTE_permission@58` | 113 | 5.06% |
| `architecture_bits_backwards@35 → architecture_bits_backwards@42` | 90 | 4.03% |
| `architecture_bits_backwards@22 → architecture_bits_backwards@42` | 63 | 2.82% |
| `architecture_bits_backwards@9 → architecture_bits_backwards@42` | 36 | 1.61% |

## state_effect

全部 1491 次，表内 1484 次；未列出的尾部 7 次。分母为本类别全部次数。

| 入口 → 实际拒绝位置 | 次数 | 占本类 |
| --- | ---: | ---: |
| `translate_TLB_miss@79 → htif_store@400` | 525 | 35.21% |
| `translate_TLB_miss@103 → htif_store@400` | 524 | 35.14% |
| `vmem_read_addr@137 → htif_store@400` | 273 | 18.31% |
| `translateAddr@102 → htif_store@400` | 108 | 7.24% |
| `translateAddr@13 → htif_store@400` | 54 | 3.62% |

## union_payload

全部 291 次，表内 291 次；未列出的尾部 0 次。分母为本类别全部次数。

| 入口 → 实际拒绝位置 | 次数 | 占本类 |
| --- | ---: | ---: |
| `pt_walk@345 → pt_walk@345` | 291 | 100.00% |
