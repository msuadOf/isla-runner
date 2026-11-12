四条目标clause在最终修订IR上均完整完成：VCPOP_M7.938秒／4条、VBREV_V127.394秒／34条、VGMUL_VV1377.116秒／6条、VGHSH_VV1475.690秒／7条，错误、超时、未完成、遗漏和pending均为0。**步骤0–2在本次验证范围内可并入集成基线，尚未实际合入或推送。** 额外VAESKF1在新候选和旧round9＋旧IR上都触及32GiB而取消，仍须保留未确认，不宣称全量无退化。

## 产物和版本

- Isla候选：`.worktree/primop-20261112/isla/`，从现行round9树复制全部已提交及未提交源码；HEAD为31a36d2f，继承差异在运行目录 `baseline/isla-round9.patch`。共同参照仍为0008fae，不把继承改动算成本次新增。
- Isla生产增量仅 `isla-lib/src/primop.rs`、`primop/effects.rs`，另有一个原语测试模块。两份增量patch为 `primop.rs.patch`、`effects.rs.patch`；没有修改executor、SMT表达式类型或调度器。
- 模型候选：`.worktree/primop-20261112/sail-riscv/`，基于cbb4766f；**e1e4f089**记录原语改造，**d91d5ca3**固定冻结round2 IR原有的8份SYMBOLIC覆盖。后者从冻结model-source原样复制，1842行属于已有基线。
- 最终受测IR：`.worktree/primop-ir-20261112-r2/rv64d.ir`，干净模型d91d5ca3、Sail0.20.1、同一rv64d配置与候选插件，严格生成481.680秒／退出0。来源记录在同目录generation.json。
- 二进制：`.worktree/primop-bin-20261112/isarch-primop`，带smt-thread-interrupt，链接原有atomic Z3 5.4.0.0。修订模型后Rust生产代码未变，继续使用同一候选二进制。
- 修订版运行：`.worktree/primop-run-20261112/r2/`；原始命令在batch.json、scheduler-main/invocation.json，各报告和实际运行库maps一并保留。

没有推送、更新父仓gitlink或提交父仓。原集成树、根子模块工作树、冻结IR与运行二进制均未覆盖。

## 实施范围

步骤0：SYMBOLIC中的carryless_mul/mulr/count_ones直接extern，删除default函数及选择分支；保留其他helper仍用的__isla_use_extra_ops，以及round9计数降宽和%i到%i64检查。

步骤1：VCPOP_M复用count_ones(mask & vs2_val)，VBREV_V在活动元素上调用reverse_bits；新增通用isla_reverse_bits，并绑定已有brev8/rev8。普通构建的原逐位算法保留。

步骤2：通用gf2_poly_mul_mod(a,b,r)计算GF(2)[X]/(X^W+r)乘法，同宽输入输出、1..128位、具体常量r，不要求模数不可约。具体值直接计算；符号值构造精确mask、移位和异或，常系数省去零项。GF8的xt2/gfmul和128位GHASH共用实现；新原语均登记Effect::Pure。GHASH的字节内位反转、非法判断、vl/vstart、寄存器组和写回仍在模型。

普通GHASH的128轮算法抽入普通gf2_poly_mul_mod；普通AES表达式保留。SYMBOLIC只留extern。Sail条件预处理在顶层生效，xt2/gfmul采用单独val加条件function定义。

22份受源码移动影响的workaround只迁移region坐标和注释锚点，预算、偏置、strict及IR来源哈希不变。本轮整clause不加载execution-limits。源位置验证包含79份配置、130个现存region、22处注释锚点；历史132计数不代替当前实数。

## 数学等价证据与边界

永久测试位于候选 `isla-lib/src/primop/primitive_operator_tests.rs`。首批5项在实现前全部因缺注册失败（`tdd-red.log`），实现后全部通过（`tdd-green.log`）。完整库测试包含9项新增证明测试。

| 原语 | 已完成的等价检查 | 范围及组合条件 |
| --- | --- | --- |
| clmul及低／高／r切片 | W=4小域穷举；W=4/32/64/128实际注册输出逐位比较UNSAT；三个实际切片比较UNSAT；原条件更新的任意初值单步恒等式UNSAT | 逐轮从相同零初值归纳。mulr取P[2W-2:W-1]，mulh取P[2W-1:W]。128位输入的256位结果超过B129容量，最高有效项254仍经UNSAT核验 |
| popcount | W=0/1/8/16/32/64/128全1边界；每个前缀的范围和窄加法对128位旧加法均UNSAT；实际完整编码对窄参考UNSAT | 前缀不变量0<=count<=i，k=ceil(log2(W+1))不会溢出，最终零扩展到128位。继承的枚举状态＋窄化性能回归也在完整测试中通过 |
| reverse/brev8/rev8 | 支持域W=8/16/32/64/128每个输出位UNSAT；全反转另含W=1；具体边界及反转两次还原 | 分别证明整字反转、字节内反转、字节反序。B64宿主也测试128位符号结果；全反转零宽明确拒绝 |
| GF8 | 256²全部输入对独立多项式长除法穷举；xtime全部256输入；W=1/4/8实际符号／单侧具体／MixedBits对旧ITE循环UNSAT | r=1b；gfmul的4位y零扩展到8位。AES列矩阵及拼接源码未改，整体等价由各系数乘法等价组合，不宣称验证整个AES指令的所有架构状态 |
| GF128 | 任意Z/H/选择位/r的两种单步更新UNSAT；实际128位双符号、单侧具体及MixedBits结果对规范化旧循环均UNSAT；W=128的一步多项式长除法对约减递推UNSAT | 采用分步组合证明。见下方不变量；没有将随机样本当全域证明 |

GF组合证明：令M=X^W+r。H_i=(X^i*b) mod M，Z_i=(Σ[j<i] a_j*X^j*b) mod M。X*H最多出现一次W次项，按旧最高位异或M即得到余式；对应的W+1位长除法与mask更新已由SMT证明。Z更新的条件异或与mask更新也已证明。相同初值H_0=b、Z_0=0，经W轮归纳得到GF乘法；这也等于完整clmul多项式积对M取余。实际128位实现与已用单步恒等式规范化的参考循环比较UNSAT，覆盖实现接线、r=87、输出宽度和跳过末次无用H更新。常系数换边使用商环乘法交换律；跳过的后续选择位均已知为0。

GHASH调用边界经模型与IR核对：VGHSH为 `brev8(GF(brev8(Y xor X),brev8(H),87))`，VGMUL为 `brev8(GF(brev8(Y),brev8(H),87))`。这里brev8始终是字节内位反转；没有改成整字反转或字节换序。

曾失败的证明保留在 `proofs.log`、`clmul-proof.log`：直接比较整个大位宽CLMUL电路在10秒返回UNKNOWN。这不算反例或PASS。按调查允许的逐输出位拆分后，`clmul-proof-split.log`通过，完整库测试再次包含该证明。随后补充真实的具体／符号分段MixedBits，9项原语测试在 `primitive-final-tests.log` 再次全部通过，未改生产实现。GF128不宣称“未规范化的两整套ITE／mask电路单次求解通过”；它采用上述单步恒等式＋不变量＋实际输出的完整组合证明。

## 工具与回归验收

普通构建和严格SYMBOLIC生成均通过。新IR的7个数学extern声明、真实调用、宽度以及对应函数体消失均已核对，见ir-check-r2.json。小IR八项真实加载与执行通过，GF128最高位置位乘2得到87。

cargo fmt通过；完整isla-lib914项通过／0失败／7忽略，其余库集成与3文档测试通过。顶层初跑234通过、7项因缺IR失败；提供修订IR后，完整顶层 **241通过／0失败**，其余目标及文档通过（r2/top-tests.log）。release构建通过。最终修订IR另跑make solve-MRET，4条完整完成、make退出0，输出在r2/smoke/。Rust数学实现没有随模型基线修订改变。

修订版7项旧行为检查已完成：**888份旧样本全部接纳、后态一致，无未接纳或不一致项**。样本有效性靠实际--check-samples，不靠IR／二进制哈希。CSRReg保持847条，用858份旧输入检查；C_FLW因RV64不适用、旧输入0份。

| clause | 状态 | 用例数 | 旧样本数 |
| --- | --- | ---: | ---: |
| RTYPE | finished | 10 | 10 |
| C_LD | finished | 8 | 8 |
| CSRReg | finished | 847 | 858 |
| JALR | finished | 1 | 1 |
| C_FLW | not-applicable | 0 | 0 |
| FLI_S | finished | 16 | 8 |
| VSETVLI | finished | 3 | 3 |

原始语义报告在r2/runs/<clause>/output/sample-report.json，摘要见r2/old-samples-summary.json。

## 修订版整条clause

新IR／同一新二进制／冻结vstart配置副本，path-merging、default、T32；不传--smt-timeout，保留默认60秒；外限7200秒，不用execution limit。首次启动时4090/preston由第80／81轮占用，因此没有争用或停止其任务；本机按授权最多两个T32，60GiB准入，保留20GiB底线、OOM与32GiB单任务保护。用时包含实际进程与必要缓存写出，不含排队。

| clause | 修订版结论 | 用时（秒） | 路径／用例数 | isarch采样VmHWM（GiB） |
| --- | --- | ---: | ---: | ---: |
| VCPOP_M | finished／退出0 | 7.938 | 4 | 0.507 |
| VBREV_V | finished／退出0 | 127.394 | 34 | 3.104 |
| VGMUL_VV | finished／退出0 | 1377.116 | 6 | 1.051 |
| VGHSH_VV | finished／退出0 | 1475.690 | 7 | 1.027 |

四项目标均完整完成；路径缓存数与生成用例数分别核对一致。采样周期0.5秒，VmHWM是进程内核记录的历史RSS峰值，取运行期间观测到的最大值。原始逐项结果见运行目录r2/four-clause-results.json；最终范围证书见r2/final-acceptance.json，其中all_23_regressions_pass明确为false，不隐藏VAESKF1未完成。model-coverage保持not-measured，生成代表数不等于全模型覆盖。旧记录节点／IR／预算不同，不计算加速比。没有启用成功SMT查询逐条计时，无法报告其最长值；SMT超时按实际summary及日志记录。

## 首版发现及修订依据

首版模型e1e4f089、IR在primop-ir-20261112：四目标都完成，分别7.909／60.537／1709.536／1863.038秒，4／34／6／7条；这些仍是对应版本的有效结果，不能直接署为修订版完成。完整首版记录在运行目录first-ir-results.md。

首版VAESKF1_VI在269.938秒被32GiB保护取消，采样33.081GiB、无OOM，没有完成结论。之后CSRReg因unknown_extern在20.795秒全停。核对冻结round2的generation.json确认model_commit虽为cbb4766f，model_dirty=true：sys_regs、项目文件及6份SYMBOLIC浮点文件属于当时实际来源。干净cbb4766f中get_16_random_bits只有无C绑定且无函数体的声明。恢复冻结源码快照8文件后，修订CSRReg847条与858旧样本、合计888份检查均通过，unknown_extern已消失。

VAESKF1已单列复核：先尝试4090，预检返回Resource temporarily unavailable、无job/isarch启动；随后在本机T32／default／默认SMT／7200秒外限下复核，300.865秒由32GiB保护取消，观测RSS32.046GiB。主批次22项不受其单列取消影响，全部按预期结束。

为判断该现象是否在原语改动前存在，只追加一次同机旧round9二进制＋冻结旧IR对照，其他配置／T32／default／库／保护相同，外限600秒。旧基线同样在327.430秒因32GiB保护取消，观测RSS32.436GiB。两次均未到外限、无OOM，未出现完整summary或完成用例数；不是2h超时，也不是PASS。对照只支持“旧基线也能复现该资源现象”，不证明新旧性能完全相同，更没有查明根因。没有放宽保护或修改步骤3查表。

对照原始证据为r2/vaeskf1-comparison.json；修订候选和旧基线各自的problem.json、results.jsonl及命令保留。该已知限制不替代本次四目标和888样本的完成结论；全量347项无退化没有验证。

## 限定的受影响旧回归

以下均使用最终修订IR、新候选、default／T32及默认SMT，完整退出0，错误、超时、未完成、遗漏和pending均为0。数值语义由前述等价证明覆盖；不以代表数量相等代替语义证明。

| clause | 用时（秒） | 用例数 |
| --- | ---: | ---: |
| CLMUL | 5.116 | 1 |
| CLMULH | 5.114 | 1 |
| CLMULR | 5.312 | 1 |
| CPOP | 4.425 | 1 |
| CPOPW | 4.611 | 1 |
| VCLMUL_VV | 50.410 | 9 |
| BREV8 | 6.569 | 1 |
| REV8 | 7.683 | 1 |
| VBREV8_V | 116.177 | 34 |
| VREV8_V | 103.157 | 34 |
| AES64IM | 29.180 | 1 |

VAESKF1的未完成结果按上节保留。没有扩大到所有VCLMUL、XPERM、SM4或全部浮点clause。

## 源码核对、合入和未覆盖

主会话只核对相对round9的原语注册、Pure、位宽／位序、常系数换边、零项省略及模型边界；未复审历史继承实现。scope-check.json确认其他已跟踪生产文件及原有删除与集成树一致。新增8个模型文件另按冻结IR来源核对，不计为本轮数学原语设计。

原语步骤0–2的数学／接线／四条整clause及限定旧回归已完成，可作为局部改动并入；接纳时需同时保留模型e1e4f089与基线固定d91d5ca3的内容，不能再次从干净cbb4766f遗漏已有SYMBOLIC覆盖。Isla只取相对round9的两份生产增量和新增测试，勿覆盖其他工作。

当前修订版主批次22项均按预期结束（21 finished、C_FLW不适用），其中18项旧回归含7项888旧样本；额外VAESKF1在32GiB保护下仍未完成。没有将它加到“确认完成”清单，也没有更改主队列确认数或STOP。只生成RV64D/V128/ELEN64 IR，没有其他配置的整clause结论。通用GF拒绝0位、超过128位、异宽或符号r；当前B129支持128位具体r，B64宿主限于其可容纳的64位常量r，未覆盖B64上128位宽常量r。步骤3–5和VCPOP_V初值问题未改。监控每5分钟调用只读terra并追加monitor.log；本轮全部验收和对照结束后由主会话关闭自己的监控并退出。


## 步骤3–4继续实施（2026-11-12，取证中）

用户已批准步骤3和4；在d91d5ca3及现有候选上继续，旧内容保持其原受测版本。先对7项密码clause独立取证，再按证据选择通用查表优化；VIOTA_M采用共享exclusive prefix count。MVVCOMPRESS不做。计划见[步骤3–4](primitive-step34-plan.md)，证据在 `.worktree/primop-run-20261112/step34/`。当前尚无步骤3–4完成结论。

### 步骤3–4实现及当前证据

新实现已完成数学层测试及模型严格检查，整条clause尚在取证，暂不合入。模型本地提交`da73b441`；新二进制`.worktree/primop-bin-20261112/isarch-primop34`，严格IR输出使用新目录`.worktree/primop-ir-20261112-r3/`，旧二进制和r2 IR保持。Isla本轮增量独立记录为`step34/isla-step34.patch`，参照开工时保存的dirty基线，不把继承改动计成本轮新增。

- `lookup_bits(index, table)`要求正K位索引、恰好2^K个同宽正位宽表项，下标0对应索引0；不支持的域报类型错误。采用K层平衡ITE树，不做整数转换／范围查询。表仍在模型；三张256项表和32项CK以`~(x)`保留旧的255-x／31-x方向。CK是轮常量，不是非线性SBox。
- `prefix_popcount(q,M)`返回p[i]=Σ_(j<i)q[j]的低M位。N=0返回空vector、M必须为正；符号实现以ceil(log2(N+1))位累加器共享前缀，每项只做截断／零扩展。VIOTA令q=mask & vs2，活动位置写p[i]、其余保留initial_result；合法性检查与写回保持。普通模型将原逐位计数递推提取为同名helper，仍用原条件加一算法。
- 两项登记`Effect::Pure`。新通用慢查询日志仅在verbose时输出≥1秒SMT调用的operation、源码位置、耗时、是否超时，不改变求解或保存全量样本。
- TDD红灯：5项均因未注册而失败；实现后5项全通过。库测试919通过／7忽略，附带集成测试通过；3项文档测试首轮因RUSTDOCFLAGS遗漏加载系统4.13.3库失败，指定候选5.4库后3项通过。普通与SYMBOLIC严格检查均退出0；小IR两项实际extern调用得到0x78／0x02。日志位于`step34/`同名文件。

等价范围：查表对K=1/3/5/8及8/32/128位输出，以任意符号表项和任意符号索引，比较旧vector_access合法域的128位索引选择，结果UNSAT；覆盖MixedBits索引及宽结果。四张模型表全部800项枚举核对源文字表序与反向索引。前缀对N≤8全部位型穷举，M=1/4/8/16/64；N=1/2/4/8/16/32/64/128、M=1/4/8/16/32/64/128逐输出与旧128位整数计数及任意mask／inactive旧值比较，全部UNSAT。数学不变量为p_i=Σ_(j<i)q_j；p_0=0，下一步同加q_i，且最大值N能装入ceil(log2(N+1))位，再取低M位与to_bits_unsafe一致。尚未以其他VLEN／ELEN整clause验证，也未把这些局部证明当成完整指令写回已验收。

查表基线的有界gdb取证：VAESDF多worker在types_kext.sail:182的unsigned及vector_access附近查询；该指令没有MixColumns，当前证据不能归因于GF8。VAESKF1的35秒取栈同时看到Z3_simplify重写／缓存及types_kext.sail:92–104轮常量match查询；尚不能据此证明32GiB唯一根因。两个诊断均主动终止、不计整clause结果。基线7项保持T32/default／默认SMT／7200秒及32GiB保护，分三个节点各一controller。整项结束后再补完成、用时、路径与峰值RSS表。

严格r3 IR已生成：`cd3675c9184ff1af3bcf67083d1c26f078b90314a243f3491aa542567d035bf7`，1450.007秒／退出0。两个新extern分别为`(%bv,%vec(%bv))->%bv`与`(%bv,%i)->%vec(%bv)`，均有实际调用且无同名函数体。SBox／CK helper不再经过unsigned、整数窄化或vector_access；800个实际IR表项与源码反向存储逐项相符。原步骤0–2的7个extern和备用循环移除仍成立。79配置／130 region／22注释锚点通过，仅保留基准IR哈希告警。VIOTA旧源bit判断已消失，原偏置区域锚定替代的纯prefix调用，不迁到外层活动mask；foreach区域只随源码移动，限制参数保持。`scope-check.json`确认Isla其他tracked文件与本轮开工dirty基线一致；本轮只改3个现有生产文件及新增原语／测试两文件。

阶段性整项证据：旧ZVKSM4RTYPE在preston4151.038秒／33条、采样峰值6.057GiB完整结束；新VAESEF在同节点520.845秒／33条、4.612GiB完整结束，对照旧1151.612秒／33条、4.946GiB。新项无≥1秒SLOW_SMT记录；这不表示SMT相关总成本为零。新VAESEF的35秒有界栈同时看到lookup_bits内Z3_simplify、write_single_element的vext_control.sail425／433整数转换与界限比较、set_V_bits的vext_regs.sail244寄存器处理。它没有MixColumns，不能归因GF8；查表优化已有收益，但剩余成本含元素写回和AST重写，尚无各自耗时占比。诊断按脚本kill后wrapper读/proc遇退出竞态，退出1；完整栈已取得、进程已确认退出，脚本竞态已修，未为此重复诊断，不计验收PASS。

### KF1后续通用优化与会话中断恢复（最终验收待运行）

lookup候选的KF1仍未完成：496.744秒时采样RSS32.221GiB触线，503.448秒中断，执行错误0。它不能列为完成。VIOTA_M已148.338秒／34条完整完成，采样RSS2.685GiB、本机VmHWM2.779GiB；慢查询106条≥1秒，最长7.433秒在vext_control.sail139，前缀外的活动mask判断335行最长4.198秒。

完整KF1栈进一步显示：Z3_simplify位于Solver::replay/from_checkpoint，分别由encoding_paths启动辅助编码和验证完整路径调用。原函数保留所有定义，在每次重放时再次化简；共享加法前缀会被展开为重复包含历史输入的多元项。新增的通用策略只在重放DefineConst时省去重复化简，按原事件构造表达式；全部声明、定义、断言、属性、符号编号保持，新执行定义仍化简。没有丢弃数学约束，也没有密码或RISC-V专用条件。

先写两项测试：原实现的二层加法重放变为3元，DAG形状检查红灯；修改后保持二元，且约束、符号新鲜性、位向量属性和传递模型值检查通过。随后921库测试／7忽略、241顶层及附带测试、文档测试通过，新二进制为`.worktree/primop-bin-20261112/isarch-primop34-replay`。Sail提交和r3 IR保持，不因Isla重放代码变化再生成相同IR。此优化的性能结论尚待最终整项验证，不能把单测当作KF1已修复。

会话重启中断了常驻实验父进程：旧VSM4K基线的节点result确认143／cancelled、4454.920秒、错误0，属于外部中断；其完整基线需补测。最终版KF1首试的jobs／requests均为0，controller143/-15，未实际启动。此前lookup-only EM因更换候选主动停止，2218.249秒，不计外限超时或完成。所有原始目录保留，退出证据在`step34/recovery/`及`replay-v4/retired-v3.json`。

按用户重启后的新资源规则，后续任何isarch实验／整clause只在4090或preston运行，4090 priority=100优先，本机只编译／构建／IR。已归档禁止再使用的本机派发驱动。当前两节点由主队列占用，`step34/final-remote/`独立守护只读等待owner／负载／内存空槽，不修改主队列。既有terra守护存活并继续每5分钟只读追加monitor.log。原来已完成的源码、严格检查和Rust测试不重跑。

### 最终版首次远端试验及辅助域裁剪（验收仍未完成）

重放DAG候选首次实际运行于4090：KF1约372.096秒时，节点可用内存19.044GiB低于20GiB，采样RSS28.314GiB；376.179秒退出143，错误0、无OOM。它尚未完成，不能归为32GiB触线或PASS；相比本机旧结果节点不同，也不据此计算速度比。记录在`step34/final-remote/attempt-001-final-VAESKF1_VI/`。

进一步核对：辅助编码原先只过滤断言，仍构建所有输出定义；可满足性检查也重放所有输出定义。因此新增通用保存点依赖投影，只用于不读取历史事件的临时SMT上下文。输入包含指令、所有初始寄存器（含relaxed备份值）、所有let的符号；保留这些输入和每条断言的传递定义依赖、全部类型和声明，忽略不参与其计算的定义及非SMT历史事件。可满足性检查保留全部断言及依赖。返回终态求值的保存点仍是原完整执行域加编码后缀，完整定义／架构事件没有删掉。

两项先红后绿的单测验证别名、约束、位向量属性及原事件后缀组合；4项编码回归通过，新增寄存器／let别名两种模式，确保不能漏掉初始状态的间接定义，普通／压缩拒绝与完整执行域过滤保持。最新实现还在完整Rust检查和新命名二进制构建中，尚无该版本整clause结论。

候选默认`rv64d.ir`忽略链接已从R2切到R3，原文件不覆盖。此前921库／241顶层通过时，少量真实IR单测读取R2；下一轮完整检查将读取R3。实际整clause一直用显式IR路径，不因链接变动改署旧结果。通用前缀输出宽度须为具体或当前路径可证明唯一的正整数；未承诺直接支持任意未定长度。
