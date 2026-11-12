# fflags 难查询根因：宽浮点异常标志计算，加上求解路径和表达式构造顺序的放大

**主要计算成本已定位：模型为了得到5位异常标志，额外计算两份更宽的浮点结果；双精度开方会额外产生两次128位开方。** `fdext_regs.sail:523` 的比较把这些表达式带入 SMT，行号是触发求解的位置，昂贵计算来自 `ieee_fp_exceptions.sail`。本轮没有修改 Isla、Sail、集成树或二进制，没有增加默认预算。

两项放大因素也有直接证据：**assumption 会让 Z3 换用增量 SMT 算法，Context 内表达式的构造历史会影响预处理后的电路及搜索。** 这解释了前两轮为何换求解形态／Context可能变快，但单靠换入口不能消除昂贵的异常标志计算。

不支持把原因统一定为“大量路径合并产生冗余 ITE”。一份去掉循环、寄存器选择和旧标志的单元素诊断核仅104节点、约5KB，assumption检查仍在60秒返回未知。原始查询中的最长31层 ITE主要包括32个向量寄存器的动态选择；移除旧状态能减少工作量，但不是出现慢查询的必要条件。

**建议优先优化模型侧 IEEE 异常标志算法，先处理平方根：保留原数值结果、NV和架构状态更新，证明并消除不可能的OF／UF，再用精确平方判据计算NX。** 对加法等运算，另做指数、有效数及丢弃位的精确算法，不能直接删掉宽计算。方案和适用前提见下文，未实现、未并入。

尚未确定的是：**第79轮原进程中的具体AST／电路顺序，究竟怎样使该完整查询超过600秒。** 已取回其真实完整dump，并在冷普通check重放得到SAT；未重建原进程全部构造历史，不能声称已精确复现该601秒求解，也不能仅凭错误标签归因为实际使用了assumption API。

## 完整输入与最小重放

全部数据在 [fflags-cause-20261112](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/)。本轮复用已保存的R9真实查询，并只读复制4090节点第79轮VFUNARY1的完整超时dump；没有再启动整条clause，避免与本机RFW探针争内存。

| 输入 | 来源及含义 | 当前文件字节数 | 本轮DAG节点／ITE数／最长连续ITE链 | 原生浮点算术 |
| --- | --- | ---: | ---: | --- |
| `rfw-r9-original.smt2` | R9／第77轮，原 `accrue_fflags` 查询 | 42,213 | 1,144／298／31 | 1次FP64 add＋2次FP128 add |
| `vfunary1-r9-600s.smt2` | R9／第79轮，4090节点，真实600秒查询 | 45,978 | 1,324／333／31 | 2次FP64 sqrt＋4次FP128 sqrt |
| `rfw-r10-deeper.smt2` | R10更深归约处，仅作规模对照 | 161,612 | 2,619／872／35 | 5次FP64 add＋10次FP128 add |
| `loop-r11-smallgoal.smt2` | R11后续循环目标，解释25.78／65秒现象 | 90,795 | 2,604／869／31 | 前提中5次FP64 add＋10次FP128 add |

四份文件均保留全部持久断言与当次临时目标，不做前提切片。每份有42个 `declare-fun`、2个枚举datatype声明、2根断言；`define-fun`为0，定义已经内联到共享let表达式中，并非遗漏定义。let数依次524／519／2338／1246。本轮按Z3Py AST ID统计DAG，包括常量等节点；不与旧轮次不同遍历口径的节点数混算。RFW原文件本次实际为42,213字节，不沿用旧报告的326,228字节描述。

第79轮证据明确区分两种时间：clause运行1909.141秒后因真错误被停止，**单次操作**上限600秒、operation wall 601.047秒。返回143是停止后的进程退出，不是外部7200秒到期。节点、job／attempt、参数及原错误见 [provenance.json](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/provenance.json)、复制的 `round79-vfunary1-{problem.json,results.jsonl}`。

最小重放器只依赖Python标准库与libz3，已经用原RFW查询验证。以仓库根目录为起点：

```sh
cd .worktree/isla-loopregion-20261111/fflags-cause-20261112
timeout 75s /usr/bin/python3 replay_minimal.py \
  "$HOME/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so" \
  inputs/vf-kernel-flags.smt2 plain
```

将末尾 `plain` 改成 `assuming` 可比较“持久前提＋目标假设”；改成 `true` 则仍断言完整原式，只额外传入恒真假设，逻辑公式不变。完整原式换用相应 `inputs/*.smt2`。需要运行期间的40GiB停止保护时使用 `run_jobs.py`；现有job ID拒绝覆盖，重跑须另用新ID。

## 为什么5位flags会带入大型运算

受测IR的模型快照是 `.worktree/pathmerge-ir-20261110-round2/model-source/`。准确源码及行号摘录保存在 [source-evidence.md](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/source-evidence.md)，不以主工作树当前模型替代受测版本。

调用链如下：

```text
vext_fp_insts.sail:841–847 的 VSQRT
  → softfloat_symbolic_f64.sail:67–72 的 riscv_f64Sqrt
  → ieee_fp_exceptions.sail:655–674 的 ieee_sqrt64_exceptions
  → ieee_fp_exceptions.sail:294–325 的 ieee_f64_rounded_exceptions
  → accrue_fflags → neq_bits → try_concretize_bool_exp → SMT
```

宽化归约则经 `vext_fp_red_insts.sail:141` → `fp_add` → `riscv_f64Add` → `ieee_add64_exceptions`，进入同一个rounded-exceptions助手。该助手的核心含义是：

```text
result64 = sqrt64(rm, x64)
lo128    = sqrt128(向下舍入, widen(x64))
hi128    = sqrt128(向上舍入, widen(x64))
NX       = !(lo128 == widen(result64) && hi128 == widen(result64))
OF、UF   = lo128／hi128 的幅度、舍入方式与阈值比较
```

加法也有“64位结果＋128位向下／向上结果”三份计算。归约后续元素的输入又依赖前面结果，深入样本已经形成5层算术依赖；VFUNARY1这份dump是两个独立元素的标志，算术串联深度仅1，并非开方重复嵌套很多层。

这些是原生 `fp.add`／`fp.sqrt`，不是把SoftFloat C实现逐句展开进IR。实际大电路出现在Z3的 `fpa2bv` 层：`fpa2bv_converter.cpp:2089` 对开方执行 `sbits+3` 轮恢复算法。FP128的有效数精度113，对应116轮，操作约118／119位的Q、R、S、T；每轮含加减、符号测试和ITE。FP64也有56轮。四次额外FP128开方因此不是四个廉价原语。

本轮DAG中常见位宽的节点分布如下；其余抽取宽度、全部排序及重运算操作数常量详见 `results/structure-*.json` 的 `full_stats`。BV128与FP128是不同类型，不能混为“128位除法”。SEW枚举固定了浮点格式，元素值仍覆盖任意IEEE编码，并没有把有效数约束成小常数。

| 节点类型 | RFW原式 | VF原式 |
| --- | ---: | ---: |
| BV1 | 145 | 150 |
| BV3 | 12 | 12 |
| BV5 | 47 | 51 |
| BV11 | 65 | 128 |
| BV32 | 64 | 1 |
| BV52 | 65 | 127 |
| BV64 | 100 | 170 |
| BV128 | 46 | 52 |
| FP64 | 4 | 4 |
| FP128 | 15 | 22 |

VFUNARY1原式的Z3详细日志给出：`fpa2bv` 后简化的 `num-exprs` 指标约732,560；位展开后再次简化约2,178,519；累计创建约323万SAT子句。上述指标来自Z3日志，不当作原始SMT唯一DAG节点数。普通check使用约0.81GiB峰值RSS，assumption样本接近6GiB并在60秒返回未知。

原始SMT中的宽整数运算不是本次主要成本：没有 `bvudiv`／`bvurem`，只有一个128位有符号除法、除数为常量32（RFW）或64（VF）；64位乘法的一个操作数为128或全1（即取负）；另有 `1 << 符号量` 的128位移位。它们主要来自向量几何及下标计算。消融结果与这个结构判断相符。

## 成本消融：FP128显著，旧前提及单类ITE未成为统一解释

本轮使用指定官方5.4.0库，Z3计算线程1，所有重查询串行、后台常驻。离线单项通常45或60秒，求解内存上限6GiB、地址空间8GiB；主机 `MemAvailable < 40GiB` 则停止自有分析。Native timeout可能另有计时线程，并非并行求解。没有修改正式执行参数。

下表为solver check本身秒数，不含Python解析和统计。**“抽象”为过近似，只定位成本，SAT不能用于原查询判定；“限制”仅代表所选子域。**

| 完整前提下的处理 | RFW原式 | VFUNARY1原式 | 含义 |
| --- | ---: | ---: | --- |
| 不处理，普通check | 1.184 SAT | 16.176 SAT | 两个原式模型均满足全部原断言 |
| 只保留目标，删除路径前提 | 1.310 SAT | 24.395 SAT | 去前提并未解决VF成本 |
| 只保留前提，删除当前目标 | 0.047 SAT | 0.022 SAT | 主要成本被当前flags目标带入 |
| 抽象全部FP算术 | 0.090 SAT | 0.086 SAT | 定位到FP算术锥 |
| 仅抽象FP128算术 | 0.170 SAT | 3.793 SAT | VF移除4次宽开方后明显降低 |
| 仅抽象FP64算术 | 1.324 SAT | 17.859 SAT | 保留FP128时仍昂贵 |
| 抽象宽整数乘／除／移位 | 1.388 SAT | 16.985 SAT | 无明显改善 |
| 抽象全部宽BV数据ITE | 0.274 SAT | 20.071 SAT | VF未改善；不能统一归因ITE |
| 抽象旧fflags状态 | 1.309 SAT | 9.140 SAT | VF去掉前一元素标志有部分收益 |
| 严格等价的OR／不等改写 | 1.450 SAT | 15.005 SAT | 没有消除宽FP计算 |

最后一行是 `old != (old | flags)` → `(flags & ~old) != 0`，保留完整前提，不是抽象。数值取自对应JSON；不同形态会改变启发式，单次小幅变化不作稳定倍数承诺。

进一步按“条件为5位寄存器索引等于常量”的结构，区分寄存器选择ITE与其他数据ITE：原RFW、VF分别有124个这类宽数据ITE，深入RFW有372个。单独抽象寄存器选择，VF约15.925秒，深入RFW约7.225秒；单独抽象其他数据ITE也没有稳定改善。联合抽象整类ITE有时很快，但同时丢失了许多数值关系，不能据此认定它们是冗余路径合并。最长31层也正好包含32寄存器选择链。

将全部向量寄存器固定为0所得快速UNSAT不作为优化证据：原前提有mask位为1等约束，全零与其矛盾。固定源寄存器索引为0仍保留完整语义子域，VF约24秒，未消除成本。没有把“限制后无可达输入”冒充提速。

**单元素诊断核进一步定位了不必要的求值负担。** 从当前元素flags提取计算，消除寄存器选择并保留任意64位元素及合法舍入方式，得到 `vf-kernel-*.smt2`，无循环、旧flags和架构状态约束：

| 单元素请求 | 普通check | assumption |
| --- | ---: | --- |
| flags非0 | 3.960秒 SAT | 60秒未知 |
| NX为1 | 6.382秒 SAT | 60秒未知 |
| UF为1 | 7.518秒 UNSAT | 60秒未知 |
| OF为1 | 47.613秒 UNSAT | 60秒未知 |
| NV为1 | 0.002秒 SAT | 0.001秒 SAT |

标准binary64平方根不可能溢出／下溢，但通用rounded-exceptions助手仍把宽开方和阈值表达式交给求解器证明。单独排除不可能的OF就能消耗约48秒，是模型侧可消除的实质工作。诊断核不是完整架构查询的等价缩写，不能用其SAT／UNSAT替代完整查询结果。

## 为什么普通check和assumption不同

这项差异已经可解释，无需假设“原进程积累很多断言”。所有下表进程都是冷启动、同一完整输入：

| 调用方式 | RFW原式 | VFUNARY1原式 | R11小目标／大前提 |
| --- | ---: | ---: | ---: |
| 普通首次check | 1.184 SAT | 16.176 SAT | 16.465 SAT |
| 原目标作为assumption | 23.739 SAT | 60秒未知 | 60秒未知 |
| 新字面量蕴含原目标，再假设字面量 | 25.283 SAT | 60秒未知 | 60秒未知 |
| 完整原式已断言，仅增加True假设 | 33.350 SAT | 60秒未知 | 60秒未知 |
| 完整原式，push后pop，再普通check | 14.259 SAT | 75秒外限未收回结果 | 60秒未知 |

因此主要差异不是“假设表达式太大”或“比普通检查多了一堆前提”：**只传True也会变慢，fresh字面量不能消除差距。** Z3的 `combined_solver.cpp:215–220` 明确规定非空assumptions使用solver2；push也切入增量模式。solver1是tactic2solver包装的批处理策略，solver2是增量SMT后端。

日志与源码一致：普通首次check显示 `combined-solver using solver 1`，随后全局simplify、propagate-values、fpa2bv、dt2bv、bit-blast和SAT；assumption则显示SMT预处理及 `smt.searching`，通过BV理论／相等关系与布尔搜索协作，缺少相同的整式批处理机会。VF普通样本累计约323万SAT子句、23.6万个SAT变量；增量样本60秒内累计约2686万子句、1020万个布尔变量。两种统计不是完全同口径，但清楚显示了不同求解机制及大量内部工作。

本轮R11式普通16.465秒和assumption60秒未知，与第十一轮25.782／超过65秒的方向一致，不要求单次墙钟相同。这一差距在冷单次检查也存在，所以历史增量断言堆积不是必要条件。单元素诊断核没有枚举datatype，assumption仍慢，故也不能只归因枚举编码。

**这不意味着第79轮实际必走solver2。** Isla错误枚举 `CheckSatAssuming` 包装器在assumptions为空时调用普通 `Z3_solver_check`；R9对已见原生FP或复杂布尔证明会复制完整前提走普通check。第十轮同类RFW已有C API插桩确认实际为普通check、0个assumptions。第79轮原进程已结束，本轮未重新插桩其真实入口，不用错误标签补造结论。

## 为什么新Context仍会影响同一完整公式

受控实验在读取完整输入前，仅创建并保留若干**从未加入断言**的无关BV表达式，完整查询、默认seed及算法不变。R11式结果如下，均SAT且原断言模型检查通过：

| Context构造历史 | check秒 | 累计SAT变量数 |
| --- | ---: | ---: |
| 先建1个无关表达式 | 26.615 | 270,260 |
| 先建1000个无关表达式 | 6.429 | 214,198 |
| 先建10000个无关表达式 | 12.759 | 204,155 |

VF完整原式同样从约8秒到约30秒变化。CPU时间接近check墙钟，且生成电路变量数不同，不能简单归于等待机器空闲。Z3源码有具体机制：`fpa_rewriter.cpp:265–270` 按AST ID规范化FP加法操作数；布尔重写也有按AST ID排序的路径。构造历史可以改变重写形态、共享和最终SAT启发式，不改变逻辑公式。

该实验解释了“新Context不是复制一份完全相同搜索状态”，也证实热／冷差异不必来自丢失断言。但没有逐一定位到第79轮哪一个AST排序决定了600秒，不能把上述单个重写函数认定为唯一根因，更不建议靠创建无关AST或挑seed作修复。

## 根因分类与同类位置

| 分类 | 本轮结论 |
| --- | --- |
| (a) 公式结构成本 | **确认**：宽精度双向舍入异常标志算术是主要成本源；Z3再将其展开成大电路。不是原始SMT有大量128位整数除余，也不是所有样本冷启动都需600秒。 |
| (b) 合并冗余ITE | **未确认是主因**：前一元素flags有实质依赖，寄存器选择有语义用途；单元素诊断核已经会慢。不能以节点数多就判冗余。 |
| (c) 求解策略／使用形态 | **确认有显著放大**：assumption／push切换算法；Context构造历史改变编码与搜索。实际600秒错误中各因素占比尚未复原。 |
| (d) 可通用等价简化 | **有针对IEEE运算的方案**：特别是sqrt不可能OF／UF，以及NX的精确代数判据；尚未实现并做全域验证。仅改5位OR形态无明显作用。 |

同一 `accrue_fflags` 行号不代表所有clause同一根因。基于受测模型源码核对：

| 类别 | 相关运算及判断 |
| --- | --- |
| RFWVVTYPE／RFVVTYPE的加法归约 | 经过add异常助手，结果为FP64时有两次FP128参考加法；归约反馈使算术锥加深。min／max归约主要是NaN／比较异常，不具备同样的双宽加法结构。 |
| FVVTYPE／FVFTYPE | add／sub／mul／div可进入相同宽精度异常框架；min／max及符号注入不能统一算作同因。 |
| FWVVTYPE／FWVTYPE及对应标量向量宽化算术 | FP32源宽化至FP64后，异常助手仍可能使用FP128；源精度较小可另证明值域性质，不能直接删flags。 |
| VFUNARY1 | 第79轮dump的枚举已固定为VSQRT，确认上述根因；RSQRT7／REC7是另外算法，CLASS不经同一flags计算，未证明同因。 |
| VFUNARY0及宽／窄转换 | 共用更新位置，但主要是round-to-integral、范围／精度比较和转换异常；不含本例额外FP128开方，需各自dump确认。 |

除RFW和VF已有真实dump外，本轮只做源码核对，没有全跑这些大类。

## 建议方案及正确性边界

第一步建议在模型的 `ieee_sqrt16/32/64_exceptions` 保持标准行为地改进算法，而不是对clause加特例或再换Context：

1. 对有效输入（有限且非负，包含正负零），证明OF=UF=0。binary64最小正输入为2^-1074，其平方根至少2^-537，远大于最小normal 2^-1022；最大有限输入的平方根小于2^512，也不会overflow。binary16／32有同类界限。NaN／负数／无穷分支及NV保留现行处理。这个结论不能无条件套用任意自定义FPSort。
2. 设 `r` 为现有按rm求得的结果，对上述有效输入，`NX = !(r*r == x)`，使用**精确平方**。FP64有效数53位，平方至多106位；将r精确扩展到FP128后做乘法，113位精度和指数范围足以精确表示这个乘积。FP16→FP32、FP32→FP64可同样论证。于是不需要两次FP128开方；正负零须用IEEE数值相等而非位相等。
3. NV、返回数值、舍入合法性检查、`accrue_fflags`条件、dirty状态和CSR回调保持原样。正式实施前先证明完整异常元组等价，覆盖全部合法rm、sNaN／qNaN、正负零、无穷、最小subnormal及边界值，再与参考SoftFloat对照及重跑旧样本。**本轮只有数学方案，没有宣布该实现已通过验证或具有确定加速。**

第二步针对加减乘除／FMA分别设计精确异常算法，优先使用有效数、指数和guard／round／sticky信息，减少把完整双宽结果重新求两遍。宜复用IEEE助手或证明充分的通用原语，不在Isla后端读取RISC-V函数／clause名称。

不能简单把向下／向上两次宽计算合为一次最近舍入：`binary64 RNE: 1 + 2^-200` 的结果是1，但应置NX。一次FP128 RNE也得到1，误判精确；原lo=1、hi>1能保留丢弃位。已用Z3常量求值确认，见 [single-wide-rounding-counterexample.json](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/single-wide-rounding-counterexample.json)。

Isla通用侧可以研究按位需求编码和已证明的FP值域恒等式，但“这里只比较5位”不能授权丢弃其算术依赖。此次OR恒等式没有解决成本；削弱前提得到SAT也不能决定完整路径可达。因此当前优先级是改进异常标志算法，再评估通用编码，不建议部署未验证的懒惰flags、断言切片或重试路由。

## 验证范围与收尾

本轮主矩阵有105项离线求解、8项结构分析，全部原式／等价形态的SAT都核对了完整原断言模型。11项返回未知，1项在外限内没有收回结果，均未记作UNSAT；3项VF增量检查已先打印60秒未知，后在清理阶段被75秒外限停止，分开记录。抽象和限制实验单独标注，不能作为生产正确性证明。

完整逐项时间、CPU、RSS、分类见 [all-results.tsv](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/all-results.tsv) 和原始 `results/*.json`；汇总见 [summary.json](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/summary.json)。单项结束快照最低可用内存约107.36GiB，没有触及40GiB停止线。长任务均后台运行，`codex exec -s read-only -m gpt-6.1-terra` 每5分钟复核并追加 [monitor.log](../../.worktree/isla-loopregion-20261111/fflags-cause-20261112/monitor.log)，结束标记触发自行退出。

未改Rust或Sail源码，未覆盖二进制，未构建、未并入集成树，未碰第79轮目录、主STOP、队列或配置。当前集成仍R9。本轮没有新跑整条RFW／VF、七项或888样本；这不是修复验收，后续模型／编码方案实施后须重新验证。
