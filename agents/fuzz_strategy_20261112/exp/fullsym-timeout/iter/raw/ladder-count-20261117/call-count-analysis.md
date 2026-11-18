# 任务B：只读调用数与2小时估算

适用冻结IR [rv64d.ir](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir)、[当前冻结配置](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/merge-iterate-20261116/inputs/current.toml)。仅解析IR及已有日志，未为计数另跑isarch。

`phys_access_check`是IR内唯一直接调用pmpCheck的函数（55029行），checked_mem_read（55068）／checked_mem_write（55294）各调用它一次；STORE的mem_write_ea不重复做PMP，写值才检查。普通LOAD／STORE只有一次vmem入口，width限定1／2／4／8，split_misaligned（58729）在非逐字节策略下选起址对齐粒度，最多8段。read_pte（57213）是物理Supervisor读取，直接经mem_read_priv到检查，不递归做虚拟地址翻译。

`translate_TLB_miss`（58039）根据Sv39／48／57给pt_walk初始level=2／3／4，递归level递减，最多3／4／5次PTE读。plat_enable_dirty_update=false（配置56行），需要A／D更新时返回异常，不执行write_pte；成功翻译调用add_to_TLB（56989），同页后续拆分可以命中。8字节最多跨2个4KiB页；读PTE不污染TLB、该指令不flush_TLB，所以首次触达每页至多走一次页表。故单条成功架构路径：

`N_arch = S + Σ_j L_j ≤ S + min(S,2)×Lmax ≤ 8+2×5 =18`。

| 情形 | LOAD | STORE |
| --- | ---: | ---: |
| Bare且成功 | S，1–8 | S，1–8 |
| 对齐、Sv39、完整4KiB页表深度 | 4 | 4 |
| 对齐、Sv48／Sv57最深 | 5／6 | 5／6 |
| 8段、同页、Sv57最深 | 13 | 13 |
| 8段、两页、Sv39／48／57最深 | 14／16／18 | 14／16／18 |
| 含访问前异常 | 0–18 | 0–18 |

不依赖TLB复用的更松界是8×(5+1)=48，不把它误写成精确次数。CSR的usable=32没有把内部pmpCheck循环裁到32：循环仍用count64；旧census记录pmpcfg_n的64项均为符号值，未假设第33轮后自动变便宜。

**完整clause的实际工作调用数不能直接写成18。** 若把全部架构控制选择展开后的路径数记为R（不是最终DAG终态数），共享后真实调用数不超过逐路径和18R，再加推演失败后重算D；R与D在这些截断数据中未闭合，因此不能给出完整clause调用数的非条件实测上界。当前可验证下界是每次10分钟启动至少32个长根调用ID；STORE5分钟另一次启动为33，不把重启次数相加。它们只覆盖根诊断，未包含所有嵌套／快速退出调用。旧30秒census（fef41037）有20个实际调用，12个经PTE读取、8个经最终数据写，零观察到返回；它验证调用来源，不是完整次数。它只有3个task ID，也说明不能把task ID数当最终路径数。

末次运行时快照：STORE submitted57／completed26／queued0，LOAD62／24／6；已保留终态20／22。提交数包含调度与尚未结束前沿，完成数含超时，终态中又有PMP前异常，均不是可直接乘的最终R。T32仅为并发上限。把这些数当完整路径数／上界会编造尚未完成的探索。[调用来源](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/ladder-count-20261117/existing-census-pmp-chains.json)／[界与假设](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/ladder-count-20261117/call-count-bounds.json)。

## 与2小时比较

C取任务A每个长调用64轮SMT-only外推，N_eff为折算成这类长调用代价的未共享调用数（含重算）。理想总工作墙钟为`N_eff*C/32`；同一路径的串行PTE／数据调用不能除32，另需看`h*C`关键链。均忽略最终合并／其他SMT／普通IR开销，且假设后续调用与首批一样贵；前提约束、早退出、共享可能降低后续代价，所以这是场景估计，不是严格clause上下界。

| 指令／模型 | C中位数(min) | 2h能容纳的理想N_eff | 对齐Sv39串行4次(h) | Sv57串行6次(h) | 8段两页串行18次(h) |
| --- | ---: | ---: | ---: | ---: | ---: |
| STORE／constant_last_round_64 | 45.3 | 84.8 | 3.02 | 4.53 | 13.59 |
| STORE／linear_round_64_seconds | 107.0 | 35.9 | 7.13 | 10.70 | 32.10 |
| STORE／power_64_seconds | 169.4 | 22.7 | 11.29 | 16.94 | 50.82 |
| LOAD／constant_last_round_64 | 36.8 | 104.4 | 2.45 | 3.68 | 11.03 |
| LOAD／linear_round_64_seconds | 90.2 | 42.6 | 6.01 | 9.02 | 27.06 |
| LOAD／power_64_seconds | 172.2 | 22.3 | 11.48 | 17.22 | 51.66 |

常数末轮延长是假设未来不再变慢的乐观平台场景，不能当数学下界。线性轮成本与累计幂律模型分别给LOAD约90／172分钟、STORE107／169分钟的单次长调用SMT中位数；2h理想N_eff额度仅约23–43。若32个调用都保持同量级，线性模型仅首批已需约90／107分钟，幂律模型已超过2h；再增加调用／串行页表链便更难。当前已经观察到32个长调用但一个完整64轮都未收尾，不能用它们证明所有未来调用同样贵，更不能把早失败路径乘上完整成本。

**结论：目前不能签LOAD或STORE每clause≤2h；在首批长调用代价延续的分页／非对齐场景下，估计明显超出2h。** 没有实际2小时完整跑数，也没有完整R，故不把估算冒称已证明永远不可能。完整clause有效调用数、后续调用成本下降程度和最终收尾开销仍未实测。[所有场景数值](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/ladder-count-20261117/clause-scenarios.json)。
