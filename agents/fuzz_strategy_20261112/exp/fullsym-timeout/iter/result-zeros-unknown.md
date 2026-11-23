# LOAD 七个长根在 `zeros@0` 被拒的原因

七个长根的长度推导都已得到 `Bounded([-9, 0, 9])`。结合本次调用前的 `level > 0`，真正执行到 `zeros` 时，长度只能是 **9 位**。枚举器保留了可能为负的保守上界，无法证明整组候选都是合法位宽，于是改做前缀可满足性查询。延后模式返回 Unknown，七根全部被拒。简报关于长度运算丢失有限域的假设不成立，按停止条件结束，没有提交产品修复。 [逐根观测](artifacts-zeros/observe-400/summary.json) · [一根的候选](artifacts-zeros/observe-400/raw.log#L121200) · [同一根的拒绝](artifacts-zeros/observe-400/raw.log#L121474)

## 从 Sail 到拒绝点

冻结模型 `2edce019` 的 `model/sys/vmem.sail` 第 294 行按模式给出初始层号 1、2、3、4。第 126–128 行只在层号为正时递归减一；第 136–140 行在叶页表项检查超页对齐。每层宽度 `ppn_size_bits` 在 Sv32 为 10，其余模式为 9。只有 `level > 0` 才比较 `ppn[low_bits - 1 .. 0]` 与等宽零位串，其中 `low_bits = ppn_size_bits * level`。乘数均为正，模型层号很小，乘法和后续整数转换在这里都不会溢出。观测上界中只有 9 满足这个调用条件。该推导只说明抵达调用时允许的值，整条 LOAD 路径的可满足性仍须单独认证。 [叶项检查](../../sail-riscv/model/sys/vmem.sail#L135) · [初始层号](../../sail-riscv/model/sys/vmem.sail#L294)

实际使用的 IR 来自基线命令的 `-A`。在 `pt_walk@269`，真臂进入对齐检查。`@317–324` 选择 9 或 10，`@336` 做乘法，`@343、350、357` 依次减一、减零、加一。中间结果多次在 `%i` 与 `%i64` 间转换。最终 `zz4165` 在 `@361` 传给 `zzzeros`，包装函数第 0 条指令对应 `prelude/prelude.sail:93:21–34`。 [冻结 IR 的分支](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56878) · [调用实参](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56970) · [包装函数](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L7707)

以 task 276、根 25 为例，枚举器在深度 16 看到符号 33693，有限域为 `Bounded([-9, 0, 9])`，`operand_bounds=false`。`zeros` 的范围检查没有证明定义落在自然数位宽内，`fork_symbolic_value` 无法采用这组保守候选，随后 `check_candidate_sat` 在延后作用域返回 Unknown。即便只检查候选，−9 也过不了自然数检查。直接丢掉非正候选会改变其他调用的语义，尤其是合法的 `zeros(0)`。若另开修复，所需的证明是用当前分支的带符号比较限制派生长度，并保留剩余路径的认证。 [宽度边界](isla-lib/src/executor/symbolic_length.rs#L539) · [候选接纳](isla-lib/src/executor/symbolic_length.rs#L650) · [回退和拒绝](isla-lib/src/executor/symbolic_length.rs#L734)

旧日志中，七根的 `merge_root_end.first_unknown` 都是 `translateAddrWithPBMT@89`，对应 `sys/vmem.sail:402` 的虚拟地址切片。该字段记录根内最早未判定的查询。`failure.at` 则指向实际导致这次拒绝的 `zeros@0`。本轮按 task 和根编号将候选与最终拒绝配对。 [旧根记录](../isla-fd-project-20261123/artifacts-fd-related/load-600/raw.log#L121483) · [旧汇总](../isla-fd-project-20261123/artifacts-fd-related/load-600/raw.log#L184768)

## 最小夹具与探针配置

夹具用同一模式条件选择每层宽度与层号，经乘法、减一、加一及整数转换后执行 `zeros`。基础用例在旧实现即可见证两个长度 10、18。加入一项无关的前缀约束后，保守候选仍为 10、18，要求延后模式不发强制查询的断言失败，实得 2 次，根拒绝 1 次。夹具能独立复现枚举器回退；真实长根另外含有负候选。复现入口为 `cargo test -p isla-lib --lib ptwalk_zeros_deferred_widths -- --test-threads=1 --nocapture`。 [夹具补丁](artifacts-zeros/minimal-repro.patch) · [无残余约束](artifacts-zeros/red.log) · [加入残余约束的红测](artifacts-zeros/red-domain.log#L53)

父仓 `189e935a` 的 Isla gitlink 为 `8f8a4371`，指定工作树分支为 `perf/zeros-unknown-20261123`。在该版本上临时记录枚举器已经算出的域、候选及边界状态，`cargo build --release --bin isarch` 通过。LOAD 复用基线 IR、B-retry 配置和 Z3，scheduler 节点为 `public-Super-Server`，`-T 64`，程序限时 400 秒、调度外限 480 秒、RSS 96 GiB；`--timeout 3600s` 是逐路径限时。96 GiB 按任务 ID 在锁内原子合并至 daemon 资源配置。本次只读数和 RSS，不采线程栈。由于命中停止条件，观测代码与红测保存在补丁中，工作树的受跟踪源码已恢复；未启动修复版五组回归或第二轮探针。 [观测补丁](artifacts-zeros/observe-domain.patch) · [构建](artifacts-zeros/build-observer.log) · [实际命令](artifacts-zeros/observe-400/argv.txt) · [调度参数](artifacts-zeros/observe-400/batch.json)

## 400 秒 LOAD 实测

| 项目 | 结果 |
| --- | --- |
| 所有根的 `root_outcomes` | success 83，rejected 11，separate 5 |
| 七个原始 `translateAddrWithPBMT@13` 长根 | 245.36–279.44 秒陆续结束，全部在深度 16 的 `pt_walk@269 → zeros@0` 被拒，成功汇合 0 |
| 其他运行超过 60 秒的根 | task 280 后续的根 91515 在 `pmpCheck@80` 耗时 66.06 秒，约第 392.86 秒成功汇合 |
| 根的 `first_unknown` 分布 | `translateAddrWithPBMT@89` 7 根，位于 `sys/vmem.sail:402`；`set_X@31` 2 根，位于 `core/regs.sail:294` |
| 11 个拒绝根的最终位置 | `zeros@0 / solver_unknown` 7，`set_X@31 / solver_unknown` 2，`vmem_read_addr@170 / union_payload` 2 |
| 已结束区域 | 400 秒窗内最后一个完整快照为 107,312，另有 94 个在途；停机期间的最后一份快照为 107,398 |
| RSS 峰值 | 81.78 GiB |
| 收尾 | 程序到限收到 TERM，409.48 秒回收。scheduler 在 409.78 秒确认任务结束，包装器退出码 0，任务组无遗留；未发布完整 LOAD DAG |

窗口按包装器采到的日志字节位置截取。七个原始根按各 task 的首次翻译根编号识别；后续成功的 PMP 根有独立编号。 [400 秒计数与逐根时间](artifacts-zeros/observe-400/window-400.json) · [成功的 PMP 根](artifacts-zeros/observe-400/raw.log#L244207) · [首次未判定与候选汇总](artifacts-zeros/observe-400/summary.json) · [RSS 策略](artifacts-zeros/observe-400/scheduler-resource-policy.json) · [进程回收](artifacts-zeros/observe-400/exit.json) · [调度终态](artifacts-zeros/observe-400/scheduler-result.json)

## 续轮　用当前臂的分支条件排除不可行长度

**修复后，400 秒内七个原始长根因 `zeros@0` 被拒的数量由 7 降为 0。** 七根均越过原对齐检查，到限时仍在 `pt_walk` 中，成功汇合 0 个。全局已结束根为 success 31、rejected 0、separate 0。没有已结束根报告新的首次未判定位置。峰值 RSS 为 55.43 GiB。 [最终 400 秒窗口](artifacts-zeros/final-400/window-400.json) · [逐根终态与首次未判定](artifacts-zeros/final-400/window-events.json) · [七根最后位置](artifacts-zeros/final-400/frontier.json)

### 守卫在哪里

对 task 276 的一次独立 LOAD 观测取得了目标位置的原始定义。帧的 `speculative_access.guard` 是 16 个到达条件的合取，最后一项为 `Var(s33648)`。求解器中有 16 个活动事务条件，最后一个也是 `Var(s33648)`。此时 `PathConditions::assertions()` 共提供 594 项，包括这 16 项。区域执行先为逻辑臂分配编号，再用 `start_transaction_with_guard` 登记分支条件，并把同一守卫交给帧。本探针同时开启 `defer_exit_check` 和 `lazy_z3_scope`，开臂时缓冲原生 Z3 条件，有限域直接从 `transaction_conditions` 读取当前臂。该项在此处的来源是活动事务守卫，无需再向公共路径写入一份断言。 [现场记录](artifacts-zeros/guard-400/prefix.txt) · [开臂](isla-lib/src/executor/region_merge.rs#L1368) · [探针配置](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/scenario-B-retry.toml#L292) · [事务登记与失效](isla-lib/src/smt/transaction.rs#L250) · [前缀遍历](isla-lib/src/smt/finite_domain/prefix_index.rs#L241)

守卫和长度共享 `s20431`，即三次递减并窄化后的层号。守卫计算 `s33648 = signed_gt(sign_extend(s20431), 0)`。宽度用另一串转换从 `s20431` 算出 `9 × level`。原实现能沿长度的原始定义将锚点 `s7379`（初始层号 2、3、4）投影为 −9、0、9，但在检查前缀时仅替换已经计算过的符号。`s33648` 及它单独使用的符号扩展没有出现在这张替换表里。活动守卫仍是符号量，所以旧投影保留了三个候选。现场探针取到记录后在 258.28 秒发出 TERM，scheduler 在 264.89 秒确认退出。 [共享层号与投影锚点](artifacts-zeros/guard-400/prefix.txt) · [调度终态](artifacts-zeros/guard-400/scheduler-result.json)

### 实现和语义校验

当原生化简使派生锚点不能直接代入目标、需要沿原始定义求值时，修正版也用已求出的中间值重算活动臂的大小比较。它沿操作数别名、符号／零扩展和位提取找到共享值，只在比较结构判假时排除候选。每个候选只用自己的替换表，回滚或切换兄弟臂沿用原有前缀及其失效规则。前缀仍有未认证条件时保留 `Bounded`。在没有无关复杂残余、且确实经守卫排除了候选时，现有联合枚举可以给剩余各值分别提供结构见证；只有见证齐全才返回 `Known`。 [投影实现](isla-lib/src/smt/finite_domain.rs#L460) · [候选排除与认证](isla-lib/src/smt/finite_domain.rs#L594)

同一对夹具在原版运行时均失败。恢复修正后，正臂得到 `Known([9])`，否定臂得到 `Known([-9, 0])`；引入一条无关的未认证约束，两臂对应返回 `Bounded([9])` 和 `Bounded([-9, 0])`。回滚后恢复入臂前的结果，正臂两种情形均得到 9 位零，返回 Unknown 的强制查询计数为 0。另一个夹具执行真实 IR 分支、`zeros` 和 `length`，用独立求解器核对四组输入及其返回值。保守单值在可达时已足以确定位宽，是否存在可达路径仍由原前缀认证。没有将保守域里的负候选送入原语执行，也没有引入长度或递归上限。 [两项基线红测](artifacts-zeros/direct-baseline-tests.log) · [区域 IR 夹具](isla-lib/src/executor/tests/ptwalk_bound_tests.rs#L156) · [两臂和残余前缀对照](isla-lib/src/executor/tests/ptwalk_bound_tests.rs#L247)

第一次尝试对与大小比较有关的多值上界直接做联合枚举。两个夹具通过，但同一 400 秒 LOAD 到限时七根都未结束，尚无目标 `zeros` 的消费记录；400 秒窗中 52,429 个区域已结束、31 个根成功。第五次 PMP 首折叠约在 287.82 秒。该方案只作对照，最终候选改为在单锚点投影中直接重算守卫。 [第一次尝试](artifacts-zeros/global-refinement.patch) · [400 秒窗口](artifacts-zeros/refined-400/window-400.json) · [调度终态](artifacts-zeros/refined-400/scheduler-result.json)

### 第二处拒绝与有守卫的多值枚举

只修正投影时，七个原始根都先在深度 16 得到 `Bounded([9])`，随后在深度 12 的同一 `pt_walk@269 → zeros@0` 得到 `Bounded([9, 18])` 并被拒。独立查询完整前缀的可满足性尚未完成，两种合法宽度都必须保留。这次实测触发了简报中第二种处理方式。 [七根的两次观测](artifacts-zeros/direct-400/root-widths.json) · [逐根拒绝深度](artifacts-zeros/direct-400/summary.json)

修正版让延后区域里可合并的 `zeros/ones` 消费者复用现有指令级事务。对 `Bounded` 的每个候选仍逐项检查自然数及表示范围；有任何候选越界，整组都不能走这条分支。选择一个值时建立 `len == v` 与 `len != v` 两个互补守卫，保留原前缀；继续在余下的候选中选择，单值余项也受此前所有守卫约束。已有精确化检查在延后模式遇到多值上界时直接交还符号值，省去一次必然返回 Unknown 的模型查询。普通执行保留原有的查询和边界检查。 [枚举准入](isla-lib/src/executor/symbolic_length.rs#L539) · [互补守卫](isla-lib/src/executor/symbolic_length.rs#L689) · [延后模式的唯一值检查](isla-lib/src/primop.rs#L1402)

这里的风险是把上界中的每一项当作可达，或者把负数、不可表示的位宽交给原语。夹具覆盖两层和三层递减；两层场景中，正臂要执行 9 位和 18 位两种宽度。逐模式用独立求解器检查返回值，再给未选 Sv48 的模式追加互相冲突的前缀约束，确认该模式不再产生可行结果。只修投影的版本在双值场景仍有强制查询，补上守卫枚举后计数为零。最终代码也对不同锚点给出的延后上界取交集，避免较短的上界改变排序时重新引入已排除值。 [双值红测](artifacts-zeros/multi-red.log) · [输入与出口的逐项核对](isla-lib/src/executor/tests/ptwalk_bound_tests.rs#L156) · [多锚点上界](isla-lib/src/smt/finite_domain.rs#L389)

在最后的无临时日志 release 前，带位宽观测的同配置 LOAD 中，七根逐一记录到 `Bounded([9])`、`Bounded([9,18])` 以及拆分后的 `Bounded([9])`、`Bounded([18])`。例如对两个候选，第二臂继承原上界和 `len != 9`，两者合起来蕴含 `len == 18`。400 秒内，七根均仍在途，最后完整快照的最深活动位置为 `pt_walk@502` 或 `@412`。这些是执行前沿，尚未产生新的根终态或已确认的拒绝位置。 [逐根四次观测](artifacts-zeros/multi-400/root-widths.json) · [快照前沿](artifacts-zeros/multi-400/frontier.json) · [调度终态](artifacts-zeros/multi-400/scheduler-result.json)

最终源码的两项定向测试全部通过。使用 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1 --nocapture`，五组回归 `finite_domain`、`region`、`loop`、`merge_diagnostics`、`ptwalk_bound` 分别通过 33、327、54、8、5 项；`region` 原有 22 项忽略，`loop` 原有 1 项忽略。`cargo fmt --all -- --check`、`git diff --check` 及 `cargo build --release --bin isarch` 通过。 [定向夹具](artifacts-zeros/verified-ptwalk_zeros.log) · [有限域](artifacts-zeros/verified-finite_domain.log) · [区域](artifacts-zeros/verified-region.log) · [循环](artifacts-zeros/verified-loop.log) · [合并诊断](artifacts-zeros/verified-merge_diagnostics.log) · [页表上界](artifacts-zeros/verified-ptwalk_bound.log) · [release](artifacts-zeros/verified-release.log)

### 最终 release 的 400 秒对照

同一节点 `public-Super-Server`、冻结 IR、B-retry、`-T 64`，各项程序限时 400 秒、外限 480 秒、RSS 限额 96 GiB。计数按 400 秒前的日志位置截窗，已结束区域取窗口内最后完整快照。最终一行运行的是本工作树去掉临时位宽观测后的 release。

| LOAD 版本 | 全部根 success / rejected / separate | 七个原始翻译长根 | 已结束区域 | 峰值 RSS |
| --- | ---: | --- | ---: | ---: |
| [原版加观测](artifacts-zeros/observe-400/window-400.json) | 83 / 11 / 5 | 7 个在深度 16 被拒 | 107,312 | 81.78 GiB |
| [仅修原始定义上的守卫投影](artifacts-zeros/direct-400/window-400.json) | 66 / 11 / 5 | 7 个在深度 12 的双值调用被拒 | 91,284 | 73.64 GiB |
| [增加双值守卫枚举，带观测](artifacts-zeros/multi-400/window-400.json) | 31 / 0 / 0 | 7 个均在途 | 52,919 | 55.44 GiB |
| [最终 release](artifacts-zeros/final-400/window-400.json) | **31 / 0 / 0** | **7 个均在途** | **52,919** | **55.43 GiB** |

最终窗内快照 25 另有 105 个活动区域。七个原始根的最深活动区域，5 个在 `pt_walk@502`、2 个在 `pt_walk@516`，均处于 `finish_arrivals`。两个 PC 对应 `sys/vmem.sail:157` 拼接最终页号时的 PPN 和 VPN 切片。已结束根的 `first_unknown` 分布为空，尚无新的已确认拒绝位置。原版拒绝长根后另起后继根重做，因此表中的总成功根数不能用于推断负载整体加速。本窗口未验证长根最终汇合或完整 LOAD DAG。 [逐根前沿](artifacts-zeros/final-400/frontier.json) · [冻结 IR 的 PPN 切片](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L57111) · [VPN 切片](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L57125) · [窗内根事件](artifacts-zeros/final-400/window-events.json)

最终 isarch 在程序到限后收到 TERM，407.38 秒回收；scheduler 在 407.65 秒确认包装器退出码 0，任务组无遗留。源码保留在 `perf/zeros-unknown-20261123` 工作树，Git 提交和合并按简报留给 Claude。 [实际命令](artifacts-zeros/final-400/argv.txt) · [资源策略](artifacts-zeros/final-400/scheduler-resource-policy.json) · [退出记录](artifacts-zeros/final-400/exit.json) · [调度终态](artifacts-zeros/final-400/scheduler-result.json)
