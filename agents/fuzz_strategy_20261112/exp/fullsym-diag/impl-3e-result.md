# 第3e块：全符号3c／3a语义人工抽检

**已收尾，未发现具体语义不一致，但双向抽检未完成。** 本轮查看119份3c代表：STORE62份整批通过；LOAD57份返回字段一致，但45分钟内未扫描完整DAG。同62份STORE在一次3a检查中运行90分钟，只返回14份，未达到至少30份的交叉抽检目标；14份具体结果一致，其中11份仅缺mip记录、3份所有具体字段严格相同。`mip`已明确归类为**记录差异，不是已发现的状态计算错误**。代表包含正常、访问异常、页异常、模型异常及多种分页／PTE位组合；没有实际跨4KiB页边界的访存见证。反向64份因共享队列未获派发，预算收尾时单项取消，**未测**。

## 范围与判据

只读使用第3d轮冻结的3a／3c程序、原IR、原fullsym场景及完整DAG；3a来自第3b前备份，3c含第3b同步剪边和第3c读取条件共享。源码HEAD均按既有provenance记为`31a36d2f`，dirty增量另有各轮补丁，不能只凭HEAD代表完整程序。没有重建、修改模型或IR，也没有哈希核对。

运行期间，其他并行会话将候选树原dirty内容提交，初末状态因此不同；最终HEAD见final-check.json。本轮未进行Git写操作，实测仍只绑定3d冻结的程序、缓存和配置，不将结果转署新提交。

每份查看完整`result`、`terminal`、前后寄存器、前后内存、`isa_state`，并检查`guard_unique`、`post_unique`。`ret_val`是未具体化的符号显示，另列差异，不替代完整返回值。跨版本寄存器缺项保留，不把未记录值当成0。

整批通过还要求全DAG扫描完成、每份恰好一条接纳路径且无不一致；超时前单条返回不能冒充整批通过。

## 批量运行

所有计算经原daemon的`append_queue.py`提交，节点由scheduler决定；没有另起controller、停止daemon或取消他人任务。任务和有效配置见[执行计划](impl-3e-evidence/plan.md)、[准备与调整](impl-3e-evidence/preparation-notes.md)及同目录各tasks文件。

| 方向 | 输入数 | 状态 | 说明 |
| --- | ---: | --- | --- |
| 3c STORE代表 → 3c STORE完整DAG | 62 | **62/62通过** | 1796.088秒，退出0，completed=true；各1条接纳且一致路径 |
| 同62份STORE代表 → 同一次3a STORE judge | 62 | **超时；返回14份** | 5404.452秒、124；没有最终report，不能将余48份判为不接纳 |
| 3c LOAD代表 → 3c LOAD完整DAG | 57 | **57份返回一致；全扫描超时** | 2700.380秒、124；没有最终report，未完成跨全DAG的接纳计数核对 |
| 3a STORE原代表 → 3c STORE完整DAG | 64 | **未测：排队后取消** | 32核／8核／1核声明均未启动；最后请求于14:03 UTC取消，非执行失败 |

每项的退出码及进程结束凭据分别见[STORE自检](impl-3e-evidence/store-3c-judge-result.json)、[3a交叉](impl-3e-evidence/store-3a-judge-result.json)、[LOAD](impl-3e-evidence/load-3c-serial-result.json)。本次3a二进制缓存的读入、校验和DTO重建合计249.088秒；后续耗时属于完整judge扫描，不能把90分钟都称为缓存加载。

逐条查看表：[STORE自检62份](impl-3e-evidence/store-self-review.md)、[LOAD返回57份](impl-3e-evidence/load-self-review.md)、[3a交叉返回14份](impl-3e-evidence/store-cross-3a-review.md)。同名comparison.json保留全部实际字段差异；三组ret_val显示差异均为0。LOAD的57份和3a的14份均为各自已返回记录内的不同输入，不以超时前无重复替代完整DAG的唯一接纳证明。

3a以`class_cap=1 / path_cap=1`从完整STORE缓存导出，35分钟外限124，保存1,380份完整JSONL代表；这是部分导出，不是完成全体corpus生成。其中317份有mip，选64份做反向检查，含25份正常完成、39份访存异常；没有为兼容新judge补造寄存器值。[选择记录](impl-3e-evidence/reverse-selection.json)。

原3c导出的66份STORE中4份、60份LOAD中3份缺mip，现有完整judge在路径成员检查前就要求该字段，本轮没有签收这7份。[selection.json](impl-3e-evidence/selection.json)列出编号。初始本机输入链接失败、缺字段失败、排队取消和并行LOAD的RSS保护分别保留，详见准备记录；不误记成语义反例或墙钟超时。

## 人工查看与覆盖

STORE62份包含28份`Retire_Success`、14份`E_SAMO_Access_Fault`、13份`E_SAMO_Page_Fault`和7份模型异常。satp模式0／8／9／10分别12／18／14／18份。逐条指令字段、有效地址、返回、内存规模和改写寄存器见[输入查看表](impl-3e-evidence/store-input-review.md)。

LOAD57份包含8份正常完成、20份`E_Load_Access_Fault`、24份`E_Load_Page_Fault`和5份模型异常；satp模式0／8／9／10分别8／10／19／20份。[逐条输入表](impl-3e-evidence/load-input-review.md)与[覆盖汇总](impl-3e-evidence/input-coverage.json)保留实际取值。3a已返回14份也包含正常、访问／页异常及模型异常，仍是原62份输入的有限子集。

按satp根PPN与虚拟地址定位根PTE，已见低8位`01`、`11`、`1b`、`9f`、`df`等组合，包括非叶、权限位及A／D差别。具体地址和值保存在[根PTE记录](impl-3e-evidence/root-pte-review.json)，不把任意访存数据都计为PTE覆盖。

这些输入没有实际跨4KiB页边界的访存；页尾恰好结束不算跨页。也未覆盖全部异常原因或全部PTE位组合。这里的全符号是既有直接clause场景，部分代表的width字段为0；原IR的非1／2／4分支调用8字节访存，不能把该值当作新硬件编码。

## mip：明确归类为记录差异

第3d的sample3／4，两版所有共同寄存器、完整返回、内存、ISA状态和终态类型相同；唯一字段差异为3a前后均未记录mip，3c前后均记录0。[逐项寄存器表](impl-3e-evidence/mip-register-comparison.md)保留全部寄存器对照，没有删除该差异后冒充严格相等。

原缓存证明：3a命中路径前后集合均不含mip；3c前后mip分别保持同一个符号v548／v541。3c中额外的读取来自CLINT分支，但这些具体输入的读取条件均为false。共享条件的原定义也已回读，确认只是同一条件的`Or(G,G)`，没有另一条隐含读取。

导出和judge使用路径保存的寄存器集合。惰性寄存器未初始化、未访问时可以缺席；合并路径会把其他臂的条件读取一起保存。3a不会因为输入JSON带了mip就复制该字段到输出。两版的收集算法没有在3b／3c中改变，变化来自路径合并范围。完整源码依据、条件与原始条目见[mip调查](impl-3e-evidence/mip-analysis.md)。

缺mip使部分旧代表无法直接进入新完整judge，这是**记录与检查入口的兼容性限制**，应与指令结果错误区分。本轮不修改该入口。

本轮3a返回中缺mip的11份也已逐份追查：3c前后mip为同一符号，全部已记录条件读取均未激活；其余3份两版均保留`mip=0x80`且前后值一致。[逐份条件与共享定义](impl-3e-evidence/mip-3e-guard-evaluation.json)没有把两份历史样本的原因直接套给所有新记录。

## 两处生产改动的人工判断

- **3b**：在完整、未过滤异常的CFG上证明常量，再同步删除两个图中与常量极性相反的边。未证明的边继续保留；槽删除仍受出口活跃性、声明范围、取地址和RETURN等保护。该增量取消不可达读取造成的保守拒绝，没有发现新删实际可达读取的路径。
- **3c**：两处`Or`改为已有`DefineConst`的Var引用。已核对SMT实现：定义直接登记表达式AST，不声明新自由输入，也不添加断言；原事务与检查点重放保留定义。因此只是共享表达式，输入域和读取条件真值不变，没有发现架构状态转移变化。

这项判断来自读取独立diff和实现依赖，不是“测试通过所以正确”。详细边界见[增量人工审查](impl-3e-evidence/code-review.md)。有限抽检不等于全输入域等价证明。

## 收尾

2026-11-14约12:10—14:08 UTC完成本轮准备、运行、检查和收尾，约1小时58分钟；首次append为12:13:47 UTC。14项请求均为finished或cancelled，无本轮在途请求。实际启动的请求都有退出及execution_confirmed凭据，5项排队取消由queue_cancelled=true明确确认未启动；原共享daemon和其他会话的运行任务保持。最终队列、进程与文件范围核对见[final-check.json](impl-3e-evidence/final-check.json)。

没有修改源码、IR、T1、其他工作树或共享配置。只新增本报告与`impl-3e-evidence/`，未提交。辅助命令只作一次性提取、选择和逐字段查看，没有实现新的探索、judge或通用验证脚本。

未完成项：3a对62份的完整交叉扫描及至少30份返回目标；LOAD整批扫描和全DAG唯一接纳核对；反向64份的实际judge；跨页访存见证；7份缺mip代表的直接完整认证。不能据现有结果宣布3a与3c全输入域等价，也没有观察到语义反例。mip记录差异与两处增量的人工判断已分别交付，不依赖上述未完成项作结论。
