# 全部已执行条件及已结束根区域分布

每项是最外层区域尝试，不是完整clause；pending单列，不混入已结束数。计数来自最后完整日志事件，截断边界见逐项summary。

| 条件 | success | solver_unknown | region_escaped | state_effect | exit | timeout | pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| nosmt-final-load-base-120s | 189 | 23 | 85 | 3 | 2 | 5 | 2 |
| nosmt-final-load-base-30s | 117 | 23 | 80 | 1 | 0 | 0 | 32 |
| nosmt-final-load-keep-30s | 85 | 0 | 13 | 12 | 20 | 12 | 4 |
| nosmt-final-load-none-120s | 291 | 0 | 241 | 82 | 8 | 0 | 32 |
| nosmt-final-load-none-30s | 228 | 0 | 255 | 84 | 12 | 27 | 13 |
| nosmt-final-store-base-30s | 233 | 24 | 95 | 27 | 18 | 32 | 30 |
| nosmt-final-store-keep-30s | 57 | 0 | 8 | 16 | 16 | 13 | 0 |
| nosmt-final-store-none-30s | 274 | 0 | 161 | 80 | 56 | 32 | 32 |
| nosmt-stage1-load-a-30s | 176 | 23 | 95 | 6 | 8 | 8 | 9 |
| nosmt-stage1-load-ab-30s | 45 | 14704 | 239 | 29 | 0 | 0 | 15 |
| nosmt-stage1-load-b-30s | 166 | 23 | 98 | 5 | 2 | 11 | 5 |
| nosmt-stage1-load-base-30s | 190 | 23 | 92 | 11 | 6 | 9 | 14 |
| nosmt-stage1-store-a-30s | 183 | 24 | 88 | 7 | 4 | 10 | 12 |
| nosmt-stage1-store-ab-30s | 37 | 15214 | 229 | 31 | 4 | 0 | 16 |
| nosmt-stage1-store-b-30s | 200 | 24 | 92 | 17 | 8 | 21 | 20 |
| nosmt-stage1-store-base-30s | 185 | 24 | 90 | 8 | 2 | 10 | 13 |
| nosmt-stage2-load-base-30s | 239 | 23 | 113 | 24 | 18 | 32 | 32 |
| nosmt-stage2-load-keep-30s | 69 | 0 | 17 | 0 | 0 | 2 | 7 |
| nosmt-stage2-load-none-30s | 343 | 0 | 288 | 72 | 0 | 32 | 32 |
| nosmt-stage2-store-base-30s | 222 | 24 | 101 | 13 | 12 | 31 | 31 |
| nosmt-stage2-store-keep-30s | 26 | 0 | 8 | 0 | 0 | 1 | 0 |
| nosmt-stage2-store-none-30s | 260 | 0 | 352 | 12 | 0 | 32 | 0 |

## 最终模式的假定安全、无法继续及RSS斜率

计数取逐位置日志／周期快照中最大值，假定安全和结构证明为已记录下界；“终止”是已记录的路径收尾事件。斜率为近似探针时间上所有RSS样本的OLS，不是scope内存斜率。

| 条件 | 结构证明≥ | 假定安全≥ | 未验证断言≥ | 无法继续事件 | RSS斜率 GiB/min |
| --- | ---: | ---: | ---: | ---: | ---: |
| nosmt-final-load-base-120s | 0 | 0 | 0 | 0 | 15.360 |
| nosmt-final-load-base-30s | 0 | 0 | 0 | 0 | 4.595 |
| nosmt-final-load-keep-30s | 64 | 30 | 0 | 0 | 8.131 |
| nosmt-final-load-none-120s | 138 | 116 | 0 | 0 | 42.071 |
| nosmt-final-load-none-30s | 141 | 119 | 0 | 0 | 3.422 |
| nosmt-final-store-base-30s | 0 | 0 | 0 | 0 | 4.910 |
| nosmt-final-store-keep-30s | 75 | 34 | 0 | 6 | 4.394 |
| nosmt-final-store-none-30s | 249 | 138 | 0 | 24 | 3.822 |
