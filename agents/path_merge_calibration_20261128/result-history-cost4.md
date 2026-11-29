# 后续段与后续片的化简代价

**前片历史占冻结 SD `n=4` 首段化简时间估计的 83.2%。** 前缀扫描中的原生化简累计 111.14 秒，是本轮观测到的主要消费点。`n=2` 第二段写侧 PMP 的化简时间估计中，本片前段占 50.8%，前片占 30.0%。能归属到具体种类的节点里，绝大多数来自其它定义。按简报选择跨片修复，略过前缀扫描和分支投影中已证明互斥的断言。另在 Rust 测试里复现了守卫缩写使 `n=2` 读宽留下 29 个候选，修复后唯一候选为 4 字节。 [简报](brief-history-cost4.md) · [分账数据](../../.worktree/isla-history-cost4-20261129/artifacts/history-account.tsv)

**SD 提速后仍超过 1.5 倍门槛。** `n=4` 首段译址 **234.44 → 126.92 秒**，相对 `n=1` 首段，译址和写侧 PMP 分别为 **2.74／2.04 倍**。`n=2` 第二段写侧 PMP 为首段的 **3.14 倍**。SD 完成 `n=4` 首段写入和第二段 5 笔 PTE。LOAD 第二段读侧 PMP 在 4090／本机分别是首段的 **3.68／3.23 倍**，两场均到限缺少第二段实际读宽。SD 整组 `@298`、LOAD 整组 `@277` 均到限缺测。最终候选 `4fc6865b` 的全矩阵 1,260 格逐格一致。 [SD 计时](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-sd-timings.json) · [LOAD 本机计时](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-load-local-timings.json) · [最终矩阵](../../.worktree/isla-history-cost4-20261129/artifacts/matrix-final-comparison.json)

## 冻结分账

基点为 Isla `d995a40c`，探针提交为 `9e17bc02`。冻结 SD 为 `0x0020b023`，LOAD 为 `0x0000b103`，两者共用原 RV64D IR。4090 分账及复验使用官方 Z3 5.4.0 `d6c9b4fbb`、`public-4090server`、`-T 32`。SD 程序／调度限时 1200／1260 秒，LOAD 600／630 秒。分账收到 `n=4` 首段页表返回后发送 TERM，程序退出 124，包装器退出 0，调度器确认执行结束。共享节点负载会影响墙钟。 [SD 冻结任务](../../.worktree/isla-history-cost4-20261129/artifacts/input-account-sd/task.json) · [LOAD 冻结任务](../../.worktree/isla-history-cost4-20261129/artifacts/input-base-load/task.json) · [IR 来源](result-ptwalk-return.md#实验配置) · [分账收尾](../../.worktree/isla-history-cost4-20261129/artifacts/account-result/stdout.log)

符号水位以片或段开始后的第一个可分配编号为准。片水位为 `474 → 54800 → 170322`，`n=2` 两段水位为 `54803 → 111280`。探针保留原生 AST 图，在每次调用内对节点去重。按节点首次观测到的定义绑定和定义站点归属，遇到共享节点沿用既有标签。化简记录原生输入，翻译记录通过绑定取得的输入，翻译独占计时扣除嵌套翻译及原生化简。表中把每次实测时间按各桶节点比例分配，表示估计份额。Z3 内部没有逐节点计时。共享节点、化简中新建的节点和无法直接关联到四类专用站点的节点会影响种类归因。 [原始逐调用记录](../../.worktree/isla-history-cost4-20261129/artifacts/history-account.trace.gz) · [归并程序](../../.worktree/isla-history-cost4-20261129/artifacts/reduce-history.cc)

每格为累计节点访问数／估计秒。共同入口符号早于第一片。没有通过定义绑定读取输入的翻译另计，两个目标窗口分别为 0.0131 和 0.1690 秒。

| 窗口与入口 | 来源 | RAM 版本定义 | 读值等式 | `PreparedFold` 条件 | 守卫 | 其它 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `n=2` 第二段 PMP 化简 | 前片 | 0 | 0 | 0 | 0 | 16,215,878／8.175 |
| 同窗口 | 本片前段 | 0 | 0 | 0 | 377／0.0002 | 27,474,684／13.846 |
| 同窗口 | 本段 | 0 | 0 | 4,034／0.0031 | 0 | 9,601,173／5.219 |
| 同窗口 | 共同入口 | 0 | 0 | 0 | 0 | 38,813／0.020 |
| `n=2` 第二段 PMP 翻译 | 前片 | 0 | 0 | 0 | 0 | 315,798,754／0.0471 |
| 同窗口 | 本片前段 | 0 | 0 | 0 | 32,780／0.0003 | 533,798,277／0.0452 |
| 同窗口 | 本段 | 0 | 0 | 0 | 0 | 437,012,232／0.0421 |
| 同窗口 | 共同入口 | 0 | 0 | 0 | 0 | 776,403／0.0002 |
| `n=4` 首段译址化简 | 前片 | 0 | 78,072／0.0447 | 1／<0.001 | 3,024／0.0020 | 190,985,918／111.953 |
| 同窗口 | 本片前段 | 0 | 0 | 0 | 0 | 0 |
| 同窗口 | 本段 | 0 | 39,060／0.0249 | 20,790／0.0110 | 0 | 35,101,791／22.478 |
| 同窗口 | 共同入口 | 0 | 6,393／0.0036 | 0 | 0 | 129,172／0.0697 |
| `n=4` 首段译址翻译 | 前片 | 0 | 156,016／0.00008 | 2／<0.00001 | 47,734／0.0038 | 2,652,788,655／0.8627 |
| 同窗口 | 本片前段 | 0 | 0 | 0 | 0 | 0 |
| 同窗口 | 本段 | 0 | 80,058／0.00006 | 0 | 0 | 774,804,895／0.2249 |
| 同窗口 | 共同入口 | 0 | 17,671／0.00030 | 0 | 0 | 3,597,475／0.0070 |

`n=2` 两段写侧 PMP 分别化简 5,771／5,791 次，单次 0.788／4.708 毫秒，相差 5.97 倍。第二段的 `translate_exp` 为 93,183 次、独占累计 0.148 秒。`n=4` 首段译址化简 39,508 次、累计 134.587 秒、每次 3.407 毫秒，`n=1` 首段每次 0.488 毫秒。前片占 `n=4` 首段翻译总时间估计的 68.4%，翻译独占累计 1.268 秒。 `n=4` 的 5 笔 PTE 均读取 RAM 版本 0。 [逐段计时](../../.worktree/isla-history-cost4-20261129/artifacts/account-timings.json)

| `n=4` 首段译址的消费者 | 调用次数 | 处理的前片断言次数 | 累计秒 | 其中原生化简秒 |
| --- | ---: | ---: | ---: | ---: |
| 义务前缀扫描 | 140 | 5,004 | 112.100 | 111.143 |
| 分支结构判定及候选排除 | 23,749 | 573 | 10.145 | 3.914 |
| 定义翻译 | 43,863 | 由上两行追踪其断言入口 | 125.833 | 13.152 |
| 原生查询的缓冲断言翻译 | 0 | 0 | 0 | 0 |
| 出口义务认证 | 0 | 0 | 0 | 0 |

消费者总耗时包含嵌套调用。原生化简按最外层消费者登记。前缀扫描的化简耗时中，99.310 秒归于前片节点。`n=2` 第二段 PMP 窗口内，分支结构判定及候选排除累计 12.747 秒，定义翻译累计 11.126 秒，无新增前片断言扫描。旧定义可经当前定义的绑定传入，故这段仍会化简历史节点。表中 RAM 版本、汇合条件与守卫的专用标签份额均很小，当前证据仅支持前片消费修复。本片前段的大头仍为其它定义，简报的携带数据缩写和汇合条件改写缺少直接归因。 [消费者明细](../../.worktree/isla-history-cost4-20261129/artifacts/history-account.tsv)

另以 `n=2` 首段实写及合并后的 RAM 版本 `111182`、`111183` 为入口，检查它们原生表达式的所有后代节点，包括写地址和写入值共享的节点。与第二段 PMP 原生化简输入重合的首段节点按相同口径估计约 0.529 秒，占该窗口化简的 1.94%。该口径也计入由于其它消费路径而共享的节点。 [RAM 共享节点复核](../../.worktree/isla-history-cost4-20261129/artifacts/ram-overlap.json)

## 修复与定向测试

- 选定本地循环片时，保存该片入口守卫已证明的事实。义务构造和分支投影只消费在当前片可能成立的断言。前缀以保存点身份区分片，缓存变更后按原断言位置处理相应后缀。出口、远端臂导入和祖先回滚沿用完整保存点及义务记录。两项红测分别命中旧断言进入义务前缀和旧断言被翻译进投影缓存，随后验证本片认证、返回前片和事务提交后的完整约束。 [循环片入口](../../.worktree/isla-history-cost4-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L309) · [义务前缀](../../.worktree/isla-history-cost4-20261129/isla-lib/src/smt/deferred_assertions.rs#L400) · [断言投影](../../.worktree/isla-history-cost4-20261129/isla-lib/src/smt/finite_domain/prefix_index.rs#L749) · [义务红测](../../.worktree/isla-history-cost4-20261129/artifacts/red-prefix-r3.log) · [投影红测](../../.worktree/isla-history-cost4-20261129/artifacts/red-branch.log) · [绿测](../../.worktree/isla-history-cost4-20261129/artifacts/green-slice.log)
- 读宽反例中，`s` 以独立布尔常量翻译。候选投影只在普通定义表追踪符号，读不到 `s = G` 的右侧。用真实尾零数、移位和位宽转换构造的 Rust 测试在 `s = ((n == 2) && success)` 下复现 29 个候选。修复后投影能读取缩写右侧，`n=1/2/4/8` 分别只保留 8／4／2／1 字节，无额外原生检查。 [守卫投影](../../.worktree/isla-history-cost4-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L421) · [读宽单测](../../.worktree/isla-history-cost4-20261129/isla-lib/src/smt/finite_domain/tests.rs#L1765) · [29 候选红测](../../.worktree/isla-history-cost4-20261129/artifacts/load-alias-red.log) · [直接与缩写前提绿测](../../.worktree/isla-history-cost4-20261129/artifacts/load-alias-green.log)

## 复验

### 冻结 SD

| 片与段 | 基点译址秒 | 修后译址秒 | 基点写侧 PMP 秒 | 修后写侧 PMP 秒 | 修后已到达站点 |
| --- | ---: | ---: | ---: | ---: | --- |
| `n=1` 首段 | 49.99 | 46.31 | 12.09 | 9.37 | 写 RAM，单片 `@298` |
| `n=2` 首段 | 87.51 | 65.43 | 13.76 | 12.74 | 写 RAM |
| `n=2` 第二段 | 208.87 | 173.50 | 40.50 | 39.96 | 写 RAM，单片 `@298` |
| `n=4` 首段 | 234.44 | 126.92 | — | 19.10 | 写 RAM |
| `n=4` 第二段 | — | — | — | — | 完成 5 笔 PTE，最外层页表返回到限缺测 |
| `n=4` 第三、四段 | — | — | — | — | 到限前未进入 |

- 同片 `n=2` 写侧 PMP 段间比值 **3.14**。原生化简 5,771／5,791 次，单次 0.705／4.480 毫秒，段间比值 **6.35**。两项均超过 1.5。
- `n=4` 首段在 749.88 秒进入，比基点早 126.04 秒。首段译址由 234.44 降到 126.92 秒，化简单次由 3.414 降到 0.879 毫秒。相对修后 `n=1` 首段，译址和写侧 PMP 墙钟为 **2.74／2.04 倍**，化简单次为 **1.96／1.26 倍**。
- `n=1` 和 `n=2` 的单片 `@298` 分别在 121.53 和 749.81 秒。`n=4` 第二段在 1001.35 秒开始。程序到限 124，整组 `@298` 缺测。基点分账按计划在 `n=4` 首段译址后取消，表中该基点写侧窗口为空。 [基点](../../.worktree/isla-history-cost4-20261129/artifacts/account-timings.json) · [修后](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-sd-timings.json) · [复验站点](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-sd-result/fixed-sd-r2/sites.jsonl)

### 冻结 LOAD

4090 上，基点 `n=2` 第二段在 563.31 秒进入读侧 PMP，600 秒程序限时内未返回。最终候选两段读侧 PMP 为 **12.22／44.93 秒**，段间比值 **3.68**。原生化简单次为 0.680／5.308 毫秒，段间比值 7.80。`n=2` 首段在 310.13 秒确定为唯一 4 字节且无需认证重放，第二段在 310.99 秒进入、535.16 秒完成读侧 PMP，到限时未记录第二段 `sail_mem_read@78` 的读宽投影结果。`n=1` 在 121.59 秒到达单片 `@277`，整组 `@277` 到限缺测。 [基点](../../.worktree/isla-history-cost4-20261129/artifacts/base-load-timings.json) · [修后](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-load-timings.json) · [4090 调度终态](../../.worktree/isla-history-cost4-20261129/artifacts/sched-account-sd/queue-status.json)

4090 的第二段到限缺少读宽样本，因此在本机使用同一二进制、冻结输入、`-T 32` 及 600／630 秒补测。本机 `n=2` 两段读侧 PMP 为 **7.09／22.89 秒**，比值 **3.23**。首段在 175.25 秒确定 4 字节并完成实际读取。第二段完成 5 笔 PTE、页表返回和读侧 PMP，程序退出 124 前无第二段读宽记录。`n=1` 在 69.73 秒到达单片 `@277`，`n=2` 单片和整组 `@277` 均缺测。29 个候选的成因和修复已由同形 Rust 测试确认，真实 LOAD 第二段的候选数仍待实测。 [本机计时](../../.worktree/isla-history-cost4-20261129/artifacts/fixed-load-local-timings.json) · [本机调度终态](../../.worktree/isla-history-cost4-20261129/artifacts/sched-fixed-load-local/queue-status.json)

分账、4090 复验、本机 LOAD 及回归的调度器均已确认收尾。两项未发出的过渡候选及一个过渡 LOAD 队列项随最终制品切换而取消。 [4090 结束记录](../../.worktree/isla-history-cost4-20261129/artifacts/sched-account-sd/ended.json) · [本机 LOAD 结束记录](../../.worktree/isla-history-cost4-20261129/artifacts/sched-fixed-load-local/ended.json) · [回归结束记录](../../.worktree/isla-history-cost4-20261129/artifacts/sched-final-regression/ended.json)

### 回归

- 从上层运行 `make -C isla test-path-merge`，输出在数据盘。基点 `d995a40c` 与最终提交 `4fc6865b` 的通用缺省、长跑、B64、B129 共 1,260 格逐格一致。两版均为 1,240 PASS、8 XFAIL、12 TODO。 [逐格比较](../../.worktree/isla-history-cost4-20261129/artifacts/matrix-final-comparison.json) · [完整结果](../../.worktree/isla-history-cost4-20261129/artifacts/matrix-final/results.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 退出 0。1,554 项库单测通过，27 项忽略，3 项过滤。54 项集成测试和 3 项文档测试通过。Python 22 项通过，`cargo fmt` 及格式检查通过。Rust 1.93.1、Sail 0.20.1 `446fb477`、Z3 `d6c9b4fbb`。 [库测试](../../.worktree/isla-history-cost4-20261129/artifacts/lib-final.log) · [Python](../../.worktree/isla-history-cost4-20261129/artifacts/python-final.log) · [最终回归调度](../../.worktree/isla-history-cost4-20261129/artifacts/sched-final-regression/queue-status.json)

## 提交

- Isla 基点 `d995a40c`。分账探针 `probe/history-cost4-20261129@9e17bc02`。
- Isla 私有分支 `perf/history-cost4-20261129`。跨片前缀修复 `1ccb2af1`，读宽前提修复 `4fc6865b`。
