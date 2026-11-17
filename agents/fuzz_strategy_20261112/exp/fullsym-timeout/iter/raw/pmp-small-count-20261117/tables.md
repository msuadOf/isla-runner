## 逐项退出、终态与资源

全部仅诊断，count=N。基线=冻结witness-fast/defer关；候选=冻结deadarm/defer开。程序30s档对应包装35s/调度外限1m，120s档对应125s/3m；两档TERM后均另有5s强杀宽限，调度器原生另有30s清理宽限。程序 `--timeout` 为路径预算，包装为整项墙钟上限。耗时为实际包装观察时间，不是clause完成时间。

| count | clause | 侧 | 路径预算s | 实际包装s | payload rc | 正常/模型异常终态 | 执行错误行/超时诊断行/panic | RSS GiB | 最大已返回SMT s | DAG状态 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| 0 | LOAD | 基线 | 30 | 35 | 124 | 56/6 | 41/61/0 | 2.618 | 14.903 | 无 |
| 0 | LOAD | 候选 | 30 | 35 | 124 | 384/10 | 3/4/0 | 2.584 | 15.977 | 无 |
| 0 | STORE | 基线 | 30 | 35 | 124 | 44/4 | 38/56/0 | 1.908 | 10.482 | 无 |
| 0 | STORE | 候选 | 30 | 36 | 124 | 438/17 | 2/2/0 | 3.228 | 13.547 | 无 |
| 0 | LOAD | 基线 | 120 | 126 | 124 | 138/8 | 21/30/0 | 3.629 | 28.687 | 无 |
| 0 | LOAD | 候选 | 120 | 125 | 124 | 860/13 | 1/1/0 | 4.774 | 77.582 | 无 |
| 0 | STORE | 基线 | 120 | 125 | 124 | 165/5 | 17/25/0 | 4.576 | 26.808 | 无 |
| 0 | STORE | 候选 | 120 | 125 | 124 | 559/16 | 1/1/0 | 4.813 | 54.348 | 无 |
| 2 | LOAD | 基线 | 30 | 36 | 124 | 38/6 | 37/54/0 | 2.724 | 17.104 | 无 |
| 2 | LOAD | 候选 | 30 | 35 | 124 | 350/11 | 4/5/0 | 3.452 | 13.073 | 无 |
| 2 | STORE | 基线 | 30 | 35 | 1 | 31/4 | 41/61/0 | 1.970 | 8.983 | partial |
| 2 | STORE | 候选 | 30 | 36 | 124 | 313/13 | 0/0/0 | 4.404 | 7.466 | 无 |
| 2 | LOAD | 基线 | 120 | 126 | 124 | 69/11 | 51/75/0 | 3.780 | 35.678 | 无 |
| 2 | LOAD | 候选 | 120 | 126 | 124 | 586/15 | 0/0/0 | 4.309 | 36.697 | 无 |
| 2 | STORE | 基线 | 120 | 125 | 124 | 97/5 | 50/74/0 | 4.503 | 40.904 | 无 |
| 2 | STORE | 候选 | 120 | 126 | 124 | 746/14 | 0/0/0 | 4.693 | 25.392 | 无 |
| 4 | LOAD | 基线 | 30 | 35 | 124 | 25/6 | 50/72/0 | 2.773 | 16.625 | 无 |
| 4 | LOAD | 候选 | 30 | 35 | 124 | 225/11 | 3/4/0 | 3.226 | 17.580 | 无 |
| 4 | STORE | 基线 | 30 | 35 | 124 | 28/4 | 40/59/0 | 2.034 | 7.661 | 写出中断（无manifest/必要文件） |
| 4 | STORE | 候选 | 30 | 35 | 124 | 175/11 | 10/11/0 | 3.896 | 15.720 | 无 |
| 4 | LOAD | 基线 | 120 | 125 | 124 | 47/11 | 47/70/0 | 4.165 | 27.132 | 无 |
| 4 | LOAD | 候选 | 120 | 125 | 124 | 551/12 | 0/0/0 | 4.602 | 30.055 | 无 |
| 4 | STORE | 基线 | 120 | 126 | 124 | 52/5 | 41/62/0 | 4.255 | 37.788 | 无 |
| 4 | STORE | 候选 | 120 | 126 | 124 | 379/12 | 0/0/0 | 5.536 | 34.179 | 无 |

“正常”只指 `PATH_CACHE_TERMINAL terminal=normal`，可包含架构异常的正常模型返回；没有DAG时不称完整路径总量，也不称judge一致路径数。sail_exception另列。日志执行错误主要含Timeout，和超时诊断行有重叠；同一诊断ID可能多次打印超时，且包装截断前可能未完全刷出，不相加当作不同失败路径。count=2 STORE基线30s的61行超时对应41个诊断ID，manifest执行超时也是41；其unfinished-paths=0仍不能覆盖已作为execution-timeouts统计的失败。所有一致路径数均未验证。

RSS为周期/信号采样 `VmHWM` 的最大值；未采样尾段可能漏峰。SMT最大值来自已返回SLOW_SMT或候选check事件；未返回查询没有时间值，不构成单次耗时上界。

## 根区域失败 Top

每项列墙钟累计最大的三个根失败位置；单位为跨线程累计秒，不能当作整项墙钟或CPU占比。完整位置、次数、查询数在逐项summary及总summary.json中。solver_unknown是区域拒绝标签，defer的必需查询拒绝也会计入，不能直接解释为Z3返回Unknown。

| count | clause | 侧 | 预算s | Top（位置：原因，次数，根线程秒） |
| --- | --- | --- | ---: | --- |
| 0 | LOAD | 基线 | 30 | pt_walk@157：step_budget，18，226.79s；pt_walk@210：timeout，18，142.56s；split_misaligned@11：timeout，2，53.19s |
| 0 | LOAD | 候选 | 30 | get_X@16：solver_unknown，9，36.82s；pt_walk@210：solver_unknown，33，5.08s；pt_walk@226：solver_unknown，26，3.53s |
| 0 | STORE | 基线 | 30 | pt_walk@157：step_budget，10，60.27s；matching_pma_bits_range@22：timeout，7，47.48s；pt_walk@210：timeout，3，33.85s |
| 0 | STORE | 候选 | 30 | get_X@16：solver_unknown，12，14.42s；pt_walk@210：solver_unknown，60，7.11s；pt_walk@226：solver_unknown，43，4.73s |
| 0 | LOAD | 基线 | 120 | pt_walk@157：step_budget，36，529.29s；pt_walk@226：timeout，4，19.63s；pt_walk@210：timeout，1，14.99s |
| 0 | LOAD | 候选 | 120 | get_X@16：solver_unknown，9，34.28s；pt_walk@210：solver_unknown，95，16.36s；pt_walk@226：solver_unknown，76，10.70s |
| 0 | STORE | 基线 | 120 | pt_walk@157：step_budget，26，333.67s；pt_walk@210：timeout，4，25.52s；pt_walk@226：timeout，1，17.60s |
| 0 | STORE | 候选 | 120 | get_X@16：solver_unknown，12，17.45s；pt_walk@210：solver_unknown，63，9.79s；pt_walk@226：solver_unknown，50，6.38s |
| 2 | LOAD | 基线 | 30 | pt_walk@157：timeout，15，266.62s；split_misaligned@11：timeout，1，27.00s；range_subset@13：timeout，1，0.58s |
| 2 | LOAD | 候选 | 30 | get_X@16：solver_unknown，9，36.19s；pt_walk@210：solver_unknown，28，28.65s；pt_walk@226：solver_unknown，22，20.82s |
| 2 | STORE | 基线 | 30 | pt_walk@157：timeout，9，116.42s；pt_walk@157：step_budget，3，44.87s；matching_pma_bits_range@22：timeout，3，21.01s |
| 2 | STORE | 候选 | 30 | pt_walk@210：solver_unknown，18，18.14s；get_X@16：solver_unknown，12，16.67s；pt_walk@226：solver_unknown，11，9.82s |
| 2 | LOAD | 基线 | 120 | pt_walk@157：step_budget，21，798.30s；pt_walk@210：step_budget，18，760.06s；pt_walk@226：timeout，15，311.40s |
| 2 | LOAD | 候选 | 120 | pt_walk@210：solver_unknown，44，40.59s；get_X@16：solver_unknown，9，38.79s；pt_walk@226：solver_unknown，33，29.08s |
| 2 | STORE | 基线 | 120 | pt_walk@210：step_budget，15，615.66s；pt_walk@157：step_budget，15，373.77s；pt_walk@226：timeout，11，194.82s |
| 2 | STORE | 候选 | 120 | pt_walk@210：solver_unknown，68，63.12s；pt_walk@226：solver_unknown，47，42.18s；get_X@16：solver_unknown，12，16.57s |
| 4 | LOAD | 基线 | 30 | pt_walk@157：timeout，15，125.30s；split_misaligned@11：timeout，2，56.47s；checked_mem_read@6：timeout，4，12.28s |
| 4 | LOAD | 候选 | 30 | get_X@16：solver_unknown，9，40.76s；pt_walk@210：solver_unknown，9，17.14s；pt_walk@226：solver_unknown，3，4.98s |
| 4 | STORE | 基线 | 30 | pt_walk@157：timeout，9，133.13s；pmpCheck@76：timeout，6，14.13s；pmpMatchAddr@15：timeout，2，3.99s |
| 4 | STORE | 候选 | 30 | get_X@16：solver_unknown，12，17.40s；pt_walk@226：solver_unknown，6，11.37s；pt_walk@210：solver_unknown，6，11.05s |
| 4 | LOAD | 基线 | 120 | pt_walk@157：step_budget，16，1248.00s；pt_walk@157：timeout，3，188.44s；pt_walk@210：timeout，14，177.91s |
| 4 | LOAD | 候选 | 120 | pt_walk@210：solver_unknown，46，83.97s；pt_walk@226：solver_unknown，38，59.23s；get_X@16：solver_unknown，9，36.41s |
| 4 | STORE | 基线 | 120 | pt_walk@157：step_budget，13，877.04s；pt_walk@210：timeout，11，311.94s；pt_walk@157：timeout，2，144.47s |
| 4 | STORE | 候选 | 120 | pt_walk@210：solver_unknown，24，46.67s；pt_walk@226：solver_unknown，21，37.62s；get_X@16：solver_unknown，12，17.32s |

## 轮号、区域提交与未完成工作

成功区域计数列使用同协议的merge_timing最终快照，给出全部层级/root数；包含各函数、各PC的分类保留在summary的successful_regions_by_site。候选另有真实region_commit事件，基线冻结版本不输出该事件，缺失不当作零次提交。

| count | clause | 侧 | 预算s | PMP最远轮 | 成功区域 all/root | pmpCheck@76 成功 all/root | 实际PMP提交事件 | 末快照区域在途 | 末内存采样active/queue |
| --- | --- | --- | ---: | ---: | --- | --- | --- | ---: | --- |
| 0 | LOAD | 基线 | 30 | 不适用 | 5879/309 | 0/0 | 未提供 | 32 | 6/0 |
| 0 | LOAD | 候选 | 30 | 不适用 | 7146/791 | 0/0 | 0 | 4 | 32/144 |
| 0 | STORE | 基线 | 30 | 不适用 | 4711/218 | 0/0 | 未提供 | 8 | 2/0 |
| 0 | STORE | 候选 | 30 | 不适用 | 10240/1270 | 0/0 | 0 | 1 | 32/217 |
| 0 | LOAD | 基线 | 120 | 不适用 | 20875/806 | 0/0 | 未提供 | 3 | 32/68 |
| 0 | LOAD | 候选 | 120 | 不适用 | 16337/2074 | 0/0 | 0 | 0 | 32/196 |
| 0 | STORE | 基线 | 120 | 不适用 | 16030/788 | 0/0 | 未提供 | 45 | 32/42 |
| 0 | STORE | 候选 | 120 | 不适用 | 12828/1737 | 0/0 | 0 | 0 | 32/257 |
| 2 | LOAD | 基线 | 30 | 2 | 4666/407 | 52/34 | 未提供 | 26 | 7/0 |
| 2 | LOAD | 候选 | 30 | 2 | 10460/778 | 123/73 | 73 | 11 | 32/132 |
| 2 | STORE | 基线 | 30 | 2 | 3747/293 | 44/21 | 未提供 | 0 | 0/0 |
| 2 | STORE | 候选 | 30 | 2 | 8299/821 | 98/69 | 69 | 0 | 32/126 |
| 2 | LOAD | 基线 | 120 | 2 | 13937/607 | 152/44 | 未提供 | 41 | 32/26 |
| 2 | LOAD | 候选 | 120 | 2 | 17139/1470 | 205/135 | 135 | 0 | 32/253 |
| 2 | STORE | 基线 | 120 | 2 | 11127/598 | 122/43 | 未提供 | 6 | 8/11 |
| 2 | STORE | 候选 | 120 | 2 | 21028/1814 | 241/139 | 139 | 0 | 32/206 |
| 4 | LOAD | 基线 | 30 | 4 | 3693/341 | 29/29 | 未提供 | 3 | 6/1 |
| 4 | LOAD | 候选 | 30 | 4 | 7601/445 | 55/43 | 43 | 25 | 32/95 |
| 4 | STORE | 基线 | 30 | 4 | 3031/259 | 27/18 | 未提供 | 0 | 0/0 |
| 4 | STORE | 候选 | 30 | 4 | 7416/462 | 60/48 | 48 | 9 | 32/96 |
| 4 | LOAD | 基线 | 120 | 4 | 10623/547 | 89/42 | 未提供 | 70 | 32/20 |
| 4 | LOAD | 候选 | 120 | 4 | 23125/1269 | 176/109 | 109 | 0 | 32/178 |
| 4 | STORE | 基线 | 120 | 4 | 8620/444 | 76/37 | 未提供 | 32 | 10/2 |
| 4 | STORE | 候选 | 120 | 4 | 16380/1102 | 126/89 | 89 | 0 | 32/165 |

区域在途是各层区域尝试数，active/queue是带年龄的任务采样，不等于未完成架构路径数，也不与超时行数相加。全部已观察超时诊断行数见首表；包装截断导致未完成路径总数无法闭合。count=0没有PMP循环；count=2/4到达末轮或有局部提交不等于整clause完成。

每路径pmpCheck调用分布未取得：冻结日志只记录区域尝试/提交，缓存事件也没有函数调用/返回事件，缺少完整“终态—调用历史”关联；调用实例、重试或线程数都不能代替每条架构路径的调用数。未新增源码打点或为此另跑实验。

