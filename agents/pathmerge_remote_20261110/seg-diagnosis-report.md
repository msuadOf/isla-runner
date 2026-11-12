# 向量 segment／整寄存器访存超时诊断

2026-11-12；诊断已完成，未修改生产源码、集成树、既有二进制、IR、配置或主队列。

**这组不是一个原因。** 历史第75轮在1145秒外限下留下大量分支和合并障碍；当前round9又实际测出了慢SMT。最明确的是VLXSEGTYPE：地址对齐等查询使9条路径执行失败，另有1次最终收集超时；单纯延长整项外限不能补回这些失败。PMA检查中被静态摘要保守保留的打印副作用，是可通用改进的合并障碍，但尚未量出它的墙钟占比或优化收益。

四个正式代表均跑满1800秒外限，全部退出124：VLSEGTYPE完成路径572、VSSEGTYPE2991、VLRETYPE2741、VLXSEGTYPE122。采样峰值RSS分别10.88／12.88／15.30／20.80GiB，没有触发内存保护。**尚无任何一项“2小时内完整完成”的新证据，也无本组因OOM结束的证据。**

| clause | 瓶颈类别与证据 | 建议下一步／未验证部分 |
| --- | --- | --- |
| VLSEGTYPE | (b)PMA／CLINT合并障碍；(c)3次推演SMT超时：vext_utils_insts.sail:94两次、core/regs.sail:280一次，之后回退继续。1800秒仍有进展 | 先核对不可达打印的效应摘要与有限域算术，再做完整7200秒验证；(a)未验证，(d)未触线 |
| VLSEGFFTYPE | 历史(b)：fork6476，其中pmaCheck3683；循环／副作用拒绝5379。FOF还有截短vl及尾部处理 | 本轮未独立测round9；不能沿用旧has_back_edge判断当前版本，也不能把普通load的测量当FOF结果 |
| VLSSEGTYPE | 历史(b)：fork3062，其中pmaCheck1485；拒绝2372。另有符号stride地址计算 | 本轮未独立测round9；(c)算术耗时、(a)2h及(d)内存原因均未确认 |
| VLXSEGTYPE | (c)已证实：14次独立SMT超时＝4次推演／9次实际执行／1次最终收集；9条实际错误保存了查询。1800秒只有122条完成路径，全部为非法指令或未对齐异常 | 优先分析已保存的对齐检查失败查询及宽算术；再论证通用简化与完整复验。不能只加整项外限；(d)本次未触线，(a)未验证 |
| VSSEGTYPE | (b)PMA／CLINT／内存写入边界；(c)1次推演超时在vext_utils_insts.sail:441，涉及分数LMUL的real_num_elem比较。回退后继续产出2991条路径 | 核对相应有限域幂／除法和不可达打印摘要；尚未验证完整2h，未见实际执行SMT错误或内存触线 |
| VSSSEGTYPE | 历史(b)：fork5861，其中pmaCheck3097；拒绝4781 | 本轮未独立测round9；不能从VSSEGTYPE直接签收stride变体的SMT／内存／2h结论 |
| VSXSEGTYPE | 历史(b)：fork1623，其中pmaCheck818；末次RSS25.06GiB，明显高于普通store，但历史退出是外限 | 本轮未独立测round9；(c)不能由VLXSEGTYPE代替证明，(d)仅高占用未证实为停止原因 |
| VLRETYPE | (b)PMA等副作用边界与持续工作量：1800秒2741条完成路径，最后3220次拒绝全为state_effect；未记录单次SMT超时 | 空闲节点下做一次完整7200秒验证，区分共享竞争与本质规模；成功SMT累计耗时尚未知，(a)未验证，(d)未触线 |
| VSRETYPE | 历史(b)：fork6539，其中pmaCheck3050；拒绝3374，整寄存器vstart及访存遍历仍多 | 本轮未独立测round9；whole-load不能替代whole-store验收，(a)/(c)/(d)尚未确认 |

(b)表示已经定位通用合并障碍，**不表示证明其占最多墙钟时间**；(c)表示实际记录到单次SMT超时。(a)必须由完整7200秒执行证明，不能从30分钟吞吐外推。(d)本次四代表未触发保护，不能据此证明所有历史峰值都小。五个未测clause明确只保留历史判断。

当前配置satp=0，翻译走Bare，**没有PTW页表遍历**；PMP也关闭。九项历史完整fork列表中，assert_sew／assert_nfields／assert_vector_num_elem的fork计数均0，不能把match写法当作已证实的路径爆炸原因。具体数量、源码位置与限制见下文。

## 最后一次历史尝试：每项一行

全部为第75轮 `round75-atomic-bulk-20261111-184536`，外限1145秒，二进制`isarch-vstart-domain`，atomic Z3；默认default／path-merging／T32，同round2 IR和原配置。全部退出124，未生成完整summary，cases为null。`results.jsonl`各行及各项client日志是实际证据。

| clause | 节点／实际秒 | 合并尝试／成功／拒绝 | 拒绝原因 | fork | 末次RSS GiB | 最后进展／来源 |
| --- | --- | --- | --- | ---: | ---: | --- |
| VLSEGTYPE | public-Super-Server／1147.431 | 35530/32219/3287 | has_back_edge=763, state_effect=2483, incompatible_state=29, retry_operand=12 | 4088 | 8.670 | 最后采样运行1143.9s，日志空闲10.0s；[结果行724](../../.worktree/integration-run-20261110/results.jsonl#L724)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/13841dd7c3974c03a2dec1b173e75ee2/console.log) |
| VLSEGFFTYPE | preston／1145.519 | 62515/57114/5379 | has_back_edge=1506, state_effect=3832, incompatible_state=29, retry_operand=12 | 6476 | 12.329 | 最后采样运行1144.0s，日志空闲0.0s；[结果行723](../../.worktree/integration-run-20261110/results.jsonl#L723)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/32a83542d2794ac0ac60ded9ee696d18/console.log) |
| VLSSEGTYPE | public-4090server／1145.896 | 22853/20442/2372 | has_back_edge=685, state_effect=1646, incompatible_state=29, retry_operand=12 | 3062 | 9.020 | 最后采样运行1142.8s，日志空闲10.1s；[结果行725](../../.worktree/integration-run-20261110/results.jsonl#L725)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/3106911bb5b0418bba957853ea869039/console.log) |
| VLXSEGTYPE | public-Super-Server／1148.721 | 7278/6560/675 | has_back_edge=180, state_effect=345, incompatible_state=105, retry_operand=45 | 938 | 23.323 | 最后采样运行1144.0s，日志空闲10.1s；[结果行726](../../.worktree/integration-run-20261110/results.jsonl#L726)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/7df270a21e414cfc9b7867d2c028d7d6/console.log) |
| VSSEGTYPE | public-4090server／1145.824 | 47875/42028/5820 | has_back_edge=1320, state_effect=4459, incompatible_state=29, retry_operand=12 | 7171 | 8.109 | 最后采样运行1141.8s，日志空闲10.1s；[结果行729](../../.worktree/integration-run-20261110/results.jsonl#L729)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/106e7018b0b643bdbf7b903cb6ab799c/console.log) |
| VSSSEGTYPE | public-Super-Server／1147.923 | 38411/33605/4781 | has_back_edge=1190, state_effect=3550, incompatible_state=29, retry_operand=12 | 5861 | 9.179 | 最后采样运行1143.9s，日志空闲10.0s；[结果行730](../../.worktree/integration-run-20261110/results.jsonl#L730)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/efeebed171a8440b83b8684952408e80/console.log) |
| VSXSEGTYPE | preston／1146.358 | 14055/12646/1387 | has_back_edge=262, state_effect=985, incompatible_state=97, retry_operand=43 | 1623 | 25.058 | 最后采样运行1143.5s，日志空闲0.0s；[结果行731](../../.worktree/integration-run-20261110/results.jsonl#L731)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/24da7d7cfac1470e958e53a4c5b2ece9/console.log) |
| VLRETYPE | public-Super-Server／1146.728 | 40012/36259/3747 | has_back_edge=599, state_effect=3148 | 6988 | 9.589 | 最后采样运行1144.1s，日志空闲10.0s；[结果行722](../../.worktree/integration-run-20261110/results.jsonl#L722)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/b6a939ef2d79441fb826daea495454b5/console.log) |
| VSRETYPE | public-Super-Server／1147.705 | 30973/27579/3374 | has_back_edge=305, state_effect=3069 | 6539 | 11.024 | 最后采样运行1143.9s，日志空闲5.0s；[结果行728](../../.worktree/integration-run-20261110/results.jsonl#L728)／[日志](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/clients/a5435a36ab4b41c29e537120bc1a777f/console.log) |

末次进展约1142–1144秒仍有统计输出，没有日志证明整项卡死；历史没有采到外限发送信号瞬间的执行PC，所以这里给最后统计与热点，不把热点冒充停机位置。尝试数、成功数和失败数是多线程异步快照，不能要求每次严格相加；不是SMT调用次数。九项结果的errors字段为空，现存可取日志没有记录`SMT timeout`，仅说明未记录到超时，不能证明没有慢的成功调用。远端client日志只保留了部分尾部快照（7–10份），不能把未出现的早期事件当作不存在；本机日志通常有75–76份快照。RSS是job/progress.json末次值，未保存可证明的历史峰值。

## 历史各轮与未启动目录

扫描了107份results.jsonl，并逐个检查runs中的目标目录。真正有执行结果的是：第71轮5项（4超时、VLXSEGTYPE运行288.528秒后取消）、第73轮5项超时、第75轮9项超时。第71／73轮外限910秒、官方Z3；第75轮外限1145秒、atomic。逐轮合并、fork、拒绝位置与参数见[处理后数据](../../.worktree/seg-diag-20261112/history.json)，[结果文件索引](../../.worktree/seg-diag-20261112/history-file-index.json)。

第22／25／28／31／32／34／42／64／67／68／69／70／76／77／78轮同名本机runs目录均为空，不能据目录存在断言实际执行。远端执行由results和job证据补齐；[目录清单](../../.worktree/seg-diag-20261112/run-directory-inventory.json)保留核对结果。第78轮报告说明在浮点错误后全停、46项未派发，不能给这组补记7200秒超时。

[final-status范围核对](../../.worktree/seg-diag-20261112/scope.json)没有发现另外未确认的同类访存clause；VMTYPE已确认，VSM4K_VI属于加密，未加入本组。

## 冻结模型中工作量的位置

以下均对应`.worktree/pathmerge-ir-20261110-round2/model-source/`，而非当前主模型的其他版本。

- **元素×字段循环**：普通load在`vext_mem_insts.sail:65–81`，普通store在`211–223`；stride变体为`272–288`／`338–350`，indexed为`403–419`／`471–485`。每个活动元素对nf个字段分别调用vmem_read/write；nf是1..8，EMUL决定寄存器跨度与每组元素数，不是独立再乘一次的循环。
- **数量边界**：`vext_control.sail:307–312`给出num_elem=`2^max(0,EMUL_pow)*128/EEW`；`valid_segment_group_size`限制nf×EMUL≤8。结合nf≤8，非indexed完整遍历的字段槽上界是128（EEW=8时），不是把nf=8、EMUL=8、128元素独立相乘。实际活动访存还受vl、vstart和mask限制；不同输入之间的路径组合仍会很大。indexed分别有index/data EMUL，按data宽度和组数计算，不能把二者当两个独立字段循环。
- **整寄存器**：`process_vlre:524–555`和`process_vsre:585–621`先处理vstart所在寄存器的剩余元素，再按字段和寄存器内元素遍历。nf∈{1,2,4,8}，elem_per_reg=128/EEW，最多128个元素；store固定EEW=8。它们没有普通segment的vm掩码选择，但有vstart早退和剩余元素对齐分支。
- **掩码／FOF**：普通load还需保留或写入非活动字段；`init_masked_result`、`init_masked_source`结合mask、vstart、vl、vta/vma。FOF在`vext_mem_insts.sail:132–161`额外区分第0元素fault、后续元素fault截短vl及剩余字段写回，不能用普通load完整结果代替。
- **每次地址翻译，但本配置没有PTW**：`vmem_utils.sail:149/200`逐次调用translateAddr。原配置satp=0，target的普通符号寄存器列表不含satp，也没有symbolic_registers.satp覆盖；`vmem.sail:198–218/379`因此走Bare并直接返回，页表translate/PTW不执行；配置同时关闭PMP（plat_enable_pmp=false、sys_pmp_count=0），也不能把逐元素PMP扫描算作当前工作量。
- **未对齐不展开**：原配置plat_enable_misaligned_access=false；`vmem_utils.sail:125–139/183–191`先将未对齐转为异常，对齐访问split_misaligned得到n=1。因此不能拿通用模型允许的最多8次拆分解释当前耗时。
- **PMA和设备分支确实存在**：`mem.sail:83`的matching_pma和`91`的misalignment检查占历史大量fork；`145`日志调用使静态效应摘要把PMA函数视为含外部效应。`get_config_print_pma`在冻结IR中直接返回false，但静态摘要仍能保留这个保守拒绝。CLINT读写也有真实副作用，不能统一当纯函数放行。

## assert_*是否导致分叉

第75轮九项末次fork top列表的count之和都**恰等于fork total**，并非只看前几名；三项assert函数的fork均0。见history.json中的fork_list_coverage、fork_total和assert_forks。它们的match存在于模型源码，但本次不能据此认定产生路径爆炸。本轮四代表最后快照也覆盖全部fork（VLSEG2996、VSSEG13483、VLRE5973、VLX1039），上述三个assert函数同样为0；最后快照均无has_back_edge拒绝。没有逐函数成功SMT耗时，不能把0 fork扩写为0 SMT耗时；未做模型改写对照。

## 独立有界诊断与验证边界

使用[冻结参数](../../.worktree/seg-diag-20261112/launch.json)：round9＋atomic／round2 IR／原riscv64_difftest配置／default／path-merging／T32，外层1800秒，内层保留120m、单次默认值不变。四项串行：VLSEGTYPE、VSSEGTYPE、VLRETYPE、VLXSEGTYPE。indexed正式运行在`index-full/VLXSEGTYPE/`；先前短运行在`VLXSEGTYPE/`，主动取消原因见manual-stop.json，不将其计为超时或完整对照。仅增加`-D r`路径结果日志以记录进展；详细日志可能有开销，不将耗时与历史当严格A/B。

每5秒写curve.jsonl，记录completed_paths、collector_markers、合并／fork、CPU和RSS。完成路径标记在最终collector之前，collector标记紧邻收集入口，两者不能替代结束后summary中的最终用例数。完整JSON按批落盘，不能用文件行数推断运行进度。

本机启动可用内存≥60GiB，运行低于20GiB立即停；前三项初版脚本曾保守沿用32GiB单项RSS上限，均未触及；indexed短运行因此被主动取消并保留，正式indexed诊断已移除该上限，按用户指定的MemAvailable<20GiB停止。空盘<80GiB保护保留。启动时两远端被第82轮占用，本诊断未使用远端；后续主批次由其他会话管理，本文不更新其运行状态。13:05的共享节点CPU忙约98.64%，load1=171.69、逻辑CPU128；本轮吞吐受共享负载影响，不能承诺独占时耗时。

按5分钟周期使用`codex exec -s read-only -m gpt-6.1-terra`发起复核，输出追加独立[monitor.log](../../.worktree/seg-diag-20261112/monitor.log)。共27次调用、26次完成；14:56那次模型列表刷新request timed out，240秒后保留失败日志，最终复核成功。运行采样始终继续；后台与日志转接均已自行退出。perf采样被本机perf_event_paranoid=4拒绝（[限制记录](../../.worktree/seg-diag-20261112/profiling-limit.txt)）；未修改系统设置，也没有声称得到CPU调用栈占比。

VLSEGTYPE、VSSEGTYPE出现推演超时后回退继续；VLRETYPE没有记录到超时；VLXSEGTYPE另有实际路径及最终收集失败。最终统计见下节，嵌套传播去重，执行错误与推演拒绝分别列出。成功SMT调用没有逐次耗时，不能据此宣称已经量出全部耗时构成。

## 后续建议（未实施）

1. VLXSEGTYPE先分析实际失败查询，通用候选须另做等价与同输入性能验证；其余持续有进展且资源稳定的代表可安排空闲节点7200秒完整验证。(a)当前未证实，不能按吞吐线性外推完成时间。
2. 通用优化优先查静态函数效应摘要对已知false日志分支的保守传播：`.worktree/isla-integration-20261110/isla-lib/src/executor/region_summary.rs:function_effect_summaries/instruction_effect`、`.worktree/isla-integration-20261110/isla-lib/src/executor/region_merge.rs:preflight`。应以常量条件排除确实不可达的外部效应，保留CLINT等真实IO边界；目前只有高频拒绝证据，没有优化后的性能证明；解除该拒绝也不保证最终能合并，还须验证其他状态兼容性与实际收益。
3. round9的`valid_segment_group_size`慢点位于有限nf与EMUL域上的幂／整数除法。建议先保留失败查询，量化参数已有限但表达式仍宽的原因，再评估通用范围／算术简化：nf∈1..8且EMUL_pow∈-3..-1时，分母为2/4/8，该比较数学上恒真，可先验证求解端是否保留了不必要的宽除法。这里只建议，不修改模型assert_*或缩小输入域。
4. indexed历史末次RSS约23–25GiB，本轮VLX采样峰值20.80GiB且未触线；VSX的新内存曲线尚未测。(d)须有实际资源压力或OOM证据才能确证，不能从“内存较高”直接断言历史因内存超时。


## indexed实际执行超时的查询证据

正式VLXSEGTYPE已经出现实际路径SMT错误，并非仅合并推演回退。最初3份错误都定位在`sys/mem.sail:45`的`is_aligned_vaddr`，即`unsigned(addr) % width == 0`。对应查询自动保存在`index-full/VLXSEGTYPE/output/timeout-smt/`。

这3份查询各约25–27KiB，都声明了128位变量，打印文本各有4次`bvsdiv_i`、1次`bvsrem_i`、7–8次`bvshl`，无`select/store`。这是文本出现次数，不是独立AST或函数调用次数；后续查询可含数组读取，不能外推为全部查询无内存项。详见[查询形状数据](../../.worktree/seg-diag-20261112/index-query-shapes.json)。

它们证明当前round9的indexed存在(c)实际单次SMT超时，不能只归为路径多，也不能靠延长整项墙钟消除默认60秒期限造成的失败。模型中的“对齐检查”会在此前积累的全部约束中求解，源码位置不等于只有该行一个表达式；具体是哪项算术主导耗时尚未做消融。另有一次最终收集`CheckSat`记录未知Sail位置、实际约30.7秒：`.worktree/isla-integration-20261110/src/isarch/exec.rs::model_query_deadline`既有默认30000毫秒，本次清除ISLA环境覆盖后沿用该默认；不能把它写成60秒单次操作，也不能凭日志全局limit字段认定改了期限。并行worker的SMT秒数不能直接求和当作clause墙钟。建议下一步直接使用已保存的失败查询，检查有限参数域能否支持通用降宽或幂／除法简化；本任务未实现或重放新候选。后续离线重放应记录原来的增量／assumption调用方式及断言上下文，不能把冷启动check-sat时间直接当作原始调用耗时。

VLX最后合并快照的`smt_error=14`是4次独立推演超时经嵌套传播产生的14次拒绝；独立SMT超时总数14则是4次推演＋9次实际执行＋1次最终收集，数值相同是巧合，统计口径不同。

[退出核对](../../.worktree/seg-diag-20261112/shutdown-verification.json)确认两个诊断驱动和日志转接均已退出，独立目录模型进程0；主队列与其他会话未清理或取消。

<!-- seg-diagnostic-runs -->

## round9独立运行数据

| clause | 状态／实际秒 | 完成路径／collector标记 | 峰值RSS GiB | 合并尝试／成功／拒绝 | 拒绝原因 | fork | 记录到的独立SMT超时 |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| VLSEGTYPE | 外限timeout／1807.181 | 572/570 | 10.879 | 22671/20295/2345 | smt_error=7, state_effect=2320, retry_operand=18 | 2996 | extensions/V/vext_utils_insts.sail:94×2，最大60.515s；core/regs.sail:280×1，最大60.828s |
| VSSEGTYPE | 外限timeout／1805.744 | 2991/2988 | 12.881 | 78009/67582/10402 | smt_error=2, state_effect=10380, retry_operand=20 | 13483 | extensions/V/vext_utils_insts.sail:441×1，最大60.360s |
| VLRETYPE | 外限timeout／1807.435 | 2741/2731 | 15.299 | 33964/30727/3220 | state_effect=3220 | 5973 | 没有记录到，成功调用未逐次计时 |
| VLXSEGTYPE | 外限timeout；实际执行SMT错误9条；最终收集SMT错误1条／1807.747 | 122/121 | 20.798 | 7426/6655/727 | smt_error=14, state_effect=657, retry_operand=56 | 1039 | extensions/V/vext_utils_insts.sail:94×3，最大69.710s；sys/mem.sail:45×6，最大63.520s；core/range_util.sail:22×1，最大60.454s；extensions/V/vext_control.sail:433×1，最大60.415s；sys/mem.sail:42×1，最大65.704s；extensions/V/vext_control.sail:431×1，最大61.099s；未知源码(file=-1):0×1，最大30.742s |

file88=`extensions/V/vext_utils_insts.sail`，file35=`core/regs.sail`，file25=`core/range_util.sail`，file67=`sys/mem.sail`；其他位置按冻结IR files表解析。独立SMT超时按operation、SourceLoc及实际operation_wall去重，嵌套传播只计一次；包括推演拒绝与实际执行错误。它是记录到的调用证据，不是全部SMT耗时统计。

完成路径与collector标记是运行进度，不能当完整JSON用例数或完整覆盖结论。所有退出124的项均不计主确认。

| clause | 约0／5／10／15／20／25／30分钟的collector标记 |
| --- | --- |
| VLSEGTYPE | 0 → 132 → 154 → 183 → 227 → 407 → 570 |
| VSSEGTYPE | 0 → 728 → 1230 → 1680 → 2273 → 2636 → 2988 |
| VLRETYPE | 0 → 1078 → 1795 → 2167 → 2330 → 2522 → 2731 |
| VLXSEGTYPE | 0 → 94 → 115 → 119 → 120 → 121 → 121 |

每5秒原始采样和完整CSV位于各clause独立目录，汇总为[diagnosis-summary.json](../../.worktree/seg-diag-20261112/diagnosis-summary.json)。末次采样可能在进程退出后，此时RSS降为0附近，峰值使用整个采样序列最大值。

| clause | 观测时段平均CPU核数 | 最低MemAvailable GiB | 最低空盘 GiB |
| --- | ---: | ---: | ---: |
| VLSEGTYPE | 25.85 | 179.88 | 152.20 |
| VSSEGTYPE | 31.55 | 174.65 | 150.61 |
| VLRETYPE | 25.84 | 140.57 | 149.79 |
| VLXSEGTYPE | 25.50 | 151.04 | 149.49 |

CPU核数为进程组累计CPU秒数／对应观测秒数，避免使用进程退出后归零的采样。该值本身不能区分调度竞争与可并行任务数；本机另有CPU忙约98.7%、load约182且诊断31个可运行线程的同刻采样，见VLRETYPE/host-load.json。

### VLSEGTYPE

[命令](../../.worktree/seg-diag-20261112/VLSEGTYPE/command.json)／[日志](../../.worktree/seg-diag-20261112/VLSEGTYPE/console.log)／[进展CSV](../../.worktree/seg-diag-20261112/VLSEGTYPE/curve.csv)。

完成路径返回类型：illegal=34, alignment_fault=136, retire=125, access_fault=277。

实际执行SMT超时错误行数：0；推演拒绝允许回退，两者分别记录。

主要拒绝位置：
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：1366。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：620。
- `state_effect`／`clint_store`／`sys/platform.sail 188:9 - 188:90`：136。
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：85。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：38。

### VSSEGTYPE

[命令](../../.worktree/seg-diag-20261112/VSSEGTYPE/command.json)／[日志](../../.worktree/seg-diag-20261112/VSSEGTYPE/console.log)／[进展CSV](../../.worktree/seg-diag-20261112/VSSEGTYPE/curve.csv)。

完成路径返回类型：illegal=32, alignment_fault=194, retire=795, access_fault=1970。

实际执行SMT超时错误行数：0；推演拒绝允许回退，两者分别记录。

主要拒绝位置：
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：6644。
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：2954。
- `state_effect`／`clint_store`／`sys/platform.sail 188:9 - 188:90`：194。
- `state_effect`／`sail_mem_write`／`/home/baiyifan/.opam/default/bin/../share/sail/lib/concurrency_interface/read_write_v1.sail 241:20 - 241:68`：162。
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：162。

### VLRETYPE

[命令](../../.worktree/seg-diag-20261112/VLRETYPE/command.json)／[日志](../../.worktree/seg-diag-20261112/VLRETYPE/console.log)／[进展CSV](../../.worktree/seg-diag-20261112/VLRETYPE/curve.csv)。

完成路径返回类型：retire=480, illegal=12, alignment_fault=24, access_fault=2225。

实际执行SMT超时错误行数：0；推演拒绝允许回退，两者分别记录。

主要拒绝位置：
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：2541。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：330。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：154。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：32。
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：32。

### VLXSEGTYPE

[命令](../../.worktree/seg-diag-20261112/index-full/VLXSEGTYPE/command.json)／[日志](../../.worktree/seg-diag-20261112/index-full/VLXSEGTYPE/console.log)／[进展CSV](../../.worktree/seg-diag-20261112/index-full/VLXSEGTYPE/curve.csv)。

完成路径返回类型：illegal=64, alignment_fault=58。

实际执行SMT超时错误行数：9；推演拒绝允许回退，两者分别记录。

主要拒绝位置：
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：268。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：201。
- `state_effect`／`pmaCheck`／`sys/mem.sail 145:15 - 145:111`：69。
- `state_effect`／`clint_load`／`sys/platform.sail 123:9 - 123:67`：61。
- `state_effect`／`clint_store`／`sys/platform.sail 188:9 - 188:90`：58。
