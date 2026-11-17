# LOAD/STORE 全符号 DAG 缓存实测：目标未达成

| 符号化程度／阶段 | 耗时 | 路径数 | 类数 | 峰值内存 | 拖慢环节／结果 | 采用修复 |
| --- | --- | --- | --- | --- | --- | --- |
| E-cfg LOAD，原固定指令与场景，DAG-only | 探索89.465s；双格式写出4.659s；整项98.561s | 148正常返回 | 延后，未计全类 | 采样0.505GiB | 探索已结束，68个原excluded内容错误，缓存partial | 终态先保存符号路径，类枚举后置，快档证明延后 |
| E-cfg LOAD，从缓存枚举 | qfaufbv7200.390s超时；default6766.858s后由批次取消 | 完成子集137/148；133/148 | 子集538；522，完整类数未知 | 完整峰值未知 | 枚举独立昂贵；缓存已可先行落盘 | DAG与类目录解耦；未增加枚举算法 |
| 全符号 LOAD，qfaufbv，稳定版本 | 7200.082s，外层预算停止 | 11,532正常返回，部分 | 未枚举 | 采样7.097GiB | 纯探索也未在2h内结束，无缓存 | DAG-only；仍未收敛 |
| 全符号 LOAD，default，稳定DAG版本 | 7200.344s，外层预算停止 | 27,763正常返回，部分 | 未枚举 | 采样17.313GiB | 纯探索未结束，无缓存 | 只更换通用求解策略 |
| 全符号 LOAD，callee效应候选v4 | 7200.491s，外层预算停止 | 15,635正常返回，部分 | 未枚举 | 采样10.508GiB | 放开callee潜在效应仍未收敛，无缓存 | 未采用，已回退 |
| E-cfg LOAD，查询v7 | 整项62.073s | 148正常返回，集合及错误摘要与基线相同 | 延后 | 采样0.499GiB | 基线改善；仍有68错误，partial | 复用有效模型，先化简恒值查询 |
| 全符号 LOAD，查询v7 | 7200.909s，外层预算停止 | 最后报告33,906正常返回，部分 | 未枚举 | 采样21.154GiB | 仍未结束，无缓存 | 复用有效模型，先化简恒值查询 |
| 全符号 STORE，稳定DAG版本，4090 | 外层120m预算停止；监督器记录7202.570s | 最后报告20,765正常返回，部分 | 未枚举 | ≥13.229GiB，后段采样 | 退出124；确认无缓存manifest，预约归零 | 同一DAG-only入口 |
| 全动态效应检查候选v5，全部符号 | 78.093s，RSS保护停止 | 17正常返回，仅部分 | 未枚举 | 采样32.05GiB | 合并后的内存增长，未查明具体数据结构；不能称改进 | 已回退，补丁和失败证据保留 |

本表及以下至“用户授权后第1步”的内容是v3–v7历史记录，其中“当前／尚未实施”只适用于当时版本。用户已授权异常终态和性能架构方向，现行代码及执行结果见后文[主会话后续执行](#主会话后续执行)；原表和v5回退保持原样。

**目标未达成：全符号LOAD和STORE都没有在两小时内跑完，未生成完整DAG缓存。** 已把探索、缓存写出和类枚举分开，E-cfg正常返回路径已写出双格式DAG。全符号输入确实触发当前Sail显式模型异常；合并与普通分叉均复现，因此不能用压缩符号域或调整pathmerge把它们变成合法退休结果。qfaufbv、default及callee效应候选的纯探索都已触及2h。全符号STORE稳定版也已达到两小时外限，未写出缓存。查询v7的LOAD同样达到两小时外限。瓶颈同时存在于终态类枚举和符号执行，不能只靠后置枚举解决。

## 实际热点与通用查询改动

稳定DAG版（附可选观测、尚未加入v7查询优化）的CPU采样，经修正ELF地址换算后见 [报告](inputs/cpu-report-relocated.json)：约118.8秒窗口中47,398样本，41,907（88.4%）经过solver::check_sat，32,605（68.8%）经过区域合并try_region，28,933（61.0%）经过execute_region。比例互相重叠，不能相加。主要物理成本在合并尝试中的SMT求解。

此前逻辑路径SMT占比中位数9.14%包含共享前缀，事务回滚还会恢复路径统计，不能据此断言整体解释器成本占主导。第一次CPU报告的Rust地址换算有误，保留作诊断历史；热点只采用修正版，不采用原先错误显示的merge_enumeration结论。

查询v7有三项通用处理：缓存模型仍有效时复用Sat见证；新增条件仅在同一模型求值为true时复用，否则完整求解；先做无上下文等价化简，恒假目标直接Unsat，恒真目标仍检查全部上下文。这些不删约束、不固定输入、不按Sail函数名判断。E-cfg同配置98.561→62.073秒；负载和主机不完全可控，不能把它外推为全符号加速比。

未完成实验中的路径数是最后已报告的正常终态数，包含架构陷阱，不是全部输入的路径总数。STORE资源采样从运行1273秒起记录，只给已记录峰值的下界；GNU time随任务终止未完成写出，完整峰值未知。类数未测就记未知，不从路径数估算。五级梯度①–④本轮没有重新逐级测量；它们是可选定位手段。新版 brief 的实际性能验收输入始终是⑤全部符号，旧版逐级收窄结果不用于签收。

## 命令与程序对应

- 稳定DAG版本：`bin/isarch-dag-final`；全符号LOAD的default实际命令见 [command.json](runs/fullsym-load-cost-default-final/command.json)。
- 查询v7：`bin/isarch-query-v7`；实际LOAD命令见 [command.json](runs/fullsym-load-query-v7/command.json)，配置见 [fullsym.toml](inputs/fullsym.toml)。T4、path-merging、default、双格式缓存、path-cache-only，不带程序内部timeout、SMT timeout或执行限制。
- STORE稳定版：4090 [任务声明](inputs/store-remote-task.json) 与 [程序参数](inputs/store-bench.json)，[原生主控调用记录](runs/fullsym-store-default-final-remote-scheduler/invocation.json)。bench wrapper保留完整raw.log；只将带明确Sail异常的Poison消息单独计数，不吞其他执行错误，不改程序退出码或缓存completeness。
- v7完整源码增量见 [七文件补丁](inputs/query-v7-full.patch) 与 [源边界核对](inputs/query-source-audit.json)；没有继承补丁以外的额外文件变化。稳定DAG版补丁另存，不能把不同程序的结果混称同一次运行。

## 方法与边界

- 从只读 `.worktree/isla-cachefuzz-20261112` 完整复制dirty起点到 `.worktree/isla-fullsym-20261113`，仅排除target。来源、继承补丁与本次增量分别保留在 `inputs/`；没有Git写操作，没有改Sail、scheduler、emu或其他工作树。
- 全符号配置 [fullsym.toml](inputs/fullsym.toml) 不带固定指令、prestate、位钉值、allowed集合或初态约束；mstatus、satp全位及全部五个Privilege枚举保持自由。PMP cfg/addr64项为符号vector，当前IR静态遍历数量为16，不修改IR。CLINT默认全零内容由同址符号内容替代，mtime等也显式符号化。[完整配置审计](inputs/config-audit.md)。
- `--path-cache-only` 在正常终态SAT和原始ResidentPath收集后返回，不调用类枚举、具体样例生成或旧JSON见证过滤；保存原公式、merge守卫、内存和pure_definitions。快档事实false表示尚未证明，完整judge仍走原求解；显式重新分析可取得更强证明。
- 每项命令为T4，不设置程序内部timeout、SMT operation timeout或执行次数限制。2h验收预算、30分钟无有效输出调查及32GiB保护均在实验监督层；没有把停止的执行记为完成。本机资源与负载逐秒记录于monitor.jsonl；STORE远端从运行1273秒起每55秒保存一次观测，完整峰值未知。
- 长枚举通过 [remote-run skill](../../../../.claude/skills/remote-run/SKILL.md) 的原scheduler入口放在4090授权目录。直接isarch任务在首个模型错误后被scheduler取消，不能用于完整成本计时；保留三次原始退出证据。随后本机T4单独测探索，保留全部原始错误，缓存仍标partial；没有修改scheduler停止规则。远端枚举使用同一二进制、IR和缓存，运行库映射已核实。
- qfaufbv/default为独立求解策略对照。跨主机、负载和版本差异单列，不把旧903s、7.5h记录直接当严格单因素加速比。

## 代码、验证与未采用候选

稳定DAG版本的六文件见 [清单](inputs/stable-dag-v3-files.txt) 与 [补丁](inputs/stable-dag-v3.patch)；查询v7另改 `isla-lib/src/smt.rs`，见 [独立增量](inputs/query-v7.patch)。可选逻辑路径观测位于 `src/isarch/exec.rs`。CLI、异常诊断和缓存保守事实恢复／重新分析／两类完整judge的小夹具测试通过；当前查询v7的release与fmt检查通过。只作本次改动审查，没有执行全库测试。[实施与审查](implementation-review.md)。

效应检查候选通过两组正反回归和12项推演保护，但完整全动态版本发生32GiB内存回退，已全部撤销；不把这些测试当最终核心性能验收。v4早期660.670秒诊断为人工停止，后补完整实验确实达到7200.491秒预算；v5为资源停止，均不算收敛。第一次远端枚举因host time加载不匹配libc而启动失败，修正进程环境后使用新目录重跑；该次不是模型求解失败。

## 授权前待决记录（历史，已由后续用户决定取代）

全部原始mstatus/satp位模式允许 `Invalid privilege level or virtual mode`、`architecture(0b00) is invalid`、`invalid translation mode in satp`、`RV128 not supported`。当前缓存只保存正常返回路径，异常与未完成仅在摘要；因此即使执行队列耗尽，仍不能写成覆盖全部原始输入的complete缓存。

建议把Sail模型异常作为单独、带类型的终态保存，同时区分“探索结束”与“正常输入可认证”，不把异常当合法后态，也不缩窄符号域。该缓存／judge共同契约尚未实施，具体边界与方案见 [异常DAG待决](exception-dag-pending.md)。五级梯度只用于诊断，本轮先直接测最宽域，不把中间固定场景冒充最终目标。

性能方向还需按下面两个独立问题取舍，不能把“直接放开效应检查”当已成立方案：

1. **减少无效静态拒绝，同时控制合并表示的规模。** 当前PMA/CLINT的恒false日志分支确实阻止静态合并；callee延后检查的v4已两小时未结束，全动态延后检查的v5又触发32GiB。后续可审查的选择是：对已证明的常量分支做通用静态可达性分析，或先为更大的区域引入共享的守卫／状态表示与增量保存点。两者都必须保留真实副作用的动态拒绝，不按模型函数名绕过；v5具体内存增长结构尚未定位，不能把共享DAG改造写成已验证根因修复。
2. **完整上下文的查询复用。** v7消除了可直接证明的重复查询；其余区域查询应在同一完整约束集上复用增量学习，或先定义辅助证明切片的严格契约。不能用删去前提后的Sat模型认证完整后态；若采用切片，至少须区分“局部Unsat可推出完整Unsat”与“局部Sat仍需完整上下文确认”。这是下一步方案的正确性要求，尚无该实现或性能通过结论。


STORE的监督器退出证据为 `execution_confirmed=true`、return_code=124、group cleanup已执行；这不是主控正常收尾就代表模型通过。远端小产物存在性检查见 [记录](inputs/store-final-artifact-check.json)，没有fetch大缓存或其他任务产物。STORE本次测的是稳定DAG程序，v7查询实现尚未用于实际STORE性能验收，不外推为同版本两项通过。

实时结构化观测见 [runs/summary.json](runs/summary.json)。本轮实测已收尾，目标仍待解决；上述超时、人工停止和资源停止均不计PASS。远端预约为0，本轮本机探索进程已退出。


## v7收尾时的保留改动与未完成事项（历史）

当前源码保留DAG-only、正确Sail异常诊断、未证明事实的重新分析、可选逻辑路径观测及通用查询优化，共七文件。最终源码／程序对应见 [记录](inputs/final-artifacts.json)，[最终补丁](inputs/final.patch) 和 [文件清单](inputs/changed-files.txt)。v4/v5效应候选未采用，核心合并逻辑仍为复制起点；不把路径数增加当作完整性能通过。

v7的36项SMT回归、31项事务回归（同初始化回归共32执行项）、缓存恢复／类枚举／完整judge夹具均通过，fmt与release通过。首次事务组孤立筛选因为既有测试缺少SMT初始化而失败，未修改历史测试；显式先运行初始化回归后通过。具体命令与红绿日志见 [实施审查](implementation-review.md)。没有跑全库测试，也没有再次扩大测试范围。

仍未完成：全符号正常域的完整探索与缓存、异常终态契约、全量类数，以及查询v7的实际STORE性能验收。本报告按brief将需要取舍的后续架构方向列入待决，不用固定输入、扩大内部预算或修改Sail行为替代验收。


## 用户授权后第1步：异常终态schema与认证（2026-11-13）

原表及v5的32GiB回退保持原样。用户已授权原待决架构，以下为追加结果，不用新结论改署旧版本。

已实现 `Terminal::Normal`／`Terminal::SailException { throw_location }`：异常值使用原result通道，标签明确区分正常返回与模型异常。异常发生时的前态、状态、内存和守卫连同完整公式保存；明确Sail异常的完成终态不再记作未完成，普通Poison、执行错误、求解失败仍失败。缓存schema升至3，版本检查早于数据重建，明确拒绝旧1/2；JSON和二进制使用同一DTO。manifest分别记录正常与异常终态数并核对摘要。样本／调试DAG也保存标签；judge核对结果类型、异常值和位置，corpus重新认证也逐项比对terminal，异常不冒充正常退休。

TDD红灯：`inputs/step1-terminal-red.log`确认旧DTO丢失terminal，`inputs/step1-corpus-red.log`确认异常导出类型丢失和corpus忽略标签。修改后7项相关契约／执行收集／认证回归通过（`step1-contract-tests.log`），17项双编码及结构／黄金夹具回归通过（`step1-cache-codec-tests.log`）。实际执行器夹具验证Sail抛异常能写出complete类型缓存，未带异常的Poison仍partial。没有跑全库测试。

| 步骤／版本 | 输入／策略 | 整项耗时 | 路径数 | 类数 | 采样峰值 | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| 原v7参考 | E-cfg／qfaufbv | 62.073s | 148正常，未收集模型异常 | 未枚举 | 0.499GiB | 旧schema2、68原错误、partial |
| 异常终态v8 | E-cfg／qfaufbv | 69.071s | 148正常＋0异常 | 未枚举 | 0.502GiB | schema3双格式写出；同路径集合与68原错误，partial |
| 异常终态v8 | E-cfg／default | 19.022s | 148正常＋0异常 | 未枚举 | 0.535GiB | schema3双格式写出；同路径集合与68原错误，partial |

qfaufbv测量期间有本次短编译，负载记录在各monitor.jsonl；不把约7秒差异归因终态标签。default的19.022秒作为下一步同策略前后对照，不把换策略与增量复用混算为一种优化。具体命令、配置、程序冻结于 `bin/isarch-terminal-v8` 和 `inputs/ecfg-load-terminal-v8-*.json`；对照检查见 `inputs/step1-ecfg-comparison.json`。该基线未触发Sail异常，异常语义由独立通用夹具验证；全符号验收尚未开始。


## 用户授权后第2步：完整约束上的共同前缀复用（实施中）

新测试先红：`inputs/step2-prefix-red.log`确认两个相邻区域查询仍创建不同solver。实现后4项完整前提／缓冲断言／活动嵌套臂／回滚／溢出及模型回归通过（`step2-query-tests.log`）。新上下文共享同一Context及原种子；读取原solver的全部断言，追加全部事务缓冲与查询条件；按共同AST前缀保留层，只pop/push变化后缀，目标条件也随下一查询撤销。不删除前提、不固定输入、不匹配模型函数名。原v7的恒值化简与有效模型复用继续保留。

| 查询版本 | E-cfg策略 | 整项／探索耗时 | 正常／异常路径 | 类数 | 采样峰值 | 取舍 |
| --- | --- | --- | --- | --- | --- | --- |
| v8，无前缀缓存 | default | 19.022s／14.707s | 148／0 | 未枚举 | 0.535GiB | 同策略基线，68原错误，partial |
| v9，所有事务查询均使用新复用上下文 | default | 25.028s／18.566s | 148／0 | 未枚举 | 0.543GiB | E-cfg出现回退，不作为最终版本；保留程序和源码 |

v9使原本已增量执行的小查询也复制到第二个上下文。下一版保留这些小查询原入口，只给原本会新建完整快照的昂贵查询启用共同前缀复用；判定复用原QueryPurpose／浮点类型检测，与ISA输入值或模型函数名无关。v9未进入长全符号实验，不将小基线回退当作全符号结果。


| 追加版本 | E-cfg策略 | 整项／探索耗时 | 正常／异常路径 | 类数 | 采样峰值 | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| v10，只复用原本会新建快照的事务查询 | default | 22.024s／15.927s | 148／0 | 未枚举 | 0.519GiB | 同路径集合与同摘要，partial；未证明比v8快 |

v10保留普通小查询的原生增量路径；两项前缀复用和复杂布尔完整语义回归通过，release完成。它相对v8没有E-cfg提速结论；全符号输入的查询形状更大，不把预期当结果。`inputs/step2-ecfg-comparison.json`记录对照。`inputs/step2-node-preflight.json`只保留旧提交准备记录，没有相应solver实测；现行四项任务直接批量提交原scheduler，由它处理节点准入和并发。


布尔证明再利用已有模型的单侧见证（v11）：红灯 `step2-model-red.log` 证明原实现已有正见证仍做两次SAT查询，连同取值共4次SMT操作；修改后只查另一侧，共3次操作，且正／反输入都保持可满足，不固定输入。3项单侧见证、复杂条件和完整前缀回归通过（`step2-model-green.log`）。`cached_bool_value`由原快速SAT入口和原语证明共用；不能由一个见证断言条件恒定，仍须证明反面Unsat才返回具体布尔值。

| 追加版本 | E-cfg策略 | 整项／探索耗时 | 正常／异常路径 | 类数 | 采样峰值 | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| v11，选择性前缀复用＋单侧模型见证 | default | 20.019s／14.158s | 148／0 | 未枚举 | 0.509GiB | 同路径集合及摘要，68原错误、partial |
| v11，选择性前缀复用＋单侧模型见证 | qfaufbv | 57.067s／53.261s | 148／0 | 未枚举 | 0.504GiB | 同路径集合及摘要，68原错误、partial |

v11的default与v8基线接近，不宣称E-cfg已显著提速；qfaufbv也单列，不混算策略。保留v9/v10程序及实测，长全符号试验选择v11；v10只有提交准备记录、未启动solver；原声明撤回后重建v11声明，不冒署为v10全符号结果。


真实IR短功能探针（v11、本机T4、同fullsym.toml、无fixed指令／prestate）：观察到两种终态后人工结束，实际77.113秒、采样峰值0.649GiB，已收集664个正常及90个Sail模型异常终态，未观察到未分类Poison。此处只验证真实IR的异常收集通道能工作，**不是收敛、完整缓存或两小时性能通过**；没有生成缓存manifest。人工停止原因、原命令和原日志保留在 `runs/fullsym-load-model-v11-functional-local/`，摘要见 `inputs/step2-real-terminal-probe.json`。本机探针不替代正式主控结果。

提交准备记录（2026-11-13 11:50 UTC）：当时仅准备v11声明，未形成原生主控或solver实测。此前自制等待方式已按用户纠正退役；最新四项直接提交见末节，准备时间不计探索耗时或性能验收。

## 第3步候选v12：常量分支可达性（尚未采用）

当时v11全符号实验尚未实际运行，保留冻结程序，另准备v12候选；未把未运行的v11记作失败。源码与各受测程序分别记录。

候选只从配置重写后的确切IR体识别“两条指令、返回布尔字面量”的无副作用函数，不匹配名字。局部布尔常量沿完整CFG传播，合流只保留所有可达前态共同的值，循环迭代到不动点；未知调用、Reset和间接写入清除知识。只从静态分析图剔除已证明不可能的边，原始执行IR、输入和约束不变。效应摘要和区域扫描使用同一常量证明；完整活跃性图仍保留原边，运行时真实副作用的preflight检查保持。

TDD红灯见 `inputs/step3-constants-red.log`：false开关仍因不可达打印误拒，true／未知负例通过。实现后5项候选回归通过；26项相关CFG回归通过、1项真实IR测试按原规则忽略。筛选还命中旧的整数唯一值查询计数测试，其上界遗漏了v7查询入口新增的一次模型求值；仅将统计口径改为每次证明最多6项SMT操作、max_int最多12项，生产查询算法不变。失败和修正日志均保留，没有跑全库测试。

| 版本／输入 | 策略 | 整项／探索耗时 | 正常／模型异常路径 | 类数 | 采样峰值 | 结果与取舍 |
| --- | --- | --- | --- | --- | --- | --- |
| v11参考，E-cfg | default | 20.019s／14.158s | 148／0 | 未枚举 | 0.509GiB | 68条原excluded读错误，partial |
| v12候选，E-cfg | default | 23.023s／17.828s | 146／0 | 未枚举 | 0.525GiB | schema3双格式写出，摘要错误0；耗时未改善 |
| v11参考，E-cfg | qfaufbv | 57.067s／53.261s | 148／0 | 未枚举 | 0.504GiB | 68条原错误，partial |
| v12候选，E-cfg | qfaufbv | 91.106s／85.674s | 146／0 | 未枚举 | 0.503GiB | schema3双格式写出，摘要错误0；同策略出现回退 |

v12本次E-cfg自身manifest为complete，但路径数和原错误摘要均改变，不能宣称与v11整个正常输入集合等价，也不能外推全符号通过。原excluded约束在内存读取时追加，进入合并后可在同一路径内阻断不满足它的分支；当前只将此列为解释错误统计变化的机制线索，没有把旧partial静默改成complete。为核对实际正常输入，从原590个代表中等距选12个，读回v12缓存、交叉解码JSON／二进制，再用完整约束检查；12/12均只被一个路径接纳、后态一致，未接纳和不一致均0。该检查55.040s、采样0.212GiB，不执行类枚举，也不是全集合等价证明。

命令与处理后数据见 `inputs/ecfg-load-constants-v12-*.json`、`inputs/step3-ecfg-comparison.json`、`inputs/step3-old-ecfg-selection.json`。程序冻结为 `bin/isarch-constants-v12`；相对v11的6文件补丁为 `inputs/step3-constants-v12.patch`，源码快照在 `inputs/step3-v12-source/`。fmt和release构建通过。v12未做全符号性能验收、未替换v11排队程序；是否采用仍待完整复用实验结果与新增区域成本证据。

### 候选边界修正v13：函数假设可以替代函数体

进一步核对执行器调用入口时发现：`function_assumptions` 可以跳过实际函数体并直接返回配置值。v12没有排除这些函数，不能把它作为所有Isla调用模式下的通用候选采用。新增负例先红（`step3-assumptions-red.log`），随后按实际函数假设目标排除其常量返回摘要；不改函数假设行为，不按任何模型函数名特判。4项相关回归、fmt和release构建通过，未重跑全库或重复26项结构测试。抽象／终止调用入口返回Poison或Stopped，并不继续向调用者返回不同布尔值，原动态区域拒绝继续处理它们。

| 修正版／输入 | 策略 | 整项／探索耗时 | 正常／异常路径 | 类数 | 采样峰值 | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| v13，E-cfg | default | 18.019s／13.322s | 146／0 | 未枚举 | 0.539GiB | 同v12路径集合及错误摘要，schema3双编码complete |

当前E-cfg没有函数假设，不能将v12的23.023秒到v13的18.019秒解释为该边界修正的收益；主机负载／缓存／运行波动未受严格控制。数据见 `inputs/step3-v13-ecfg-comparison.json`。v12的qfaufbv和12项历史输入检查仍只标为v12证据，没有改署v13；v13未重复这些实验。修正版冻结 `bin/isarch-constants-v13`，增量为 `inputs/step3-assumptions-v13.patch`，六文件当前快照在 `inputs/step3-v13-source/`。下一候选任务声明已准备但未派发，完整复用LOAD的受测程序仍是冻结v11，提交方式见末节。

排队阶段的观测准备：未派发的v11／v13 LOAD声明改用独立 `bench_profile_window_remote.py`，原声明另存 `*-before-auto-profile.json`，原包装器和既有实验记录不改。程序二进制、IR、配置和执行参数不变；新包装器在启动120秒后仅给本任务time的isarch子进程开启120秒CPU采样，再关闭采样并让求解继续。发送前核对工作目录／argv，通过pidfd固定进程身份，记录 `profile/control.json`；提前完成则不为采样重跑。这是观测窗口，不是程序执行限制。类型终态版原始日志全部转发，任何意外Poison或未完成路径均由原scheduler判断，不再使用旧包装器的Sail异常日志过滤。脚本语法检查通过，真实远端采样仍待任务启动。

当前源码／程序／增量层次见 `inputs/current-artifacts.json`：源码和target/release为v13准备候选，排队的全符号LOAD使用独立冻结v11。旧 `inputs/final-artifacts.json`／`final.patch`仍保留v7历史交付，不能当作本次最新源码；新schema和各候选补丁按相对版本分别保存。最新四项提交结果见末节；原生资源保护取消不计两小时探索结果，最终验收未完成。


## 主会话后续执行

按用户最新纠正，本机、preston、4090均可参与；四项一次提交给原scheduler，节点是否可接单、max_jobs、空闲核数和并发全部由它决定。原本机参与限制已撤销。自制等待及顺序队列脚本已退役；代码仍只改授权工作树，报告及任务声明只写本实验目录。

### STORE同类单测

新增5项Rust夹具回归全部通过（`inputs/store-unit-tests-lib.log`）：STORE正常collector保留后态、Sail异常保存为独立类型终态、没有明确异常的Poison保持partial；普通和Sail异常两种缓存都携带读／写事件，写数据依赖自由输入，验证JSON／二进制恢复、judge／corpus认证及改错写后内存的负例。异常缓存夹具保留其写事件，collector异常夹具独立核对终态收集；这些是契约单测，不能当作真实Sail STORE完成或性能证明。

命令为 `cargo test --manifest-path .worktree/isla-fullsym-20261113/Cargo.toml -p isla --lib ladder_store_ -- --test-threads=1`（使用既定Z3库环境）。构建26.09秒、执行57.36秒；没有采样RSS，不报告真实IR路径数或性能加速比。初次误选`--bin isarch`得到0项匹配，原日志保留且不计通过；随后`--lib`实际执行5项。fmt检查通过。补丁 `inputs/store-tests-v13.patch` 只改 `src/isarch/exec.rs` 的cfg(test)模块，生产代码未变，因此远端继续使用既有冻结v11／v13程序，没有为补测重建或替换受测二进制。

### 2026-11-13原生scheduler批量提交（历史）

已直接执行原入口，使用未经本任务修改的 `scheduler/nodes.conf`，显式允许三台节点；不设置全局串行或自制节点前置判断。四项同时进入原生请求队列，原生progress记录 `active=4`、`pending=0`。优先级只影响scheduler选择顺序，不形成任务依赖；各项可按原生资源准入并行。

| 任务 | 冻结程序 | 输入／用途 | 本次结果 |
| --- | --- | --- | --- |
| FULLSYM_LOAD_V11 | isarch-model-v11 | 原fullsym.toml，全部运行态符号，LOAD验收 | 启动前取消，130 |
| FULLSYM_STORE_V11 | isarch-model-v11 | 同版同配置，STORE验收 | 启动前取消，130 |
| GRADE1_LOAD_V13 | isarch-constants-v13 | E-cfg取消固定指令字，所有指令字段符号 | 启动前取消，130 |
| GRADE2_LOAD_V13 | isarch-constants-v13 | 第1级再放开SUM／MXR及Machine、Supervisor、User | 启动前取消，130 |

第2级沿用原梯度定义：mstatus的18／19位自由，`pin_mask=0xfffffffffff3ffff`、`pin_value=0x0000000a00000000`；其余位及satp／PMP场景保留E-cfg设置。这两级只作诊断，完整验收仍用未缩窄的fullsym.toml。四项均T4、default、DAG-only、双编码；没有固定指令字、prestate或程序内部时间／执行次数限制，类枚举延后。每项原生监督器预算120分钟、资源保护沿用原scheduler。两个完整任务保留CPU采样，诊断任务关闭采样。

实际命令记录（该run-dir已经存在，重跑不得覆盖）：

```sh
python3 scheduler/scripts/run_remote.py \
  --config scheduler/nodes.conf --workspace "$PWD" \
  --cwd "$PWD/agents/fuzz_strategy_20261112/exp/ladder" \
  --run-dir "$PWD/agents/fuzz_strategy_20261112/exp/ladder/runs/direct-scheduler" \
  --node public-Super-Server --node public-4090server --node preston \
  --threads 4 --timeout 120m \
  --cache-root "$PWD/agents/fuzz_strategy_20261112/exp/ladder" \
  --continue-on-timeout \
  --batch "$PWD/agents/fuzz_strategy_20261112/exp/ladder/inputs/direct-scheduler-batch.json"
```

本机local=true按原cwd执行，已按command_task.inputs准备输入符号链接；远端输入仍由原scheduler staging。没有自行启动payload。任务声明见 `inputs/direct-scheduler-batch.json`，两级配置见 `inputs/v13-grade-{1,2}.toml`；观测包装器固定为 `inputs/remote-followup-driver.py`。该包装器只观测已获scheduler准入的payload，不判断节点或调度任务。

**本次未进行实际求解：原scheduler因磁盘保护取消全部四项。** 原生 `storage.json` 报告本机 `free_bytes=59563921408`，即55.47GiB，低于其80GiB门槛；原生 `problem.json` 为“public-Super-Server 可用空间低于80GiB”。没有放宽该保护、修改scheduler或添加自制重试逻辑。两台远端的owner冲突也只由原生preflight记录和处理。

| 本次实测项 | 耗时 | 路径／类 | 内存 | 解释 |
| --- | --- | --- | --- | --- |
| 四项批量提交 | 没有payload运行耗时 | 未测／未枚举 | 未测 | 4项均interrupted／130，未启动求解，不计PASS或2h超时 |

原生状态入口为 `runs/direct-scheduler/{status,progress,storage,preflight,problem,ended}.json`，逐项结果为 `results.jsonl`；汇总保存于 `inputs/direct-scheduler-results.json`。最终counts为CANCELLED=4，预约全部归零，无本批在途请求；四个cwd均无payload-process.json、execution.json或缓存目录。`execution_confirmed=true`在本次只确认取消，不表示启动或完成求解。

原 `remote_followup_queue.py`、`launch_step2_when_free.py`、`monitor_step2.py` 已移到 `inputs/retired-orchestration/`，仅作历史，不再运行或导入。旧双节点配置和准备状态只保留来源记录，现行并发与节点状态统一以原scheduler为准。原表及v5的32GiB回退不变，STORE单测结果仍有效，最终全符号验收未完成。


## 2026-11-14重新提交（本回合已收尾）

四项已直接提交主工作区最新 `scheduler/scripts/run_remote.py`，新主控为 `runs/direct-scheduler-20261114`，新声明为 `inputs/direct-scheduler-20261114-batch.json`。没有使用fullsym树或旧运行目录中的scheduler副本，未修改scheduler。原入口冻结的受测副本在本轮 `code/scheduler/`。通知为5GiB，实际提交时主入口controller／worker条件均为10GiB；本轮按实际最新入口运行并记录该差异，没有自行更改阈值。

四项已由scheduler在本机并行启动（总预约16核），三台节点均允许参与。原生storage检查通过；旧80GiB取消不再作为本轮阻塞。本回合持续读取原生状态，已收齐四项最终结果并等到原入口退出；最终表和收尾证据见下。部分路径不计完成。


### 本轮已完成的v13限定验证

| 输入／冻结版本 | 整项耗时（监督耗时） | 正常／模型异常路径 | 类数 | GNU time峰值RSS | 退出／DAG |
| --- | --- | --- | --- | --- | --- |
| 指令字段一级，v13 | 448.794s（449.234s） | 1312／0 | 未枚举 | 1,423,860KiB＝1.358GiB | 0／complete，schema3，JSON＋bin |
| 再放开mstatus一级，v13 | 425.956s（426.317s） | 1330／0 | 未枚举 | 1,450,384KiB＝1.383GiB | 0／complete，schema3，JSON＋bin |

两项均由原scheduler分配至本机并行完成，summary的错误、执行／SMT超时、未完成、遗漏及待处理批次计数均为0。GNU time是受测进程的峰值；原生监督器最后采样的任务树RSS分别为1.444／1.459GiB，两种统计口径不混用。原始证据分别在 `runs/20261114-grade1_load_v13/` 和 `runs/20261114-grade2_load_v13/` 的 `execution.json`、`time.txt`、`cache/LOAD/manifest.json`；调度完成记录在本轮主控 `results.jsonl`。两级属于限定输入验证，不等同于全符号LOAD／STORE通过；后两项的最终结果见下表。


### 四项最终结果与收尾

**全符号LOAD／STORE的≤2h写出DAG验收仍未达到；两项v13限定验证均完成。** 四项都实际执行了求解，本轮没有磁盘、内存、求解错误或基础设施全停。三节点均允许参与，实际由scheduler在本机并行执行；远端owner冲突由原生入口处理，没有手写等节点逻辑，也没有改scheduler。

| 项目／冻结版本 | 耗时 | 正常／模型异常终态 | 类数 | 内存 | 退出状态／DAG |
| --- | --- | --- | --- | --- | --- |
| 全符号LOAD，v11 | 外层120m；监督7200.474s | 37788／1434，共39222，部分 | 未枚举 | 最大观测任务RSS23.899GiB，峰值下界 | timeout／124；无manifest、无完整DAG |
| 全符号STORE，v11 | 外层120m；监督7205.886s | 41555／1723，共43278，部分 | 未枚举 | 最大观测任务RSS26.543GiB，峰值下界 | timeout／124；无manifest、无完整DAG |
| 指令字段一级，v13 | 整项448.794s；监督449.234s | 1312／0，完整 | 未枚举 | GNU time峰值1.358GiB；任务采样最大1.444GiB | finished／0；schema3、JSON＋bin、complete |
| 再放开mstatus一级，v13 | 整项425.956s；监督426.317s | 1330／0，完整 | 未枚举 | GNU time峰值1.383GiB；任务采样最大1.459GiB | finished／0；schema3、JSON＋bin、complete |

全符号两项的路径数是原始日志里已报告终态的分类计数，条数与最大终态计数器一致；并非完整可达路径集合。外层timeout终止时，两项均未生成 `execution.json`，`time.txt`没有完整峰值，因此仅报告原生监督器观测的任务树RSS最大值，不将它当作精确进程峰值。STORE的监督耗时含原生进程组收尾；预算仍是120m，额外5.9秒不属于新增求解预算。两项均非取消、`execution_confirmed=true`、错误计数0、未触发RSS资源终止；Sail异常保持独立类型终态，未缩窄输入域。类枚举均未执行。

全符号两项的CPU观测窗口均为启动后120–240秒，`profile/control.json`记录 `sample_closed_payload_continues`；采样完成后求解继续。本轮不另开性能实验，未改Rust实现、受测程序、输入或IR。原v5的32GiB回退保留。

原生 `summary.json`为finished=2、timeout=2、solver_errors=0、resource_problems=0、unresolved_attempts为空。`state.sqlite`的四个job及四个attempt全部为终态，三节点预约均为0；原入口和controller均退出0。此处入口0只表示调度收尾成功，不将两个timeout写成PASS。STORE监督器报告曾执行进程组收尾（`remaining_group_cleanup=true`），已完成后才写最终结果，无SIGKILL升级。最后 `progress.json`的active=1是收尾前快照，不能据此推翻四项最终结果；本轮在途数以原生终态数据库和最终结果为准，为0，未留下本批运行任务。

处理后数据：[inputs/direct-scheduler-20261114-results.json](inputs/direct-scheduler-20261114-results.json)。原生完成证据：`runs/direct-scheduler-20261114/{results.jsonl,summary.json,status.json,ended.json,state.sqlite}`；连续观测：`runs/direct-scheduler-20261114-observations.jsonl`。全符号任务的原始日志分别在 `runs/20261114-fullsym_load_v11/`、`runs/20261114-fullsym_store_v11/`；两项限定DAG位置见上节。当前源码仍为v13候选，不能把本轮v11的全符号超时改署为v13结果；v13在完整符号域的性能尚未验证。
