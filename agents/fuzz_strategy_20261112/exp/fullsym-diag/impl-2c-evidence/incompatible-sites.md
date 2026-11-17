# 改后 incompatible_state 的位置前 10

这些数据来自最后一组 `ARM_UNSUPPORTED_SNAPSHOT`，只含区域入口与拒绝位置，**不是 summary 的槽／形态前 10**。外层传播可使不同区域入口对应同一个底层拒绝，不能将它们求和作为独立槽根因数。

## after-fullsym-load

| 排名 | 区域入口 function@pc | 拒绝 function@pc | 次数 | 槽／两侧形态 |
| ---: | --- | --- | ---: | --- |
| 1 | `pmaCheck@3` | `pmaCheck@3` | 1204 | 未输出 |
| 2 | `clint_load@128` | `clint_load@128` | 823 | 未输出 |
| 3 | `clint_load@74` | `clint_load@128` | 705 | 未输出 |
| 4 | `pt_walk@226` | `pmaCheck@3` | 698 | 未输出 |
| 5 | `clint_load@38` | `clint_load@128` | 534 | 未输出 |
| 6 | `clint_load@146` | `clint_load@146` | 521 | 未输出 |
| 7 | `clint_load@110` | `clint_load@146` | 499 | 未输出 |
| 8 | `clint_load@92` | `clint_load@146` | 443 | 未输出 |
| 9 | `pt_walk@210` | `pmaCheck@3` | 438 | 未输出 |
| 10 | `clint_load@56` | `clint_load@146` | 376 | 未输出 |

## after-fullsym-store

| 排名 | 区域入口 function@pc | 拒绝 function@pc | 次数 | 槽／两侧形态 |
| ---: | --- | --- | ---: | --- |
| 1 | `pmaCheck@3` | `pmaCheck@3` | 1691 | 未输出 |
| 2 | `clint_load@128` | `clint_load@128` | 1269 | 未输出 |
| 3 | `clint_load@74` | `clint_load@128` | 1015 | 未输出 |
| 4 | `pt_walk@226` | `pmaCheck@3` | 943 | 未输出 |
| 5 | `clint_load@38` | `clint_load@128` | 771 | 未输出 |
| 6 | `pt_walk@210` | `pmaCheck@3` | 529 | 未输出 |
| 7 | `checked_mem_read@13` | `clint_load@128` | 386 | 未输出 |
| 8 | `clint_load@146` | `clint_load@146` | 366 | 未输出 |
| 9 | `clint_load@110` | `clint_load@146` | 327 | 未输出 |
| 10 | `clint_load@92` | `clint_load@146` | 275 | 未输出 |

