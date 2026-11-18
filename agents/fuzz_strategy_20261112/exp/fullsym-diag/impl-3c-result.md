# 第3c块：读取条件的指数复制已定位并修复，内存增长已修复，E-cfg双向验收通过；全符号仍未完成

**内存增长的直接原因已实测定位：合并两臂读取足迹时，反复复制共同前缀的布尔条件。** 第3b放行原先提前拒绝的区域后，旧记录结构把条件树越拼越大。当前修复复用SMT定义共享这些条件，不改变活跃性与状态合并规则。无抓栈的E-cfg LOAD已在153.245秒完整结束，19条路径、18次fork，峰值RSS约0.38GiB；旧582/582份corpus entry被新DAG接纳且具体语义字段一致，新67/67份代表通过新judge及第3a旧judge。按简报的有限样本双向判据，E-cfg验收通过；全符号LOAD／STORE各一次均在外限结束、未完成，不能宣称整体性能改善。

## 根因与证据

第3b二进制备份为指定工作树的`impl-3c-evidence/isarch-3b`。所有运行使用用户scope的`MemoryMax=24G / MemorySwapMax=0`，外层timeout至多295秒、TERM后5秒强杀；没有占用T1或走scheduler。原始E-cfg参数来自第3b的`after-ecfg/command.json`，T32、DAG-only、summary、qfaufbv、SMT5秒、原IR和原配置均保留。第一次复现还把内部timeout收紧为295秒；后续恢复原355秒，只收紧外层。没有改前态或增加模型约束。

- `reproduce-summary`在164.576秒结束，cgroup峰值准确触及24GiB，`memory.events`记录`oom=1 / oom_kill=1`。仅收集2条normal终态，末快照61次尝试、53次成功、2次拒绝、6次在途，普通fork为2。退出124属于本次scope/timeout链的返回；OOM依据是cgroup事件，不凭退出码判断。
- 使用gdb多次抓栈。首次手工抓栈因显式loader没有自动加载主程序符号，后续按`/proc/<pid>/maps`基址加载符号。`reproduce-summary/stack-deep.log`直接停在`Exp::clone → merge_states`原1162行的`Or(old_guard.clone(), guard.clone())`；其他样本也命中`AccessLog::clone`原1138行。
- `region-detail`在30、40、50、60秒均成功保存带符号的线程栈，配合每2秒cgroup及`/proc/<pid>/status`记录。忙碌执行线程复制/分配`Exp<Sym>`的Box节点；其余线程等待主控或周期统计。样本中不是Z3的求解调用，也不是普通fork数量增长。没有做全堆分配普查，因此不能给出各类对象的精确字节占比。
- 栈上的活跃推演包含`pt_walk@210 → @226 → @157`，再进入`pte_is_invalid@9 / @32 / @95 / @112`；另一个样本还有`pte_is_non_leaf@9 / @21`。栈内名称id通过同一IR的只读gdb符号表回读确认，见`after-ecfg/names-corrected.log`。这些名称只用于诊断文字，没有进入新增生产逻辑。

第3a的E-cfg摘要已记录：`pmaCheck@3`因仅一臂创建的`$3`被判活跃而直接拒绝9次，向外传播到`pt_walk@210 / @226`。第3b同步剪掉常量不可达的读取后，取消该拒绝，外层推演继续经过更多内嵌区域。第3c完整运行不再有这项missing_arm，且保留真正的union_payload与state_effect拒绝。

因此，**“旧拒绝解除，使较大外层尝试继续”是触发条件；具体增长源是既有读取条件记录的指数复制**，没有证据支持剪边制造CFG死循环。区域本身仍受原8192步与16层限制，但原条件树在很少的汇合后就能超出机器内存。这也说明只限制IR执行步数不能约束这种记录展开。

例如，一个外层区域先读取一次寄存器，之后连续汇合而没有新读取：

```text
G0 = 读取发生的条件
G1 = Or(G0, G0)
G2 = Or(G1, G1)
...
```

`Exp`的子节点使用Box，clone复制整棵树。合成IR里仅8次汇合，原实现实测已有511个节点，测试失败；修复后的同一测试通过小规模条件检查，并用SMT证明读取条件、返回关系和成功输入域与普通分叉一致。

## 修改与限定测试

只修改指定工作树的三个文件；基线是进入本轮时保存的第3b dirty原文件，HEAD仍为`31a36d2f10ca6a52d2e380640075f35ecadc91d5`。独立增量见[implementation.patch][patch]，不混第1、2、3a、3b或其他继承修改。

| 文件 | 修改 |
| --- | --- |
| `isla-lib/src/executor/region_merge.rs` | 两种读取记录模式的共同读取条件，都通过已有`solver.define_const(Or(...))`共享，只保存Var引用。每个共同读取在每次汇合只追加一个小定义，避免继承前缀按二叉树展开；记录规模随读取数×汇合次数增长，两者受既有推演步数预算限制 |
| `isla-lib/src/executor/tests/region_global_state_tests.rs` | 增加连续8次小菱形的资源回归，同时验证读取条件、返回关系与成功域 |
| `isla-lib/src/executor/tests/region_merge_tests.rs` | 修正F4内存测试：原IR入口写死true，却手工按符号g推演；改为IR与绑定都使用同一个g，避免常量剪边先删掉另一臂 |

SMT定义按已有事务协议提交和回滚，重放为表达式AST，不增加自由输入或限制输入域。没有放松活跃性，没有按模型名称拒绝区域，没有更改路径缓存schema或排除区域约束。新增定义共享给条件记录提供了通用规模约束，没有给普通符号执行增加截断。

| 检查 | 实测 |
| --- | --- |
| TDD红灯 | 新增测试1项失败，明确报8次汇合产生511个条件节点 |
| 区域测试首轮 | 86通过、8失败、5按原标记忽略；166.36秒。7项失败来自显式loader使子进程的`current_exe()`指向loader，另1项是上述F4测试构造冲突 |
| 子进程定向复验 | 使用原生测试程序及相同`LD_LIBRARY_PATH`，7项通过；F4仍准确失败，未抹去初始记录 |
| F4修正后 | F4和新增资源测试2/2通过，0.36秒；合计94项不同的相关测试已有通过证据，未为收尾重跑整组 |
| 格式与增量检查 | 执行`cargo fmt --all`，未保留继承文件的额外格式变化；独立补丁反向`git apply --check`通过 |
| release | `cargo build --release --bin isarch --features smt-thread-interrupt -j 8`，仅一次，成功，2分54秒。F4修正只影响测试，没有追加release构建 |

构建链接官方Z3的既有路径；运行使用前轮同一官方Z3与系统运行库。第一次误把该运行库环境给cargo时，cargo在启动阶段139退出、没有编译；随后编译与测试运行环境分离，完整日志保留。没有因此调整生产语义。

## E-cfg对照

| 指标 | 第3a历史 | 第3b历史 | 第3c无抓栈验收 |
| --- | ---: | ---: | ---: |
| 整步秒数 | 50.791 | 364.426 | 153.245 |
| 退出码 | 0 | 137 | 0 |
| manifest | complete | 无 | complete |
| 完整normal路径 | 20 | 未知；已收集2 | 19 |
| 普通fork | 19 | 2（末周期） | 18 |
| 区域尝试／成功／拒绝 | 347／322／25 | 61／54／2（末周期） | 734／701／33 |
| 在途 | 0 | 5 | 0 |
| incompatible_state | 15 | 0（未完成） | 0 |
| union_payload | 2 | 0（未完成） | 22 |
| state_effect | 8 | 2（未完成） | 11 |
| 峰值RSS | 未采样 | 保存的运行中HWM至少51.69GiB | 400068KiB，约0.382GiB |
| cgroup峰值 | 未采样 | 未限制 | 397348864字节，约0.370GiB |

RSS高水位与cgroup统计口径不同，分别报告，不把两者混为同一测量。第3c完整manifest中执行错误、执行超时、SMT超时、未完成、遗漏均为0。区域拒绝中的union_payload包含向外传播，不等于22个独立槽根因；直接槽摘要为`pt_walk@345/$13`的init_mismatch 7次，无missing_arm。

第3c没有相对第3a提速；内存异常已解除，但放行后的推演工作量增加。共享机load约110，不校正出独占性能或全量加速比。

另有一轮`after-ecfg`是带gdb抓栈的诊断运行：145.443秒、19条normal、manifest partial，含SMT超时传播和1次`BadRead(symbolic address falls in excluded memory region)`，不能签收。已关闭抓栈，用完全相同生产程序及模型配置重跑上述验收，才取得complete。抓栈暂停会影响5秒墙钟SMT预算；它与首轮异常有关是可能解释，不将所有异常都未经证明归给gdb。

## 双向语义与全符号

| 检查 | 结果 | 秒数 |
| --- | --- | ---: |
| 从完整新DAG导出 | 全部19路径完成，class_cap=1、path_cap=4，67份代表 | 262.546 |
| 旧corpus → 新DAG，Rust judge-only | 582/582接纳；全部具体语义字段相等，守卫及后态唯一 | 197.224 |
| 新代表 → 新judge | 67/67；每份只命中一条路径，guard_unique及post_unique均true | 158.849 |
| 新代表 → 第3a旧judge | 67/67；每份只命中一条路径，具体语义字段相等 | 139.362 |

旧582份输入命中新DAG的78个守卫类，8类各承载64份，70类各1份。导出的67类之外还有11个旧输入已命中的类；有限path_cap使导出不穷尽所有可达类，不能据67和78之差推断行为丢失。19条路径也不是完整输入域等价证明。

**原始ret_val显示有差异，完整返回值没有差异。** 首次逐字段脚本把ret_val符号显示也当作具体语义字段，因旧→新15份、新→旧4份的显示变化报false；原结果完整保存在semantic-summary-raw-text-comparison.json，没有覆盖。核对samples.rs确认：result来自materialized(&self.result,model,shared)，会按模型选择SymbolicCtor标签；ret_val直接调用self.result.to_string(shared)，不按该输入具体化。judge会绑定前态、证明活动守卫唯一，并验证具体返回和后态唯一。

例如旧sample0的ret_val写E_Load_Page_Fault；新DAG显示同时包含E_Load_Access_Fault与E_Load_Page_Fault的符号构造。judge用该样本前态具体化出的result仍严格为E_Load_Page_Fault，全部寄存器、内存与ISA状态也相等。最终汇总仍逐字段严格比较terminal、完整result、前后寄存器、前后内存、isa_state；x0沿用第2b的固定零约定。原显示字符串差异另外逐份保存，不删除，也不将返回值比较降为只检查最外层构造。

这次判据修订基于已核实的字段语义，既不修改生产程序，也不修改样本。机器可读结论见[semantic-summary.json][semantics]，全部三个检查通过；不外推全输入域形式等价。

E-cfg与双向judge通过后，才按原fullsym task/bench依次启动LOAD、STORE。每项T32、default、DAG-only、summary，不增加前态或编码约束。简报第1步要求每次外限≤300秒，第5步允许≤355秒，本轮采用较紧的295秒TERM＋5秒强杀；因此不能直接用历史355秒计数计算收益。LOAD已在296.937秒按外限结束，退出124，无manifest；末完整周期snapshot18，峰值RSS3795692KiB（约3.620GiB），cgroup峰值约3.624GiB，没有触及内存上限。STORE也在296.524秒外限结束，退出124，无manifest。两个payload均已退出，见[收尾核对][process-check]。

为减少355秒／295秒预算差异，另将第3a历史日志与第3c都取snapshot18（名义第285秒）。下面统计来自同一完整周期组，终态取该摘要行前已收集数量；各计数依次打印，仍不是原子截面。

| LOAD同周期观察 | 第3a snapshot18 | 第3c snapshot18 |
| --- | ---: | ---: |
| 区域尝试／成功／拒绝／在途 | 85637／70419／15167／51 | 29213／26849／2203／161 |
| 普通fork | 6795 | 689 |
| 该时已收集normal／模型异常 | 4190／198 | 405／90 |
| 直接missing_arm | 4617 | 0 |
| 直接init_mismatch | 238 | 64 |
| 直接concrete_required | 54 | 54 |
| 拒绝：incompatible_state（含传播） | 11818 | 81 |
| 拒绝：union_payload（含传播） | 238 | 216 |
| 拒绝：state_effect | 1257 | 269 |
| 拒绝：region_escaped | 1854 | 618 |
| 拒绝：step_budget | 0 | 1019 |

这份有限观察说明旧missing_arm热点没有在新运行已探索部分重现，**不能证明全输入域已消除该拒绝，也不能证明提速**。新运行推进到的终态更少，放行的大区域还引入更多步数预算拒绝；需要完成工作量或同输入子域的后续比较才可判断性能。第3a完整355秒末周期的5405／5459＝99.01%仍保持原适用范围，不把它转写成第3c收益。

[patch]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/implementation.patch

[semantics]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/semantic-summary.json

## 两次全符号最终观测

| 指标 | 第3c LOAD | 第3c STORE |
| --- | ---: | ---: |
| 整步耗时（秒） | 296.937 | 296.524 |
| 退出码 | 124 | 124 |
| manifest／完整性 | 无／未完成 | 无／未完成 |
| 峰值RSS（GiB） | 3.620 | 3.668 |
| cgroup峰值（GiB） | 3.624 | 3.673 |
| 末完整周期snapshot | 18 | 18 |
| 普通fork | 689 | 522 |
| 整份日志已收集normal／模型异常 | 405／90 | 355／48 |
| 区域尝试／成功／拒绝／在途 | 29213／26849／2203／161 | 24707／22764／1765／178 |
| 直接missing_arm | 0 | 0 |
| 直接init_mismatch | 64 | 52 |
| 直接concrete_required | 54 | 24 |
| 拒绝：region_escaped | 618 | 429 |
| 拒绝：step_budget | 1019 | 850 |
| 拒绝：state_effect | 269 | 204 |
| 拒绝：register_sequence | 0 | 63 |
| 拒绝：incompatible_state | 81 | 36 |
| 拒绝：union_payload | 216 | 183 |

两项均19组完整周期摘要加1组signal槽摘要；表中槽／fork／拒绝使用末周期组，终态按整份日志统计，因此不强行相减配平。STORE没有第3a同版同周期的槽诊断，不补造历史missing_arm数据。旧第2c STORE已发表统计仅作历史，不能与本次不同预算和推进范围强作加速比较。

观察范围内missing_arm为0，下一个槽热点是`pt_walk@345/$13`的init_mismatch和`satp_mode_width_forwards@11/return`的concrete_required。推演的步数预算拒绝已经明显增加；STORE另有register_sequence保护拒绝。这些保护没有被放宽。两项都没有完整DAG，完整路径数、未完成规模与全域覆盖仍未知。**不继续扩大预算，不把当前候选签成全符号性能通过。** 后续应针对放行后的大区域成本和步数拒绝做独立分析，现有数据不足以在本轮指定新的优化方案。

## 证据与交付边界

- [受测版本、环境与并发说明][provenance]；[所有运行处理后数据][runs]。
- [受保护复现的命令][reproduce-command]、[深栈][deep-stack]、[30–60秒多次栈目录入口][stack30]；同目录保留每次栈、RSS和cgroup事件。
- [无抓栈E-cfg验收命令][ecfg-command]、[manifest][ecfg-manifest]、[连续资源记录][ecfg-resources]。
- [完整语义汇总][semantics]、[原始字符串对照失败记录][raw-text]、[类覆盖说明][class-coverage]。
- [release日志][build]、[初红][red]、[首轮相关测试][tests]、[子进程复验][child-tests]、[F4修正后定向检查][f4-tests]、[本次增量审阅][review]。
- [LOAD同周期对照][aligned]；[全符号完整周期及终态汇总][fullsym-summary]。

本轮没有提交、推送或合并。未改模型、IR、T1或其他源码工作树；相对进入本轮时的全部已跟踪dirty增量，只有上述三个文件新增变化。[最终进程核对][process-check]确认本轮所有payload／recorder均退出，cgroup无残留成员；没有遗留脱离进程。没有单步30分钟无进展，没有延长单次预算。

[provenance]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/provenance.json
[runs]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/run-summary.json
[reproduce-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/reproduce-summary/command.json
[deep-stack]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/reproduce-summary/stack-deep.log
[stack30]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/region-detail/stack-30.log
[ecfg-command]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/after-ecfg-validation/command.json
[ecfg-manifest]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/after-ecfg-validation/cache/manifest.json
[ecfg-resources]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/after-ecfg-validation/resources.json
[raw-text]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/semantic-summary-raw-text-comparison.json
[class-coverage]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/class-coverage.json
[build]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/build-release.log
[red]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/tdd-red.log
[tests]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/tests-green.log
[child-tests]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/tests-child-rerun.log
[f4-tests]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/tests-f4-corrected.log
[review]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/review.md
[aligned]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/aligned-snapshot18.json
[fullsym-summary]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/fullsym-summary.json

[process-check]: ../../../../.worktree/isla-genmerge-20261114/impl-3c-evidence/final-process-check.json
