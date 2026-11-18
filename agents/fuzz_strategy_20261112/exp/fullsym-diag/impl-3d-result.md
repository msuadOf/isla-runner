# 第3d块：3c全符号LOAD／STORE均在两小时内完整完成

**本轮3c通过两小时DAG完整性检查：LOAD 2759.081秒（45.98分钟），STORE 1028.869秒（17.15分钟），均退出0、manifest complete、错误及超时计数全0。** 3a LOAD在5822.697秒触发32GiB单任务RSS保护，没有DAG；3a STORE在5024.726秒完整退出。四项都只跑一次，走已有共享daemon；程序、IR与场景未改，没有提交。

3c在本轮取得了更好的完成和资源结果；**不能把跨节点耗时相除，当作3b＋3c改动的纯加速比**。两个LOAD分别在本机／4090，两个STORE分别在本机／preston。3c两项各三份新代表已经过完整judge；3a STORE的同三份交叉检查单列如下，有限抽查不证明全输入域等价。

## 输入、版本和调度

- 3a使用`.worktree/isla-genmerge-20261114/impl-3b-evidence/isarch-before`。第3b及第3c provenance都明确它是未含3b／3c的3a程序；本轮按这两份provenance定位实际备份，没有重新构建。
- 3c使用`.worktree/isla-genmerge-20261114/target/release/isarch`；二者进入本轮时分别150094920／150098112字节，均复制冻结于本轮inputs。源码HEAD为31a36d2f，继承dirty补丁按各轮来源记录，不能把HEAD当成完整候选内容。
- 原IR为`agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，原场景为`agents/fuzz_strategy_20261112/exp/fullsym-diag/inputs/fullsym.toml`，均原样复制。采用既有fullsym bench参数：指令字段全符号，无新增前态、寄存器钉值或编码约束。这里的全符号只指该既定场景。
- T32、path merging、default、DAG-only、双格式缓存、`--merge-diagnostics summary`；程序预算120m，scheduler外限122m，沿用30s清理，名义外限合计122.5分钟。运行库沿用原task声明的自带glibc与官方Z3 d6c9b4fbb。
- 08:06:21 UTC用append_queue一次追加四项，初始全部排队；约每5–10分钟保存状态（原始时间戳保留），未另起controller、未停daemon、未改共享配置或占用T1。简报称preston暂不可用，但实际daemon在线且自行派了3c STORE；报告按真实节点记录，未自行指定节点。
- [tasks.json](impl-3d-evidence/tasks.json)、[provenance.json](impl-3d-evidence/provenance.json)、[submission.json](impl-3d-evidence/submission.json)、[main-results.json](impl-3d-evidence/main-results.json)；完整命令、文件声明、环境及节点退出凭据均保留。排队和fetch不计入下表任务运行耗时。

## 四项实测

| 指标 | 3a LOAD | 3c LOAD | 3a STORE | 3c STORE |
| --- | ---: | ---: | ---: | ---: |
| 节点 | public-Super-Server | public-4090server | public-Super-Server | preston |
| 运行秒数 | 5822.697 | 2759.081 | 5024.726 | 1028.869 |
| 退出码 | 143 | 0 | 0 | 0 |
| manifest | 无 | complete | complete | complete |
| 2h内完整退出 | 否：RSS保护 | 是 | 是 | 是 |
| 正常／模型异常终态 | 57583／3402（已收集） | 3193／342 | 31363／1512 | 2059／152 |
| RSS采样最大值 GiB | 31.501 | 4.984 | 31.385 | 4.499 |
| 精确峰值RSS | 未知；确认触发32GiB | 未提供 | 未提供 | 未提供 |
| 末完整周期snapshot | 384 | 182 | 332 | 67 |
| 区域尝试 | 670489 | 135291 | 401495 | 68439 |
| 区域成功 | 538626 | 125312 | 342844 | 63172 |
| 区域拒绝 | 131845 | 9979 | 58651 | 5267 |
| 该周期在途 | 18 | 0 | 0 | 0 |
| fork | 64132 | 3536 | 32875 | 2211 |
| 拒绝：incompatible_state | 92615 | 81 | 36564 | 36 |
| 拒绝：region_escaped | 21375 | 3402 | 9500 | 1512 |
| 拒绝：state_effect | 16343 | 1753 | 11915 | 1163 |
| 拒绝：union_payload | 1512 | 1422 | 672 | 632 |
| 拒绝：step_budget | 0 | 3321 | 0 | 1476 |
| 拒绝：register_sequence | 0 | 0 | 0 | 448 |
| 直接槽：missing_arm | 38536 | 0 | 16848 | 0 |
| 直接槽：init_mismatch | 1512 | 504 | 672 | 224 |
| 直接槽：concrete_required | 54 | 54 | 24 | 24 |

3a LOAD的57583／3402只是退出前收集量，完整路径总数未知；其余终态数由complete manifest确认。区域拒绝含向外传播，直接槽根因另计，两者不能相加。各统计行依次打印，不是原子截面。三个complete manifest的错误、执行超时、SMT超时、未完成、遗漏等计数均0。

RSS来自定期保存的scheduler进程组采样，是峰值下界；不能把最终退出后降到几十MiB的RSS当作峰值。3a LOAD的rss_resource_terminated=true、143及execution_confirmed=true共同确认资源保护终止，不误记为2h超时或人工取消。4090／preston scope均为32GiB，oom事件0。详见[sampled-rss.json](impl-3d-evidence/sampled-rss.json)与逐项scheduler-result。

## 相同周期对照

为3a未完成的LOAD保留snapshot182，与3c最后完整周期对齐；STORE取snapshot67。相同编号只是相近的名义周期，线程调度和硬件不同，不能控制机器差异。

| 场景／周期 | 3a尝试／成功／拒绝 | 3c尝试／成功／拒绝 | 3a／3c fork | 3a／3c直接missing_arm | 3a／3c step_budget |
| --- | --- | --- | --- | --- | --- |
| LOAD／182 | 446238／368029／78156 | 135291／125312／9979 | 38344／3536 | 23158／0 | 0／3321 |
| STORE／67 | 148553／124711／23781 | 68439／63172／5267 | 12318／2211 | 6898／0 | 0／1476 |

LOAD该周期已收集正常／异常：3a 29353／1589，3c 3193／342；STORE为3a 8666／457、3c 2059／152。合并后的路径表示承载范围不同，终态条数少不能单独判丢语义，旧版前缀产出多也不能推出更快完成。完整周期和终态原始汇总见[aligned-snapshots.json](impl-3d-evidence/aligned-snapshots.json)、[statistics.json](impl-3d-evidence/statistics.json)。

## 直接槽根因top10

每项只取最后一组完整periodic摘要，不拼signal或不同周期。实际不足10类则全部列出，不补零行。所有组key总和加other均等于total。

| 任务 | 根因位置／槽 | 差异 | 次数 |
| --- | --- | --- | ---: |
| 3a LOAD | `clint_load@128/$59` | missing_arm | 17059 |
| 3a LOAD | `pmaCheck@3/$3` | missing_arm | 13321 |
| 3a LOAD | `clint_load@146/$59` | missing_arm | 7616 |
| 3a LOAD | `pt_walk@345/$13` | init_mismatch | 1512 |
| 3a LOAD | `clint_load@74/$59` | missing_arm | 540 |
| 3a LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 54 |
| 3c LOAD | `pt_walk@345/$13` | init_mismatch | 504 |
| 3c LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 54 |
| 3a STORE | `pmaCheck@3/$3` | missing_arm | 6048 |
| 3a STORE | `clint_load@128/$59` | missing_arm | 4176 |
| 3a STORE | `clint_store@146/$59` | missing_arm | 3720 |
| 3a STORE | `clint_store@110/$59` | missing_arm | 2232 |
| 3a STORE | `pt_walk@345/$13` | init_mismatch | 672 |
| 3a STORE | `clint_load@146/$59` | missing_arm | 432 |
| 3a STORE | `clint_load@74/$59` | missing_arm | 240 |
| 3a STORE | `satp_mode_width_forwards@11/return` | concrete_required | 24 |
| 3c STORE | `pt_walk@345/$13` | init_mismatch | 224 |
| 3c STORE | `satp_mode_width_forwards@11/return` | concrete_required | 24 |

其中pt_walk的init_mismatch在Ok载荷的ppn字段；satp_mode_width_forwards为return要求具体I64。3c完整LOAD／STORE的直接missing_arm均0，原3a热点没有在这两个完整场景中重现。不能据此外推其他clause或其他配置。

## 小规模语义检查

DAG-only不会直接导出具体样本。两个3c缓存先经既有Rust读缓存／导出入口生成代表（class_cap=1、path_cap=1，无新前态约束），各受10分钟外限，保留60／66条完整JSONL代表；两次导出都按外限124退出，不算完整corpus生成。只取三份已经完整写出的代表做完整judge，不扩大抽查规模。3a STORE复用已通过3c judge的相同三份STORE输入做交叉检查。

| 检查 | 结果 | 运行秒数 |
| --- | --- | ---: |
| 3c LOAD新代表 → 3c完整DAG | 3/3通过 | 446.928 |
| 3c STORE新代表 → 3c完整DAG | 3/3通过 | 273.749 |
| 相同三份STORE输入 → 3a完整DAG | 未完成：25分钟外限 | 1503.198 |

3a STORE交叉judge在1503.198秒／124外限结束，退出已确认，未完成全路径集检查，不签收跨版本一致性，也不追加重跑。已返回sample3／4两份记录，具体result、内存、isa_state及ret_val显示一致，但两份pre_registers／post_registers均缺少新代表所记录的mip=0字段；原始逐字段差异保留。缺字段不是已经观察到mip取值改变，本轮不删除该字段后签收，也不扩展调查。该限制不影响原3a STORE的complete DAG或3c各3/3自检结论。

通过要求：每份仅一条接纳且一致的路径，guard_unique和post_unique均true；terminal、完整result、前后寄存器、前后内存及isa_state逐字段严格一致。ret_val是符号显示文本，另记差异，未替代完整result比较；本次检查的差异情况见各semantic-summary。只证明这些输入可用，不是两版全域等价或所有守卫类覆盖证明。

首次LOAD抽查的两次准备失败保留：先漏声明manifest要求存在的JSON格式文件，134／4.598秒；补齐后旧E-cfg样本缺mip前态，143／10.283秒，均未完成语义认证。没有补造寄存器或修改旧样本，后续改从本轮DAG导出。说明见[judge-load-initial-failure.md](impl-3d-evidence/judge-load-initial-failure.md)、[judge-load-second-failure.md](impl-3d-evidence/judge-load-second-failure.md)。3a STORE读入仅用复制manifest的Bin格式声明视图，原双格式缓存、全部路径、分段、来源与样本不变，避免仅为存在检查传输32GB JSON；加载器仍做完整路径／分段往返检查，见[inputs/store-3a-bin-view/README.md](impl-3d-evidence/inputs/store-3a-bin-view/README.md)。

## 结论与下一步边界

1. **3c能在两小时内完整完成本轮fullsym LOAD和STORE。** 两个DAG及有限样本的语义检查分别记录，未以旧E-cfg结论代替本轮实测。
2. 本轮完成／资源结果倾向3c：LOAD在46分钟完整，3a在97分钟被RSS保护；STORE实际耗时17.15对83.75分钟。由于节点不同，不能宣称纯版本加速比。支持工作量变化的直接数据是：完整STORE尝试401495→68439、fork32875→2211、直接missing_arm16848→0；双格式缓存35.355→0.963GiB。LOAD旧版未完成，其前缀计数不与新版完整量硬算收益。
3. **两小时完整性已经不再是3c这两个场景的阻塞。** 剩余通用拒绝最多为region_escaped 3402／1512，其次step_budget 3321／1476；直接槽最集中于pt_walk init_mismatch 504／224。state_effect 1753／1163及STORE register_sequence 448是保留的保护拒绝，不应为降低数字而放宽。数据指向大区域推演成本和剩余状态不一致，但本轮未做逐调用耗时归因，不能确定哪一项优化最值得做；不实现后续优化。

本轮最终进程、预约、文件范围核对见[final-check.json](impl-3d-evidence/final-check.json)。共享daemon及其他会话的任务保持运行，本轮所有请求须有最终退出证据；未修改源码、IR、T1、其他工作树或Git引用，未提交／推送。
