# 全符号 LOAD／STORE 慢因诊断

**已有证据支持 (a) 存在可避免的合并障碍，且 (b) 合并中的 SMT 是主要 CPU 消耗；尚不能量出两者的因果贡献，也不能把 (c)“真实语义类别本来很多”作为 3.39 万条路径的解释。** v7 全符号 LOAD 最后有 380,833 次合并尝试、323,715 次成功（85.00%）、57,115 次拒绝；拒绝中 47,559 次（83.27%）是副作用检查。历史 CPU 采样的 88.4% 经过 check_sat、68.8% 经过 try_region，两者重叠。

前三个具体环节是：**页表 walk 的外层区域、PMA 地址分类、CLINT 设备分派**。v7 前十个普通 fork 热点合计占 88.78%。v13 已消除一部分死打印拒绝，但仍存在一个确认的分析缺口：IR 中 `plat_enable_dirty_update` 为 `let=false`，静态摘要却没有用该常量排除页表写链，仍可能把不可达的 `write_pte → clint_store/htif_store` 当作副作用拒绝。它是可直接着手调查的通用常量传播问题，不证明真实执行了设备写入。

**诊断仍未完整完成：最新60分钟准入窗口内，现成十项声明通过原scheduler间隔提交了10次（接续02–11），实际启动0项；最终阻塞于T1的 `fflags-target-VFUNARY0` controller（PID2903058）持有三台节点。** 已完成历史证据核对、源码诊断、只读打点、构建及十项任务的实际提交与收尾。成功合并的逐次成本、五维实测归因、全符号异常比例和全类数仍未测，历史快照不能补出这些数字。

## 方法与适用版本

只读复制 `.worktree/isla-fullsym-20261113` 到 `.worktree/isla-fullsym-diag-20261114`，排除 target。复制起点是 Isla `31a36d2f` 加既有 dirty、ladder v13 候选；诊断增量只有统计，不改执行条件、模型、区域算法或查询策略。原树、其他工作树、scheduler 和 emu 均未修改，没有 Git 写操作。

同一份 IR 是 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`。新矩阵统一 default、T4、DAG-only，每项仅设外层 300 秒预算，没有 isarch 内部时间／执行次数限制。旧 v7、v11 与 v13 数据分别注明；历史 E-cfg v7 与全符号 v7 的策略和环境不同，只比较其已记录结构，不作严格单因素速度比。

[只读补丁](inputs/instrument.patch)每5秒记录 function、分支 pc、源位置、普通 fork、推演分叉、区域结果／拒绝原因、按结果分类的查询数与耗时分桶、断言数、最贵区域和接纳终态。进程级计数不随事务回滚；区域成本含嵌套，不能相加当总耗时。真实查询总数还包括初始化及区域外查询。变量数／AST 节点数未作全量遍历，保持未知。[字段与验证](inputs/instrument-notes.md)、[来源](inputs/provenance.json)、[源码调查](source-analysis.md)。

构建、3项有针对性的计数／事务回滚测试与本轮文件格式检查通过；`readelf` 确认 `NEEDED libz3.so.5.4`。初次错误链接系统 Z3、测试 loader 不匹配及一次终态计数初始化编译失败均留日志；最终产物已修正，不把初次失败当最终 PASS，也没有跑全库测试。

## 1. 分叉热点

下表是已结束的 **v7 LOAD** 日志最后快照；百分比的分母为普通 fork 数 53,731／215，并非终态数。旧计数按函数与源位置聚合，没有分支 pc；新打点才补 pc。每个实际 fork 新提交一个子任务，推演内的成功分支不算普通 fork。

| 全符号热点（Sail） | fork 次数 | 占全部 fork | E-cfg 同位置 |
| --- | ---: | ---: | ---: |
| pt_walk，vmem:116，PTE 无效／保留编码 | 10,931 | 20.34% | 3 |
| pmaCheck，mem:83，区域 None／Some | 6,280 | 11.69% | 68 |
| pmaCheck，mem:91，对齐策略 | 6,279 | 11.69% | 68 |
| pt_walk，vmem:124，非叶／叶 | 5,774 | 10.75% | 3 |
| checked_mem_read，mem:202，MMIO／RAM | 4,097 | 7.62% | 0 |
| clint_load，platform:76，MSIP／其余 | 3,265 | 6.08% | 0 |
| translate_TLB_miss，vmem:293，walk 成败 | 3,180 | 5.92% | 3 |
| translate_TLB_miss，vmem:299，A/D 检查 | 3,180 | 5.92% | 3 |
| pt_walk，vmem:140，superpage 对齐 | 2,527 | 4.70% | 2 |
| clint_load，platform:89，MTIMECMP 宽度 | 2,188 | 4.07% | 0 |

E-cfg 自身前十及 STORE 已有截面见 [源码调查第2节](source-analysis.md#2-历史前-10-个-fork-热点)。STORE 也先读取页表，因此读侧热点相同；其已有 v11 截面另有 `checked_mem_write:265` 的 1,077 次普通 fork。PMP 未进入这些前十，不能仅凭16项 PMP 配置认定它造成指数分叉。它是否使 SMT 更贵需单维实测。

**“这些分叉产生了多少最终路径”的比例仍未知。** 多次 fork 可以处在同一条路径上；后续可以不可行或合并，停止时还有 pending，不能把 fork 占比改称终态贡献。

## 2. 合并成败与区域结构

| v7 全符号 LOAD 拒绝原因 | 次数 | 占全部拒绝 | 已确认的结构 |
| --- | ---: | ---: | --- |
| state_effect | 47,559 | 83.27% | PMA／CLINT 关闭日志仍污染旧静态摘要，callee 效应向外层 walk 传播 |
| region_escaped | 7,637 | 13.37% | 代表是 PTE 权限检查进入明确不返回的 Hypervisor 模型异常调用 |
| union_payload | 1,838 | 3.22% | 代表在 superpage 对齐错误／成功的 PTW 联合结果合流；尚无逐次槽位证据 |
| incompatible_state | 81 | 0.14% | 状态或局部槽值不能按现规则合并；不能仅由类别确认具体变量 |

尝试 380,833 ≠ 成功323,715＋失败57,115，差3是快照时尚在进行。PMA 入口 pc3／pc31 分别6,280／6,279次拒绝，实际证据位置是 pmaCheck pc159 的日志；pt_walk pc210 的10,931次拒绝传播自 clint_load pc161。前十拒绝入口与实际拒绝位置均见[原始解析](inputs/source-historical-stats.json)和源码调查。

v13 E-cfg 的 state_effect 从 v7 的150降至8，同时 incompatible_state 从0变78，普通 fork 从215降至145，正常路径148→146。它说明移除部分障碍后还会碰到状态合流障碍，不能说问题已解决，也不说明覆盖丢失。v13 的78次不兼容中，72次入口是 pmaCheck pc3；缺少具体槽值，不能直接断言全部为同一个死槽。该树的死亡槽删除仍排除入口前已有变量。

无汇合点、真实写／IO、未知外部调用、符号悲观断言、活跃局部变量、无可行臂等规则已逐项核对，见[源码调查第3节](source-analysis.md#3-区域为什么不能合并)。不可行臂可被当作 dead，不能自动记为失败。真实 STORE `write_mem` 必须保留副作用保护，不能套用死日志剪枝。历史末次没有记录到某类拒绝，只说明该快照的已报告计数，不证明该类理论上不可能。

**可避免的合并障碍确实存在，但“它们导致多少比例路径爆炸”未测。** 拒绝计数、负缓存命中、fork 计数都不能给出因果节省比例；需要同输入关系下的针对性消融或后代路径归属。本任务只诊断，没有实施这些优化或消融。

## 3. 合并成本与共享现状

| 问题 | 现有证据 | 仍需本轮实测的数字 |
| --- | --- | --- |
| SMT 是否主要消耗 CPU | 历史47,398样本，88.4%经过check_sat，68.8%经过try_region | 成功／失败区域分别耗时 |
| 每次尝试多少查询 | 两臂到join会检查SAT，原语证明与嵌套会追加查询，不能固定写成2次 | 查询数均值、分桶、最大值 |
| 少数成功合并是否特别贵 | 旧采样不能区分成功／失败，不能下结论 | 成功区域p50／p99分桶、top20成本占比 |
| 规模是否膨胀 | 原记录没有逐查询断言／变量规模 | 本轮打点的断言分桶；变量／AST数仍未知 |
| 是否每次重建solver | 否；普通小BV查询原本就增量执行 | 跨候选真实命中／重建比例 |

v7 已有目标无上下文化简与完整约束下的有效模型复用；v13 继承 v11 的**选择性完整断言前缀复用**和布尔单侧模型见证。它不是所有查询都建新solver，也不是尚未尝试增量求解。缓存按 Solver 所有，不跨线程；变化后缀要 pop/push，每次仍扫描全部前提。跨路径共同守卫、跨Solver学习与证明复用还没有做。历史v9把所有小查询转第二上下文曾回退，不能把“更多增量”当必然收益。[具体机制和源码位置](source-analysis.md#4-v7-与-v13-已经共享哪些-smt-工作)。

## 4. 符号维度归因：本轮矩阵

每项只运行原 scheduler 准入后的payload；以下是声明范围，**不是已测结果**。

| LOAD 配置 | 相对 E-cfg 的唯一放开项 | 指令字 |
| --- | --- | --- |
| ecfg | 无，基线 | 固定ld |
| instruction | 全部指令字段 | 自由 |
| priv | 全部特权级＋mstatus位 | 固定ld |
| satp | ASID／根PPN，保留MODE=Sv39 | 固定ld |
| pmp | cfg／addr向量 | 固定ld |
| clint | CLINT内容及mtime／mtimecmp／stimecmp | 固定ld |
| combined5 | 上述五项组合 | 自由 |
| fullsym | 原始全符号配置，含额外差异 | 自由 |

另有 E-cfg／全符号 STORE 两项，基线固定sd。CLINT 单维只将原 low_rw 内容排除区中的 CLINT 子段改成 symbolic，前后仍排除；PMA 地图不改。完整配置的 satp MODE 也自由，且 PMA 地图、内容区、misa／envcfg等默认值以及 always_aligned 等与 combined5 不同；所以 fullsym 不能被说成恰好五维的组合。逐字段差异见[配置审计](inputs/config-audit.json)。

原生批次为[batch.json](inputs/batch.json)，每项300秒、T4、default、类枚举后置。队列与节点准入完全由原入口处理，不改scheduler配置、不写等待脚本、不绕过owner锁。若无实际启动证据，所有路径数、合并拒绝及SMT耗时都记为**未测**，不按0填充。调度收尾见文末。

## 5. 路径是否本来就多

**具体后态很多，不等于需要很多符号执行路径。** 在全域里可以固定合法M态、MPRV=0、PMP OFF和一次ld，读取CLINT MTIME；mtime自由64位的值直接写回目的寄存器，静态数据流可构造至少2^64个不同正常后态，而一个符号BV就能表示它们。这是源码构造论证，没有新增judge PASS；不能把2^64写成必需的路径下界。

| 明确投影 | 保守表示界 | 含义 |
| --- | --- | --- |
| terminal标签 | Normal／SailException，共2种 | 不代表正常后态只有一种 |
| ExecutionResult构造子 | 至多11种 | 仅标签，载荷另计，LOAD未必全可达 |
| PTW成功／错误原因 | 至多8种（7错误＋成功） | 不能按层数独立连乘 |
| 固定访问类型PMP结果 | 通过／access fault，至多2种 | 16项first-match最多17种命中索引分区，未必不同结果 |
| 全域守卫类／路径总数 | 未知 | 完整DAG没有生成，不能用粗标签上界代替 |

旧v7只给出至少33,906个正常返回的表示路径；异常没有typed收集，不能倒推出占比。v11的独立77.113秒功能探针实际有664正常＋90模型异常，90/754=11.94%，仅适用于该短探针，**不是两小时结果或全域比例**。无效特权级、architecture(0b00)、RV128、非法satp模式以及不支持Hypervisor都能导致明确模型异常；完整原因全集仍未知。

因此不能构造一个没有实测依据的 N，再用33,906/N宣称合并还能节省多少。精确界与各对象的区别见[源码调查第5节](source-analysis.md#5-输入后态值类别和执行路径的保守界)。

## 6. 通用改进排序与局限

| 顺序 | 可直接动手的通用方向 | 收益依据／风险 |
| --- | --- | --- |
| 1 | 沿IR常量let、配置闭包继续传播已证明的布尔值，使效应分析排除不可达边；随后记录具体不兼容槽位 | 当前dirty_update=false缺口明确，改动相对局部；实际墙钟收益未知。未知写／函数假设须清除常量知识 |
| 2 | 用逐区域成本确认重复证明，再改共同守卫表示、完整上下文复用或严格的Unsat证明缓存 | CPU证据强；现有前缀缓存已存在，不应重复做。风险是误用上下文或表示膨胀 |
| 3 | 对带标签模型异常和真正死亡的局部槽做通用合流 | 对应region_escaped／union_payload候选；需保留RETURN、活跃值和真实载荷类型，不能盲目放宽 |
| 4 | 设计可回滚的守卫内存写表示，最后才扩展IO契约 | STORE有真实写拒绝；潜在收益大、语义风险最高，不能直接忽略外部副作用 |

以上都依赖通用IR、状态或求解契约，不按Sail函数名特殊处理。当前排序是基于可定位性和风险，未给出未经实测的加速倍数；(c)的真实类别规模、(a)的可省路径比例和(b)的少数昂贵尝试占比仍开放。旧全动态效应v5在78秒触及32GiB，说明“直接允许更多区域合并”有真实回退风险，不作为本轮方案。

## 原生调度收尾与待续工作

本轮入口实际执行后，主控经过自身恢复／宽限流程，写出 `problem.infrastructure_error=所有节点不可用且已超过宽限期`；入口及controller均退出125。

| 节点 | 原生preflight证据 | 本轮实际启动／最终预约 |
| --- | --- | --- |
| 本机 public-Super-Server | worker: `[Errno 11] Resource temporarily unavailable`，本地worker无法取得排他资源 | 未启动／0 |
| public-4090server | worker: 节点被其他controller占用 | 未启动／0 |
| preston | worker: 节点被其他controller占用 | 未启动／0 |

最终 `CANCELLED=10`，每项130／interrupted、cancelled=true、timed_out=false；**不是模型超时，也不是已跑5分钟**。`execution_confirmed=true`在这里确认的是取消，不能解释为启动或完成求解。十个payload目录只有预备输入链接，没有raw.log、command.json、payload-process.json、execution.json或cache；本轮没有残留isarch进程或预约。没有修改节点锁、scheduler保护或他人队列，没有留下nohup／setsid／后台等待器，也没有无证据重复提交。

证据：[最终处理后摘要](inputs/scheduler-final-summary.json)、[原生status](runs/scheduler-20261114/status.json)、[preflight](runs/scheduler-20261114/preflight.json)、[problem](runs/scheduler-20261114/problem.json)、[ended](runs/scheduler-20261114/ended.json)、[逐项结果](runs/scheduler-20261114/results.jsonl)。

下一步仍是用已冻结诊断程序和现成十项声明取得实测。节点准入条件改变后，在仓库根通过原入口提交到**新**主控目录；不覆盖本轮证据：

```bash
python3 scheduler/scripts/run_remote.py \
  --config scheduler/nodes.conf --workspace "$PWD" \
  --run-dir "$PWD/agents/fuzz_strategy_20261112/exp/fullsym-diag/runs/scheduler-resume-01" \
  --timeout 300s --threads 4 --continue-on-timeout \
  --batch "$PWD/agents/fuzz_strategy_20261112/exp/fullsym-diag/inputs/batch.json"
```

需在同一回合持续查看原生status／progress／results直到结束；实际运行后用 `inputs/summarize_diag.py` 提取最后完整快照，区分普通fork、重叠区域成本、实际SMT总成本和异常终态。只有得到这些数据后，才能回答单一维度或组合主导、是否少数极贵成功合并主导，以及各类终态比例；当前没有证据把这些问题关闭。

## 2026-11-14 接续01：已提交，明确阻塞于三个T1 controller

收到ladder已结束的通知后，按现成十项声明通过原 `scheduler/scripts/run_remote.py` 提交到新目录 `runs/scheduler-resume-01`，外层预算仍为300秒。**本回合只提交1次**，未覆盖上轮证据、未改任务声明、节点锁或他人队列。原scheduler持续恢复后报告“所有节点不可用且已超过宽限期”，入口与controller最终均125。

不再用“其他controller”笼统归因：根据活动进程的启动身份、各主控 `ready.json` 的PID、`status.json` 的online／reserved节点、`preflight.json` 和 `progress.json`，本轮阻塞时的占用者如下。这是当时的占用记录，非永久节点归属；未向这些controller发任何控制指令。

| 节点 | 实际占用controller及PID | 阻塞时原生预约 |
| --- | --- | ---: |
| public-Super-Server | `.worktree/t1-shared-20261114/items/fflags-regression-VCPOP_V/scheduler`，PID **1545010** | 32 |
| public-4090server | `.worktree/seg-fix-20261112/seg-evidence/remote-r15-load-available-1`，PID **2140930** | 16 |
| preston | `.worktree/seg-fix-20261112/seg-evidence/remote-r15-store-available-1`，PID **846483** | 16 |

本机本批preflight为worker `[Errno 11] Resource temporarily unavailable`，两远端明确为“节点被其他controller占用”；占用者身份由上述原生主控状态交叉确认，不能把本机报错误读为CPU或内存不足。ladder的controller不在活动占用者列表中，本轮阻塞来源已变成T1。

| 接续01结果 | 数量／状态 |
| --- | --- |
| 提交／实际启动 | 10／0 |
| 最终任务结果 | 10项均130、interrupted、cancelled=true、timed_out=false |
| 主控退出 | 125，真实基础设施阻塞 |
| 本批三节点最终预约 | 全部0 |
| 原始日志／诊断快照／payload记录／cache | 均未生成，只有预备输入链接 |

`execution_confirmed=true`只确认取消，不表示运行过模型。没有本批残留payload、脱离进程或等待脚本；没有进行无证据第二次提交。

### 对1–5题与方案排序的影响

| 问题 | 本回合新增证据 | 当前结论／未完成内容 |
| --- | --- | --- |
| 1 分叉热点 | 无模型执行，故无新pc级计数 | 原第1节为v7历史证据；本轮全符号vs E-cfg对照仍未测 |
| 2 合并成败 | 无新attempt／拒绝数据 | 原第2节静态障碍成立；因果可省路径比例仍未知 |
| 3 合并成本 | 无成功或失败区域的实际耗时 | 原第3节CPU采样仅说明历史热点；逐次查询数／规模／耗时分布仍未测 |
| 4 五维归因 | 10项都在启动前取消 | 不能判断单一维度还是组合主导；矩阵数值保持null／未测 |
| 5 真实终态及异常比例 | 无新接纳终态 | 原第5节的表示界／源码论证保留，不能补出全类数或全域异常比例 |

根因分类仍为：**(a)有源码和历史拒绝证据，(b)有历史CPU采样证据，(c)独立语义类别所要求的路径规模未量出**。缺少本轮实测，不新增贡献百分比，也不把节点阻塞归为模型慢因。第6节排序继续是“先IR常量／效应传播，再按成本确认重复证明与共享表示，再异常／死亡槽合流，最后守卫内存写”，依据仍是证据强度和风险，尚非实测收益排序；后续取得成本矩阵后再重排。

处理后证据：[接续01最终摘要](inputs/scheduler-resume-01-summary.json)、[占用者身份与状态快照](inputs/resume-01-live-controllers.json)、[status](runs/scheduler-resume-01/status.json)、[preflight](runs/scheduler-resume-01/preflight.json)、[problem](runs/scheduler-resume-01/problem.json)、[ended](runs/scheduler-resume-01/ended.json)、[十项结果](runs/scheduler-resume-01/results.jsonl)。

上文接续命令中的 `scheduler-resume-01` 现已实际执行，保留作本次命令记录；节点准入条件改变后若再运行，主控目录必须改为新的 `scheduler-resume-02` 或其他未使用目录，仍须在本回合持续轮询原scheduler至结束。没有新状态变化依据前不再重复提交。

## 2026-11-14 接续02–11：60分钟准入观察与收尾

**现成十项声明已按原scheduler间隔提交10次，实际isarch启动0项，没有新模型统计。** 前9次主控均因“所有节点不可用且已超过宽限期”返回125；最后一次在观察窗口到达后通过原生stop入口取消，入口／主控返回130。所有100个任务attempt都在启动前取消，不代表运行了100次模型；唯一诊断任务仍是原来的10项。二进制、IR、配置、batch.json和300秒外层预算均未改。

原定准入观察窗口为UTC **2026-11-13 22:51:19–23:51:19**（北京时间11月14日06:51:19–07:51:19）。最后一次状态轮询在23:51:49仍显示10 WAITING，23:52:01.190通过stop取消；本次轮询／取消收尾比名义截止晚42秒。实际时间如实记录，没有把它写成精确60分钟内完成。未写等待／排队脚本，未留脱离进程，未绕过或释放他人owner。

| 主控目录 | 入口退出码 | 十项结果 | 实际启动 |
| --- | ---: | --- | ---: |
| `runs/scheduler-resume-02` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-03` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-04` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-05` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-06` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-07` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-08` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-09` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-10` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-11` | 130 | 全部启动前取消 | 0 |

### 最终占用者与切换过程

seg确实已退出，但并没有释放出能被本批主控取得的节点owner。窗口开始时，T1共享队列的 `fflags-target-FWVVTYPE`（PID4170516）持有三台节点，只在本机预约32核；4090／preston均预约0。它结束后，下一项 `fflags-target-VFUNARY0`（PID2903058）取得同样的三节点owner。最终核对时仍为：

| 节点 | 当前占用controller | 原生状态 |
| --- | --- | --- |
| public-Super-Server | `.worktree/t1-shared-20261114/items/fflags-target-VFUNARY0/scheduler`，PID2903058 | online=true，reserved=32 |
| public-4090server | 同上 | online=true，reserved=0 |
| preston | 同上 | online=true，reserved=0 |

**预约核数为0不表示节点owner已释放。** 原scheduler默认预检并持有所有纳入配置的节点owner，整个controller结束前仍可能排斥其他controller；这是本轮未准入的基础设施原因，不是LOAD／STORE的模型性能结论。另一个round10浮点controller也处于WAITING，不是当前持有节点者。未更改T1任务、节点锁、scheduler配置或保护规则。

本批所有主控已结束，三节点最终预约均0；各payload目录没有raw.log、diag.jsonl、command.json、payload-process.json、execution.json或cache，活动进程核对也没有本批controller。原始结果与上轮证据全部保留。

### 问题1–5与归因、排序的现行状态

| 问题 | 本轮实际新增模型数据 | 当前可给出的结论 |
| --- | --- | --- |
| 1 分叉热点 | 未测，不能填0 | 第1节仍是注明版本的历史热点；没有新pc级全量比较 |
| 2 合并成败 | 未测 | 第2节确认的合并障碍保留，无法由本轮量出可避免路径占比 |
| 3 合并成本 | 未测 | 没有逐次查询数、规模、成功／失败耗时分布或昂贵区域占比 |
| 4 符号维度 | 十项均未运行 | 无法判断单一维度或组合主导，矩阵数值保持未知 |
| 5 终态规模与异常占比 | 无新接纳终态 | 第5节的源码界／历史探针保留，全符号类数及异常比例仍未知 |

(a)仍有源码／历史拒绝证据，(b)仍有历史CPU采样证据；(c)所要求的不可避免路径规模仍未测。**本轮不能给三者追加新的贡献比例，也不能宣称完成了1–5题的实测诊断。** 第6节改进清单保持先常量／效应传播、再按成本减少重复证明、再异常／死亡槽合流、最后守卫内存写的证据与风险排序；没有实测依据重排为收益榜。统计汇总脚本 `inputs/analyze-runtime.py` 已准备，但没有把空日志分析成模型结果。

处理后证据：[完整观察窗口与逐次结果](inputs/resume-window.json)、[窗口初始占用者](inputs/resume-02-live-controllers.json)、[切换后占用者](inputs/resume-09-live-controllers.json)、[最终活动主控核对](inputs/resume-final-live-controllers.json)。逐次原生status／preflight／problem／ended／results均保存在表中对应主控目录。

本回合按用户的等待上限收尾，不继续重复提交。后续如节点owner准入条件改变，仍可使用原batch.json，但主控目录必须使用未存在的新名称，例如 `scheduler-resume-12`，不得覆盖02–11。
