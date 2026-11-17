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

### 恢复后deps构建与远端接续（验收中）

最新`isarch-primop34-deps`已完成：923库测试／7忽略、241顶层及附带测试、文档测试通过，默认测试IR为R3；release构建退出0，日志为`step34/deps-{library,top,release}.log`。本轮增量范围现为5份现有生产文件和4份新增原语／测试文件，其他tracked dirty与开工基线相同。

该版本KF1在preston131.342秒触32GiB保护退出143，执行错误0、无完整summary；最后采样120.553秒RSS30.780GiB，采样未必捕获触线瞬时峰值，保护事件为触线依据。辅助域裁剪也未解决KF1，不推断根因已经完全排除。停止重复调参，独立远端驱动继续其余密码／VIOTA及限定旧回归；4090被其他controller占用时用preston，不在本机新启isarch。

### 撤回额外引擎实验，恢复最小原语候选

`isarch-primop34-deps`的DM在preston1534.691秒触32GiB保护退出143，错误0，无完整summary；持续采样峰值31.840GiB，保护检查捕获超过32GiB。这与旧基线DM7201.130秒外限、采样9.557GiB的结果不构成同机速度比较，但已足以否定本轮将额外引擎改动作为已解决方案交付。

最终候选恢复为原`isarch-primop34`：候选`smt.rs`和`src/isarch/encoding.rs`精确复制回本轮开工快照，额外新增重放／依赖投影测试和实现移至`step34/retired-engine-deps/`归档；原语、Pure、慢SMT日志与模型da73b441／严格R3保持。最终增量仅3份现有生产文件及2份新增原语／测试文件，其他tracked内容与开工基线一致，格式检查通过。919库测试及原附带测试属于这个保留版本；923库／241顶层属于已退役deps版，不冒充最终版通过数。正在补最终版R3顶层检查。

后续验收目录为`step34/lookup-final-remote/`。同一lookup版已经完整结束的EF／SM4R／VIOTA不重复；KF1的503.448秒32GiB未完成结果保留。仅补缺少完整结果的DF／DM／EM／SM4K、旧VSM4K被中断基线和限定旧回归／888旧样本。退役deps版DF115.035秒／33条仅属于该版本，不能改署为保留候选完成。

### 保留候选的验收接续

最终保留版R3顶层241项及附带测试全部通过，日志`step34/lookup-final-top.log`，退出标记0；库919项／7忽略及原数学与文档测试不重跑。VAESDF在preston506.777秒／33条完整，采样峰值4.707GiB，无执行／SMT超时或未完成路径。VAESDM派4090、VAESEM接续preston；同版EF／SM4R／VIOTA已有完整结果，不重复。旧基线DF节点不同，不据此计算加速比。

### 保留候选验收结论（旧VSM4K基线对照仍在运行）

**七个目标完整完成，KF1仍未完成；最终保留通用查表／前缀的最小改动。888份旧样本全部接纳且后态一致。** 新候选整项及限定回归已收齐，旧VSM4K的补充基线对照尚在4090运行；不把它提前记为完成。额外重放／依赖裁剪实验已撤回，最终建议只针对下面的保留候选。

最终产物为`isarch-primop34`、模型`da73b441`、严格R3 IR（前述cd3675c9…）；Isla相对步骤3–4开工基线仅3份现有生产文件及2份新增原语／测试文件，`smt.rs`、`src/isarch/encoding.rs`已精确恢复。增量及完整源快照分别在`step34/isla-step34.patch`、`step34/source/`，`scope-check.json`的unexpected为空。旧二进制、IR、实验版本和失败记录全部保留；没有更新父仓gitlink、推送或切换集成基线。

以下均为path-merging／default／T32、默认SMT超时（未传`--smt-timeout`）、7200秒外限。无execution limit；32GiB任务RSS、20GiB节点可用内存及OOM保护保持。新启动的验收仅远端；VIOTA与KF1的本机记录发生在用户新增禁止本机实验规则之前，按原受测版本保留。

| clause | 保留候选结果 | 秒 | 缓存路径／用例 | 采样RSS峰值GiB | 节点 |
| --- | --- | ---: | ---: | ---: | --- |
| VAESDF | 完整finished | 506.777 | 33／33 | 4.707 | preston |
| VAESDM | 完整finished | 1894.718 | 48／48 | 6.161 | public-4090server |
| VAESEF | 完整finished | 520.845 | 33／33 | 4.612 | preston |
| VAESEM | 完整finished | 600.752 | 39／39 | 5.170 | preston |
| VSM4K_VI | 完整finished | 525.832 | 9／9 | 1.019 | preston |
| ZVKSM4RTYPE | 完整finished | 1866.737 | 33／33 | 4.927 | preston |
| VIOTA_M | 完整finished | 148.338 | 34／34 | 2.685 | public-Super-Server |
| VAESKF1_VI | 32GiB保护取消，未完成 | 503.448 | 未完整产出 | 32.220 | public-Super-Server |

七项完成记录均退出0、execution_confirmed=true，errors／execution-timeouts／smt-timeouts／unfinished-paths／omitted-cases／model-query-timeouts／pending-batches／sampled-paths均为0；缓存路径与用例数逐项核对相同。model-coverage仍为not-measured，这些数字不是全架构情况覆盖证明。RSS是持续采样峰值，可能漏过瞬时值；VIOTA另有内核VmHWM2.779GiB证据。KF1约496.744秒时触32GiB，503.448秒退出；其余目标没有32GiB保护事件。

证据汇总：`step34/retained-targets.json`；新接续运行的`lookup-final-remote/summary.json`、每项`task.json`／`batch.json`／`record.json`／`resources.json`／`remote-analysis.json`；先前同版EF／SM4R／VIOTA保留在`acceptance/`与`step34/summary.json`。已完成的同版本任务未重复。

#### 瓶颈判断及证明范围

- 查表仍是精确ITE选择：256项表仍需最多255个选择节点，优化为8层按位选择，并移除128位整数转换、范围查询和旧线性选择链；不是用未解释函数近似。表及SBox／CK数学内容仍在模型，CK为32项轮常量。旧DF的栈实际处于unsigned／vector_access范围查询，而DF／EF没有MixColumns，不能把这两项收益归给GF8。

- 新DF／EF／EM／SM4K的完整日志没有≥1秒SLOW_SMT；这不表示没有SMT／AST成本。新EF有界栈仍看到lookup_bits里的Z3_simplify、vext_control425／433元素写回及vext_regs244寄存器处理；没有量化各部分比例。

- DM完整记录有110条≥1秒SMT，最长2.186秒，位于zvk_utils.sail19的合法性条件，18行另有19条。分阶段为探索1504.301秒、fast_facts375.235秒（其中Z3重放374.088秒）、缓存写出6.676秒。剩余成本包含重放与外围组／元素展开；没有充分证据把1504秒探索全部归为GF8、查表或某一个循环。

- SM4R完整记录1条慢查询，4.096秒，zvk_utils.sail19:62–84；整项仍有1602.978秒探索、258.024秒fast_facts。SM4K完整记录无≥1秒查询，探索484.642秒、fast_facts38.589秒。不能用慢查询计数解释全部耗时。

- VIOTA完整记录106条慢查询，最长7.433秒在vext_control.sail139；外层活动mask的vext_mask_insts.sail335最高4.198秒。前缀已由通用原语共享，剩余活动判定／写回仍在模型。

- KF1没有GF8／MixColumns调用。完整旧栈把重开辅助编码上下文／完整验证定位到Solver::replay/from_checkpoint内的Z3_simplify，同时还能看到Rcon条件查询；查表原语没有解除32GiB。暂不能把Rcon表、256项SBox或循环中的任一项断定为唯一根因。两项额外引擎实验的失败和撤回见上节；它们不是最终交付的一部分。

lookup的全域符号等价、800项模型及实际IR布局核对，prefix的小N全枚举／实际N和M逐输出UNSAT、活动mask及inactive旧值证明均见本节前面的等价范围。保留版Rust库919通过／7忽略，顶层最终R3为241通过／0失败，附带测试及文档测试通过，格式检查通过；普通／SYMBOLIC严格检查、原语声明／宽度／函数体消失及实际小IR调用均已验证。没有用退役deps版的923项代替保留版结果。

#### 限定回归与合入范围

新接续批次共19项：四个目标及15项旧回归，18项finished、C_FLW不适用，全部已确认退出。旧回归为CLMUL、CPOP、AES64IM、AES64ES、SM4ED、VCPOP_M、VBREV_V、CSRReg、RTYPE、C_LD、JALR、C_FLW、FLI_S、VSETVLI、MRET。七组旧输入合计888份，所有报告completed，无未接纳、无不一致；CSRReg847个新用例接纳858份旧输入，其余六组合计30份。最终MRET是T32直接入口2条；步骤0–2旧Make烟测是T4／R2的4条，不能以代表数相同替代语义检查，也不把本次直接入口改称Make验收。

保留的lookup／prefix数学与模型接线、七目标完整、限定回归和888旧输入支持将**本次最小原语增量作为局部改动接纳**；仍未实际合入。KF1保持未确认，不能声称“整批八项已修复”。合入须同时带模型da73b441的五文件增量和Isla三文件注册／日志增量、两份新模块，并保留步骤0–2和冻结SYMBOLIC基线；不要带入retired-engine-deps或覆盖集成树其他dirty内容。未覆盖其他VLEN／ELEN整项、全部347项、完整AES密钥扩展组以及大规模浮点／访存回归；步骤5完全未做。

### 步骤3–4收尾与基线对照

**最终保留候选七目标完整、KF1未完成；最小原语增量可局部接纳，尚未合入。** 888旧样本一致及919库／241顶层结论保持。所有本任务整项运行已结束；没有继续试验引擎变体，也没有实施步骤5。

旧VSM4K补跑在4090于1808.491秒退出143，execution_confirmed=true、cancelled=true、执行错误0、OOM0；原因是默认“日志超过30分钟未更新”保护，采样峰值1.712GiB，未触32GiB或20GiB线。这不是7200秒外限超时，也没有完整summary／路径数，不能写PASS。旧第一次4454.920秒退出143是会话中断，两次原因分别保留；不再重复该已取得保护结论的对照。

| 步骤0–2候选＋R2基线 | 节点 | 结果 | 秒 | 完整路径／用例 | 采样RSS峰值GiB |
| --- | --- | --- | ---: | ---: | ---: |
| VAESDF | 本机 | 完整 | 3443.920 | 33 | 5.637 |
| VAESDM | 4090 | 7200秒外限，未完成 | 7201.130 | 无 | 9.557 |
| VAESEF | preston | 完整 | 1151.612 | 33 | 4.946 |
| VAESEM | 本机 | 7200秒外限，未完成 | 7201.451 | 无 | 6.920 |
| VSM4K_VI补跑 | 4090 | 日志停写保护，未完成 | 1808.491 | 无 | 1.712 |
| ZVKSM4RTYPE | preston | 完整 | 4151.038 | 33 | 6.057 |
| VAESKF1_VI | 本机 | 32GiB保护，未完成 | 300.865 | 无 | 触32GiB |

基线二进制没有本轮新增的成功慢查询日志，不能把无SLOW_SMT行解释为不存在慢查询。基线取栈位置及新候选慢查询／阶段耗时见前文；基线与新候选节点不同者不计算加速比。VSM4K没有完整旧基线耗时，不能给出完整加速倍数。

最终证据为`step34/final-acceptance.json`、`retained-targets.json`和`lookup-final-remote/summary.json`；汇总明确all_eight_targets_complete=false、baseline_VSM4K_complete=false及888旧样本通过。基线任务的“已执行完调查”与“clause完整”已分列，原自动done清单另留快照，不将保护中止混进完成清单。每五分钟terra只读复核追加monitor.log；全部运行结束后关闭本任务守护，最终只读复核继续写同一日志。未修改主STOP／progress／remote_driver或其预约，不覆盖根子模块、集成树或冻结产物。

最终terra只读复核确认三份结果一致，结论已追加monitor.log；常驻2230301、协调器2728885及末次复核3625624均已观察到退出，独立远端预约0。收尾记录`step34/monitor-closure.json`。

## A/B/C接续（2026-11-13，尚在验收）

本地实现、数学证明和严格IR完成，整项尚未实际启动，不能记性能PASS或更新主进度。当前主progress.json为286/347；正式round83使用冻结round9与round2 IR，而isarch-current是旧shared-initial入口。已逐文件核对当前集成与原语树，除本次数学原语／辅助SMT改动外，tracked及untracked生产源码一致。

自己的Isla本地分支为primitive/abc-20261112，提交d8e02043只暂存相对round9的原语增量及本轮SMT修改，未提交继承dirty；模型分支primitive/abc-model-20261112，b88854b1在da73b441上增加stable_pack。没有推送、更新gitlink或覆盖冻结源码。来源与完整增量在abc/integration-before.patch、integration-primitive.patch、integration-baseline-sources/及implementation.json。

A保留正常Z3化简，辅助编码只重建指令／初始寄存器（包括relaxed备份）／let及断言的传递依赖，纯SAT域保留全部断言依赖，返回的完整执行保存点不删定义和事件；终态具体化复用当前线程Context中的AST，新的Solver断言仍独立。先红后绿的依赖、别名和共享Context测试，以及4项编码回归通过。旧栈定位为多次完整replay/from_checkpoint中的Z3_simplify；尚待新整项确认内存根因是否完全解除，不把局部测试当作修好KF1。

B采用分块稳定打包：每块低count*W位连续有效，其余为零；右块左移left_count*W后与左块合并，最后按总数量保留old尾部。定义数线性，移位网络避免N²个动态vector_update。小N全部mask穷举、N=1/2/3/4/8任意符号mask／src／old与旧scatter一致；22种实际N/W拼接形态对任意左右count、数据和输出下标均UNSAT，形成递归归纳证明。实际N=1/2/4/8/16/32/64/128的活动mask逐位对任意64位vl与旧i<=vl-1条件均UNSAT，包括vl=0和超大vl。最大128×8位构造的独立Rust单测0.61秒、峰值48176KiB；这不是整clause的RSS预测。最大形态、全0／全1／最后一位／交替mask及old尾部测试通过。

普通Sail保留条件scatter／尾部循环，SYMBOLIC仅有stable_pack通用extern；MVVCOMPRESS非法检查及寄存器写回保持，q=vs1 & ~(ones << vl)逐位等价于旧循环的活动条件。数学表仍在模型。旧mvvcompress局部限制文件随其SYMBOLIC循环退役删除，仅mvxmatype／mvxtype的后续源码坐标平移；本轮命令完全不加载workaround。78份遗留配置、129区域、22锚点仅作源码位置校验，不能称为执行验收。

新严格R4 IR为9aebe944ee546035765fa6560d796c456ca4adf8cdf285639d9831d8bb83ebe8，352.366秒／退出0；普通严格检查退出0，10项extern／函数体消失及实际调用、800表项实际IR布局通过。库925通过／7忽略，顶层241及附带／文档测试通过；这轮顶层少量真实IR单测默认仍为R3，整项将显式用R4。两项追加的归纳／活动mask证明分别另有通过日志，不冒充同次完整库计数。

首次scheduler --watch-queue因其他controller占用而未通过准入，jobs实际未启动、无节点attempt／elapsed，记录在abc/remote-unstarted-001/；不是KF1性能失败。等待owner的辅助SSH命令首稿引用错误，已修复，未启动isarch。现以阻塞锁释放事件等待4090或preston，未修改其他controller／主STOP，未采用定时轮询。整项结果及合入进度稍后追加。

A首个实际运行：V1／R4在4090运行475.315秒，32GiB scope OOM退出143，execution_confirmed=true、执行错误0、无完整summary。原生systemd memory.events确认oom=1/oom_kill=1；保护没有放宽。SMT_REPLAY_SCOPE显示辅助域118→107、255→109、3103→114、5167→114、9493→114及1761→114事件，说明裁剪确实执行，但不能解释全部峰值。主计数未改，11项未派；当前在同节点做一次240秒定时停止的GDB诊断，属于有界取证，不是整项验收。

并行准备的第二个模型改动bc5aa9a2：Rcon十个常量分支在SYMBOLIC中用同一lookup_bits表达，普通match及r<10断言保持。对十个有效r逐项核对原match，六个填充值处于断言排除域；四位索引／32位任意符号表项与旧选择的UNSAT检查通过，普通严格检查通过，正在生成R5。此项尚未取得整项性能结论。首次GDB诊断因loader符号定位及脚本换行问题未取得有效Rust栈，未计验收；已修复后在同节点仅重做有界诊断。

R5／同一V1引擎在preston的KF1完整完成：29.849秒／6条，采样RSS0.627GiB；exploration21.225秒、fast_facts6.130秒（重放6.115秒），summary所有错误／超时／未完成／遗漏／pending／sampled均0。R4的辅助域虽然已有效裁剪却仍OOM，R5保持同一Rust生产代码，仅把Rcon模型的十路控制流选择换成精确数据查表，最大完整保存点仍有18582事件，内存却保持低位；瓶颈不是事件总数，主要是数值选择进入循环中的控制流合并后形成的重写负担。不同节点不计算严格速度比，也未做逐堆对象归因。修正后的有界GDB诊断又因其他controller竞争而未实际启动，没有新有效栈或性能结论，不再重复该诊断。

B整项MVVCOMPRESS在同一preston完整完成：9.363秒／18条，采样RSS0.876GiB，错误／超时／未完成均0，32GiB／20GiB／OOM保护保持。已放行同一合并候选的11目标复验及限定旧回归／888旧输入检查；主基线计数暂不修改，等待整组通过。

### A/B/C最终验收与本地基线接纳（2026-11-13）

**A已修复，B值得实施且已完成，C指定11条全部复验通过；本地集成入口已接纳，主确认由286/347增至298/347。** KF1原已确认，仅更新复验记录；新增数为11目标加MVVCOMPRESS共12，不重复计数。整批25项退出0：24项finished，C_FLW按模型not-applicable。七组888旧输入全部接纳、后态一致，所有错误／执行与SMT超时／模型查询超时／未完成／遗漏／pending／sampled均0。

| clause | 结果 | 秒 | 完整路径／用例 | 采样RSS峰值GiB |
| --- | --- | ---: | ---: | ---: |
| VAESKF1_VI | 完整finished | 29.849 | 6 | 0.627 |
| MVVCOMPRESS | 完整finished | 9.363 | 18 | 0.876 |
| VCPOP_M | 完整finished | 7.940 | 4 | 0.438 |
| VBREV_V | 完整finished | 36.962 | 34 | 2.600 |
| VGMUL_VV | 完整finished | 124.482 | 6 | 0.697 |
| VGHSH_VV | 完整finished | 159.217 | 7 | 0.637 |
| VAESDF | 完整finished | 135.136 | 33 | 3.637 |
| VAESDM | 完整finished | 216.134 | 48 | 4.679 |
| VAESEF | 完整finished | 136.715 | 33 | 3.696 |
| VAESEM | 完整finished | 166.523 | 39 | 4.149 |
| VSM4K_VI | 完整finished | 138.731 | 9 | 0.640 |
| ZVKSM4RTYPE | 完整finished | 458.289 | 33 | 3.053 |
| VIOTA_M | 完整finished | 29.962 | 34 | 2.631 |

全部在preston唯一运行，4090当时由其他controller占用；通过scheduler `run_remote.py --watch-queue`派发，T32／path-merging／default／默认SMT／外限7200秒，无执行次数限制、workaround、ordered_symbolic_retries、PPN绕过或固定x1。32GiB单任务scope、20GiB底线及OOM保护保留，最终版无保护触发。RSS为采样峰值，极短回归未必捕获真实峰值；不把0或约6MiB的短采样解释成实际内存需求。

#### 瓶颈结论与剩余成本

- KF1：R4裁剪辅助域后仍OOM，R5保留同一Rust生产代码、正常化简、完整执行保存点，仅将模型Rcon十路match改为精确查表后完整完成。旧有效栈与这一改动前后证据指向循环内常量选择引起的控制流合并／重放化简膨胀。没有逐堆对象归因，不把跨节点耗时当严格加速比。十个有效值、断言排除域及K4/W32符号查表等价均已检查。

- AES/SM4：本轮DF探索68.044秒／fast_facts62.909秒，DM83.887／127.434，EF68.589／63.819，EM74.029／87.996，SM4K96.929／38.691，SM4R216.430／236.637。fast_facts主要为Z3重放；它是剩余成本，不能从这些阶段数字把全部探索归给查表、GF8或某个循环。所见日志这六项无≥1秒SLOW_SMT；这不表示没有AST构造／化简成本。

- GHASH两项：VGMUL探索85.248秒／fast_facts36.523秒，VGHSH117.229／39.411；GF128逐位执行循环已由精确数学原语替换，外围组处理仍在模型。

- VBREV：所见2条≥1秒SMT，最长1.493秒在vext_control.sail139:5–19；VIOTA所见6条，最长2.858秒在同处，另有vext_utils_insts.sail393:11–36。共享前缀后探索26.142秒、fast_facts1.701秒；剩余为外围活动判断／元素与寄存器处理，未量化每一部分。VCPOP探索1.524秒、fast_facts0.092秒，另有4.884秒缓存写出。

- MVVCOMPRESS：stable_pack消除了符号scatter／尾部起点循环，探索6.047秒、fast_facts1.930秒。小N独立对照与实际22形态归并不变量组成完整数学证明；实际活动mask对任意64位vl等价，包括0和超大vl。最大支持128×8构造资源和整项实测均支持采用；普通Sail算法及非法规则保持。18个新代表与旧workaround下340路径不作同覆盖数量比较。

慢SMT计数来自主控保留的stream／tail去重日志，未额外fetch整份远端缓存；缺失记录不写成全日志证明。全域数学证明适用于本报告列出的位宽／参数域；整条运行仅RV64D、VLEN128，未全347项重跑，也未证明全部架构情况覆盖。

#### 采用位置与复现证据

本地Isla分支`primitive/abc-20261112`的生产增量提交为`d8e02043`，HEAD `3779c1b2`另补K4/W32查表等价测试。继承round9 dirty未被冒充为自己的提交，完整来源快照与增量在`abc/integration-baseline-sources/`、`integration-before.patch`、`integration-primitive.patch`。模型分支`primitive/abc-model-20261112`的步骤5提交`b88854b1`、Rcon提交`bc5aa9a2`叠于既有步骤0–4及冻结SYMBOLIC模型基线。模型clean，无push／gitlink变更；冻结集成树、根两个子模块和既有二进制未覆盖。

新二进制`.worktree/primop-bin-20261112/isarch-primop-abc-v1`生产代码与d8e02043一致；实际IR `.worktree/primop-ir-20261112-r5/rv64d.ir`来源bc5aa9a2，SHA `d21ee2ffe04b28aa5dafed9494b88fd9cc04a237a7d0f4853978733ce5dc7af5`，严格生成348.489秒／退出0，普通严格检查退出0。925库／7忽略、241顶层及附带／文档测试通过，另追加的两个证明独立通过；不冒充一次927全库。顶层少量真实IR单测默认R3，整项全部显式R5。

本次登记前重新核对：主progress为286、final-status逐项计数286、无新的已采用基线；第84轮独立候选元数据完整保留。本地基线的`isarch-current`、`ir-current`、`model-current`现分别指向上述二进制、R5及自己的模型树；`primitive-baseline.json`记录采用来源、备份与语义继承范围，`progress.json`和`final-status.json`均298。旧round9与round2入口继续保留，主STOP／remote_driver／他人队列没有改动，不自动恢复主队列。第84轮等其他线仍使用其各自冻结候选，不能把本线确认误说成它们已接纳原语。

旧回归CLMUL、CPOP、AES64ES、AES64KS1I、SM4ED及CSRReg／RTYPE／C_LD／JALR／C_FLW／FLI_S／VSETVLI均按预期结束；CSRReg847个新代表接纳858个旧输入，其余六组30份，共888。旧确认按数学语义与成员检查继承，不因哈希变化作废，也不宣称所有旧条目均在新版本重跑。

最终机器证据在`.worktree/primop-run-20261112/abc/remote-v2/`：`final-summary.json`、`scheduler/results.jsonl`、`resource-peaks.json`、`queue.json`、`remote-exit.json`；IR来源见`.worktree/primop-ir-20261112-r5/generation.json`。登记脚本`abc/promote_baseline.py`先生成提案、全部门禁通过后apply；备份位于`abc/adoption-before-1794518875/`，`adoption-proposal.json`最终applied=true。只查本次致命问题，未发现未关闭项，记录`abc/review-final.json`。


本批controller退出0、25项SUCCEEDED、自己的远端预约0，各项remaining_group_cleanup=false；三个旧事件监听器均按明确PID停止，收尾记录`abc/closure.json`。依据最新“长任务不轮询”规则，本轮由结果／退出事件接续，未恢复定期terra轮询；最终结论追加原monitor.log。本线任务结束。
