# 浮点异常算法独立候选结果

**不建议整体并入。** 已在独立模型候选替换binary16/32/64的sqrt、add/sub、mul/div异常标志算法，普通/SYMBOLIC严格检查、新IR、35/327/8860真实helper及数学/源码独审通过；有限参考测试未发现数值结果或五flags差异。但两版的五项目标向量clause都因默认60秒SMT错误失败，没有一项完整结束，尚未达到本轮性能目标。

R2的有效进展是：VFUNARY1最终超时根断言已从R1的VSQRT移到VREC7，明确排除了VSQRT/VRSQRT7，不能把该新错误归因于整数sqrt判据；同时也没有证明全部VSQRT路径都已完成。七项旧浮点均finished、32份旧样本全部重新接纳且后态一致，但F_BIN_RM_TYPE_S因一次合并拒绝生成24→25条，数量一致指标不通过。旧FD fast/guard及静态识别器的继承失败原样保留，未写成全套PASS。

候选和所有原始证据在[独立目录](../../.worktree/fpexc-20261112/)。没有改集成树、集成运行目录、根Isla/模型工作树、共享Z3、既有二进制、主队列或父仓gitlink；模型仅本地提交，没有推送。生产Rust未改，候选release放在[独立二进制目录](../../.worktree/fpexc-bin-20261112/)。

## 源码及算法范围

模型从cbb4766f独立检出。首先以本地提交673fdd03复现R9受测IR已有的SYMBOLIC浮点前置源码（八文件），它是测试基线，不能当作本轮异常算法新增；本轮相对673fdd03只改`model/core/ieee_fp_exceptions.sail`。Isla直接复制R9集成源码，不含第八轮General候选。

| 版本 | 模型提交 | 算法 | 新IR |
| --- | --- | --- | --- |
| R1 | 49f7ef6669d54c114e7ea99fb578e1eaa3123556 | sqrt宽平方；add/sub整数有效数；mul共享精确宽积；div交叉乘积 | ir-final/rv64d.ir |
| R2 | 0082b1bf0b433c4d2bf66f038ef6d1b8483f2034 | 仅sqrt再改输入整数完全平方判据 | ir-r2/rv64d.ir |

提交链及可复用补丁见[model-commits.json](../../.worktree/fpexc-20261112/evidence/model-commits.json)、[R1补丁](../../.worktree/fpexc-20261112/evidence/fpexc-model.patch)、[R2累计补丁](../../.worktree/fpexc-20261112/evidence/fpexc-model-r2.patch)。补丁不包含前置基线复制；以后与通用原语候选合并须单独核对双方基线。

- sqrt：有效非负有限输入的根始终在目标normal范围，OF/UF恒0。R1以精确宽平方`r*r==x`判NX；R2把x写成m*2^k，以N=m<<parity(k)是否为整数完全平方判NX，固定27步恢复整数sqrt，只需输入，不增加符号控制分叉。保留原NV/valid及数值结果。±0采用数值语义。
- add/sub：有效指数和含隐藏位有效数分解；近指数在127位精确幅度上对齐、恢复测试排除丢位；远指数非零小项必NX；同格式tiny精确和总在subnormal格点上，UF=0；OF按最大有限、中点、下一指数幂三个精确阈值及舍入方向判定。
- mul：有限乘积至多2p位且指数在宽格式范围，两次RDN/RUP宽乘严格等于同一个RNE精确宽乘，复用原阈值助手。
- div：原有限且非零除数门内，NX用有符号`widen(r)*widen(y)==widen(x)`，阈值商比较改成交叉乘积比较；六个乘积至多2p+1位，精度/指数均精确。不改严格/非严格边界、NV、DZ。
- FMA不改：宽乘虽精确，再加c仍可能丢远指数sticky，完整取消情形未证，不把乘法结论外推。
- 转换不改：已有单个可精确表示源值的阈值比较，并非本轮双宽重复算术；未证明另有更便宜的完整算法，不扩大范围。

## 等价依据及测试范围

全输入域的依据是[数学推导](../../.worktree/fpexc-20261112/proofs/equivalence.md)及[gpt-6.1-sol high独审](../../.worktree/fpexc-20261112/proofs/review.md)，覆盖三格式、五种合法舍入模式、渐进下溢。有限机器检查不能称作全位域solver UNSAT证明。实际数值结果r沿用原FP运算；等价契约不包括向异常助手传入任意错误r。

| 运算 | 独立SoftFloat比较 | 旧/新Z3固定输入表达式检查 | 结果 |
| --- | ---: | ---: | --- |
| R1 sqrt | 1,442,880 | 4,455 | 无差异 |
| add/sub | 15,236,800 | 19,380 | 无差异 |
| mul/div | 4,128,960 | 18,810 | 无差异 |
| R2整数sqrt | 1,442,880 | 4,455 | 无差异；任意满足不变量的恢复步骤，两臂反例均UNSAT |

sqrt包含binary16所有65,536位型×五rm，binary32/64随机和所有指数边界；其余包含NaN/inf/±0/次正规、取消、溢出、tiny中点与邻值、舍入方向镜像。source TDD red/green及参考日志保留在候选logs。R2负指数奇偶用有效指数最低位xor常量，先扩展再移位；余数/试减值界小于2^30，输入N和前缀仍保留54/64位。

早期mul/div测试原型把tiny阈值误放在最终subnormal格点，SoftFloat在f16 `3bff*0400` RNE抓到：结果0400仍需UF|NX。修正的是测试参考，生产源码原阈值未改错。最终18个常量另由独审解码核对：tiny_predecessor=N-q/2、tiny_midpoint=N-q/4。最终Z3日志为`*-z3-reference-final.log`及`muldiv-z3.log`，带before-reference-threshold-fix的旧日志仅作历史，不算最终通过。

R1普通/SYMBOLIC严格类型检查通过；R2重验退出均0（普通276.211秒、SYMBOLIC29.109秒）。R2新IR也已生成（1213.993秒，部分时段有主机I/O等待，不与R1生成时间作算法速度比较），35/327/8860真实helper均通过。新IR均使用候选`isla/scripts/regenerate_ir.py`、严格SYMBOLIC选项、干净模型提交与全新输出目录。R1生成578.694秒。R1真实IR完整结果位及五flags helper：legacy35、helpers327、extended8860全部通过，差异查询要求UNSAT。

**旧测试框架有继承失败，未写PASS**：同runner/config在R9与R1上的FD状态行完全一致，18个普通路径状态行通过，12个fast状态行失败；guard另2个fast失败。两个静态脚本在两版都因旧助手名/识别器失败，NaN-unbox检查通过。没有删预期或放宽检查来让其通过。证据见[状态差分](../../.worktree/fpexc-20261112/evidence/fd-state-differential.json)、[验收前置记录](../../.worktree/fpexc-20261112/evidence/measurement-prerequisites.json)。R2也已逐行复验，与R9状态/guard行完全相同；两个静态检查仍退出1，NaN-unbox仍通过，继承失败未修。

## 整条clause实测

本机同一候选release、原生default、path-merging、每项T32，默认SMT60秒（未传`--smt-timeout`）、外限7200秒，无execution limit。调用记录逐项保留`command.json`，使用既有atomic Z3私有路径、不改共享安装。最多两项并行；可用内存低于40GiB不启动、低于20GiB只停止自有进程。验证期间第81/82/83轮或其他独立候选占用机器，旧版的节点、并发、外限和SMT预算并不全部相同，不计算稳定加速倍数。

五项目标在R1、R2中均因真实SMT执行错误停止并保留dump；不是跑满7200秒。检测到错误后停止自有isarch，故退出信号不能单独当作错误原因。尚无最终JSON/用例总数，不用局部merge successes代替完成。

| clause | 旧版已有数据 | R1耗时/结果 | R1 RSS GiB | R2 |
| --- | --- | --- | --- | --- |
| VFUNARY1 | R78默认60秒：288.065秒后SMT错误；R79单次600秒：1909.141秒后SMT错误 | 348.985秒，523行SMT错误 | 首轮未捕获；独立补跑408.681秒、8.258 | 1389.730秒，523行SMT错误；8.370GiB；最终操作已为VREC7 |
| RFWVVTYPE | R77默认60秒：91.520秒后SMT错误；R79单次600秒：7200秒外限、107.07GiB | 1334.081秒，523行SMT错误 | 12.256采样 | 1215.437秒，523行SMT错误；9.177GiB |
| FWVVTYPE | 旧记录1145秒外限，非7200秒 | 150.912秒，523行SMT错误 | 首轮未捕获；独立补跑110.767秒、5.155 | 123.586秒，523行SMT错误；5.454GiB |
| FVVTYPE | 旧记录1145秒外限，非7200秒 | 144.459秒，523行SMT错误 | 9.301采样 | 173.535秒，523行SMT错误；8.152GiB |
| VFUNARY0 | 旧轮取消，无完整对照 | 834.199秒，vext_fp_insts.sail441行SMT错误 | 9.412采样 | 1309.872秒，fdext_regs.sail523行SMT错误；10.165GiB |

RSS“采样”每秒读取实际native进程VmHWM，可能漏退出前最后一秒；前两项错误处理使GNU time未写首轮资源，所以单独补跑保留时间和内核RSS，不把补跑RSS拼到首轮时间。后续R2已改为只停实际isarch，让time正常收取退出码/RSS。详细见[r1-final-audit](../../.worktree/fpexc-20261112/evidence/r1-final-audit.json)、[补跑](../../.worktree/fpexc-20261112/evidence/rss-repeat-results.json)。

R1新dump确认替换已生效：VFUNARY1由2次FP64 sqrt＋4次FP128 sqrt变成2次FP64 sqrt＋2次FP128 mul；FWVVTYPE仅1次FP32 mul＋1次FP64 mul。另两份真实dump：RFWVVTYPE仍有4次FP64 add、但已无FP128 add；FVVTYPE有1次FP64 div及7次FP128 mul；VFUNARY0这份目标没有FP算术。以上是完整dump中共享DAG的节点次数，不是动态调用次数，不能仅按数量推算耗时。结构记录见[runs-timeout-structure.json](../../.worktree/fpexc-20261112/evidence/runs-timeout-structure.json)。源码算法替换不能保证SAT电路易解，R1性能目标未通过。R2进一步移除sqrt flags对数值结果的依赖，最终错误操作也已改变，详见下段。

R2的关键限定：超时query的根合取断言已固定操作为VREC7，并明确排除VSQRT/VRSQRT7；R1根断言则固定VSQRT。R2最终dump为1,064,822字节、32,430个共享DAG节点，没有FP算术。因此不能把R2的新错误归因于整数sqrt判据，也不能把不同操作/不同阶段的dump大小直接当成同一查询的膨胀比例。证据见[vfunary-timeout-operation.json](../../.worktree/fpexc-20261112/evidence/vfunary-timeout-operation.json)。它说明最终观察到的瓶颈已移动，不证明整条VSQRT子集的所有路径都已完成。

VREC7调用位于`model/extensions/V/vext_fp_insts.sail:859`，倒数近似及特殊值/flags由`vext_fp_utils_insts.sail:509–610`处理，本轮没有改这些文件。R2的RFW dump仍有4次FP64 add；FW这份是1次FP64 add，说明与R1的mul样本并非同一运算。R2只改sqrt，不能把其他运算的耗时浮动计为这次算法收益。

旧浮点整项回归（R1六项、R2七项；数量变化单列）：

| clause | 旧版耗时秒 | R1耗时秒 | 用例数 | R1 RSS GiB | R2 |
| --- | ---: | ---: | ---: | ---: | --- |
| F_BIN_RM_TYPE_S | 195.842 | 186.504 | 24 | 2.465 | 404.200秒／25条／2.680GiB |
| F_BIN_RM_TYPE_H | 30.629 | 44.056 | 24 | 1.764 | 144.279秒／24条／1.757GiB |
| F_UN_RM_FF_TYPE_S | 15.907 | 36.068 | 6 | 0.801 | 24.433秒／6条／0.560GiB |
| FLEQ_S | 2.810 | 8.007 | 1 | 0.370 | 39.545秒／1条／0.336GiB |
| FLI_S | 18.342 | 12.023 | 16 | 0.839 | 48.584秒／16条／0.872GiB |
| F_UN_RM_FF_TYPE_D | 102.374 | 228.502 | 18 | 2.191 | 103.149秒／18条／1.386GiB |

R2另补半精度一元回归F_UN_RM_FF_TYPE_H：旧版24.614秒/30条，R1未测，R2为52.784秒/30条，RSS1.672GiB、完整finished。七项旧浮点均完成；除下述一项分组数变化外，其余六项数量一致，32份旧样本语义均通过。

R2回归限定：F_BIN_RM_TYPE_S完整finished，但生成数24→25，耗时404.200秒、RSS2.680GiB，不能写“用例数一致”。24份旧样本仍全部接纳且后态一致。日志有1次SMT合并拒绝（成功264→263），23个路径标识保持，旧1个fdiv.s RNE输出被2个fdiv.s RNE输出替代；这是输出分组改变的证据，不以路径标识代替语义验证，也未据此宣称全路径覆盖等价。[详细记录](../../.worktree/fpexc-20261112/evidence/r2-fbin-count-change.json)。

F_BIN_RM_TYPE_S的24份、FLI_S的8份旧样本在R1、R2均独立重新运行：`completed=true`、无未接纳/不一致，每份至少一个接纳且一致路径，共32份。没有仅靠用例数或版本/哈希身份判定语义有效性。R2完整结果与审计见[r2-final-audit.json](../../.worktree/fpexc-20261112/evidence/r2-final-audit.json)、[r2-clause-results.json](../../.worktree/fpexc-20261112/r2-clause-results.json)。采集流程退出0只表示结果收齐，不表示五项向量性能验收通过。

## 建议与未验证范围

本轮保留独立候选，不并入集成、不覆盖既有二进制。R2输入整数sqrt有明确的最终瓶颈迁移证据，值得保留为后续单独候选；目前缺少VSQRT子集全路径完成及可比较的整项收益，不能据此推荐累计补丁直接用于批量。加减、乘除虽有数学与有限机器正确性证据，整项性能收益没有验收通过。

后续应分别看问题：VFUNARY1新瓶颈是VREC7的大位向量公式；RFW仍包含数值归约反馈的4次FP64 add；FVV的div查询仍有FP64 div和7次宽乘。宽浮点异常参考运算已经减少，继续只消除它们不能保证解决这些剩余公式。R2的VFUNARY0 dump没有FP算术，错误仍在flags汇合处，具体内部代价尚未定位。完整结构记录见[runs-r2-timeout-structure.json](../../.worktree/fpexc-20261112/evidence/runs-r2-timeout-structure.json)。本轮没有扩大到倒数近似表、转换数据流或新的Isla求解路由。

FMA、转换未改；全输入位型对穷举（除sqrt binary16单输入域）、整段架构状态的全域机械证明、全部浮点clause及硬件差分未做。数学推导、任意递推步UNSAT、固定输入Z3归约和真实IR检查各自限定范围；不以有限检查替代全域机械证明。旧FD fast测试的继承失败没有修复，也没有为通过而删预期或改标准行为。

release二进制为`.worktree/fpexc-bin-20261112/isarch-fpexc`，最终模型提交为0082b1bf，使用`ir-r2/rv64d.ir`；Rust保持R9，二进制本身不内嵌本轮新IR。全部目标均T32/default/path-merging、默认60秒SMT/7200秒外限，未加execution limit、workaround或提高预算。没有新目标完成，主队列确认数不变。

每5分钟`codex exec -s read-only -m gpt-6.1-terra`只读复核由独立父进程追加[monitor.log](../../.worktree/fpexc-20261112/monitor.log)。整项进程和流水线已结束，done.json已写，监控已确认自行退出；自有native进程为0。模型工作树干净，所有模型变更只作本地提交，未推remote、未更新父仓gitlink。未更改集成树/集成run目录/主队列。
