# P-G 入口重放与执行线程复用

**步骤 2 已实现，LOAD 600 秒总性能验收未通过。** 入口实际重放的事件中位数从 8,054 降至 31，入口 CPU 从 144.85 ms 降至 13.78 ms。600 秒开启并行只成功完成 31 个根，关闭时为 46 个。CPU 为关闭时的 1.55 倍，高于 1.3 倍上限。P-G 缺省关闭。 [总验收](#总验收) · [简报](brief-pg-fix.md) · [历史审查](result-pg-overhead-review.md)

## 步骤 1

独立工作树从 Isla `isarch@d861e248` 创建，分支为 `perf/pg-overhead-20261124`。B 臂入口读取已翻译的旧绑定，跳过首次读取时的化简。绑定保留原有待化简标记，臂执行后的首次读取和新增定义继续走原规则。旧断言仍先化简再交给 Z3。对 AST 等价改写，节点的运算符类型只查一次，并使用 `Z3_is_app` 跳过数值类型检查。三个既有改写规则保留。计时和两个试验环境开关只在诊断源码副本中。 [候选补丁][patch] · [诊断补丁][instrument]

红测先用原实现运行，同一长定义链的原执行和重放各化简 196 次，逐条等价检查通过，计数断言失败。绿测为 196／4 次，四条断言的差异均为 UNSAT，且重放后新增的 `3 + 4` 定义在第一次取值时仍化简为 7。六项既有 AST 改写测试、有限域前缀与改绑回归均通过。区域臂测试组串行复跑为 25 通过、1 忽略。默认测试线程的一次组跑为 24 通过、1 失败、1 忽略，失败项 `region_arm_rejects_suspended_frame_before_clone` 依赖其他测试先初始化 SMT，未修改的 `d861e248` 单独运行此项也得到同一初始化错误。产品 `isarch` release 构建和格式检查通过。 [产品构建][build] · [红测][red] · [绿测][green] · [改写测试][rewrite-tests] · [有限域回归][finite-test] · [区域臂串行][arm-test] · [区域臂并行测试日志][arm-first] · [基线独立复现][arm-baseline]

### LOAD 120 秒

本机 `public-Super-Server` 前台顺序跑，`-T 64`，各轮均显式开启 `arms_as_tasks`，沿用冻结 RV64D IR、B-retry、默认 tactic 和 3,600 秒逐路径限时。每轮程序运行窗口 120 秒，外限 140 秒。Rust 1.93.1、官方 Z3 5.4.0。CPU 中位数使用完成配对的 B 臂，正文扣除同线程帮做的子臂。入口事件数包含非 SMT 事件，历史审查只按调度编号抽样。前三轮有一段与定向测试重编译重叠。各轮动态进入的前缀长度不同，对照另列相同事件数区间。诊断副本分别用 `PG_PROBE_RAW_ASSERTS=1` 跳过旧断言化简和 `PG_PROBE_ORIGINAL_BINDINGS=1` 恢复旧绑定化简。 [运行器][runner] · [汇总程序][summary] · [按事件数分组][bands]

| 版本或诊断变体 | 认领／配对完整臂 | 入口事件中位数 | Context／重放／正文 CPU 中位数（ms） | uptime 一分钟负载前／后 |
| --- | ---: | ---: | ---: | ---: |
| 历史审查 `33d18fcc` | 6,393／6,360 | 4,132（抽样） | 2.83／196.44／2.90 | 40.40／53.04 |
| `d861e248` 仅跳过旧绑定化简 | 4,192／4,155 | 5,270 | 3.40／239.66／3.73 | 36.29／40.61 |
| 保留候选，再省掉重复的运算符类型检查 | 7,111／7,071 | 8,054 | 2.79／144.85／4.54 | 42.74／46.61 |
| 诊断试验，再跳过旧断言化简 | 8,672／8,637 | 9,618 | 3.21／121.22／4.83 | 42.31／47.00 |
| 同版对照，保留较快的类型检查，恢复旧绑定化简 | 5,052／5,017 | 6,085 | 2.57／257.10／3.26 | 34.37／52.87 |

保留候选相对历史的入口中位数下降 26.3%，相对同版对照下降 43.7%。以 4,000–7,999 个事件的入口为例，同版对照与保留候选各有 2,085 个完成臂，中位数从 **249.20 ms 降到 87.12 ms**。各轮均收到 TERM 并在外限内退出，未见 panic 或栈溢出，各完成 31 个根，均未完成翻译根。120 秒的整进程 CPU 依运行顺序为 1,529.56、1,617.00、1,529.90、1,527.33 秒。 [仅跳过旧绑定][raw] · [保留候选][candidate] · [旧断言试验][assert] · [同版对照][matched]

仅跳过旧绑定化简时，短采样的 1,166 条栈中有 641 条经过 `rewrite::apply`，其中可见 `Z3_get_ast_kind` 经数值类型查询访问全局符号表。省掉这类查询后，诊断试验仍能采到大量 AST 引用计数和节点构造。保留候选继续按原方式化简旧断言，因为省略它也未跨过性能门槛，且提高了观察到的 B 正文 CPU 中位数。该做法保留了更小的行为变化范围。 [初次采样][profile-first] · [旧断言试验采样][profile-assert]

## 步骤 2

普通任务和领到全局名额的 B 臂共用固定执行线程。池在有空闲线程时优先选择缓存同一任务入口的线程，再按共享的冻结迹链深度选择。线程独占其 Context 和执行 Solver。同一任务内部，A 等待时仍能帮做没有额外名额的 B；帮忙使用独立 Context 和 Solver，一个等待期间可以复用，悬挂的父臂保留自己的状态。取消后，派发者等待已预留的执行名额释放。T1 走串行路径，T2 可以由父线程帮忙。 [线程池][pool] · [远端臂派发、等待与导入][arms]

每个执行 Solver 持有上一入口的迹段。恢复时沿稳定段和段内位置比较事件对象身份，回滚旧后缀的声明、改绑、枚举和有限域索引，再翻译新后缀。原生断言按最多 32 条登记作用域，分歧时弹出相应作用域，最多用已缓存的 AST 重装最后一块保留断言。每次恢复重设符号号和周期。B 在自己的事务中执行并导出本地后缀，A 使用原逻辑臂顺序重命名、导入。本轮保留步骤 1 的旧绑定读取规则，入口绑定的原始 AST 供后续增量翻译复用。编译时启用 `smtperf` 的路径沿用完整重放来保留现有性能图。 [求解器和作用域][replay] · [候选补丁][stage2-patch]

红测中，T2 兄弟臂的两个远端认领线程是不同的 OS 线程。长前缀夹具初次运行暴露了测试入口没有记录周期，改为现有的 `arm_entry_checkpoint` 后，验证两条不同断言、改绑、枚举和周期随兄弟入口恢复。修正后的夹具用旧重放入口时，三个后续入口各重放 263 条 SMT 事件，断言失败。新实现的两个交替兄弟后缀各重放 5 条 SMT 事件，重复入口为 0。区域臂定向组 26 通过、1 忽略，覆盖 T1／T2／T4、父线程帮忙、嵌套多层、取消和失败后唤醒、寄存器读取次序、延后义务及错误叶交付。 [线程红测][stage2-red-pool] · [长前缀夹具初次运行][stage2-red-replay] · [计数红测][stage2-red-replay-corrected] · [重放绿测][stage2-green-replay] · [区域臂回归][stage2-green-arms]

### LOAD 120 秒

同一台本机、冻结 RV64D IR、B-retry、T64，程序／外限为 120／140 秒。步骤 2 计数只包含实际访问的入口后缀。正文 CPU 继续扣除同线程帮做的子臂。上下文构造分摊到首次领取的线程，未计入短探针的入口重放 CPU。 [步骤 1][candidate] · [步骤 2 计时和原始记录][stage2-short]

| 项目 | 步骤 1 | 步骤 2 |
| --- | ---: | ---: |
| 认领／完整配对臂 | 7,111／7,071 | 13,832／13,787 |
| 实际重放事件中位数 | 8,054 | 31 |
| 入口重放 CPU 中位数（ms） | 144.85 | 13.78 |
| B 正文 CPU 中位数（ms） | 4.54 | 10.81 |
| 整进程 CPU 秒 | 1,617.00 | 1,447.43 |
| 成功根／翻译根 | 31／0 | 31／0 |
| RSS 峰值（GiB） | 3.40 | 22.66 |
| uptime 一分钟负载前／后 | 42.74／46.61 | 29.91／41.66 |

入口事件中位数减少约 260 倍，入口 CPU 减少约 10.5 倍。认领增加约 95%，正文中位数增加约 138%，所以简报用来比较重放次数的同认领量和同正文 CPU 条件未满足。四舍五入前的分位数和配对定义见原始结果。 [计时汇总][stage2-timing]

## 总验收

### LOAD 600 秒

在本机用同一个 release 产品二进制顺序运行关闭、开启各一轮。两组均为 T64 和冻结 RV64D／B-retry，程序窗口 600 秒、外限 620 秒、逐路径限时 3,600 秒。根统计在 600 秒日志边界按尝试号去重。CPU 使用进程退出时的用户态与内核态总和。两轮均收到 TERM，未观察到 panic 或栈溢出。 [关闭组][stage2-off] · [开启组][stage2-on] · [对照汇总][stage2-total]

| 项目 | 关闭 | 开启 |
| --- | ---: | ---: |
| 已启动／已结束／成功根 | 52／48／46 | 38／31／31 |
| `translateAddrWithPBMT@13` 成功根 | 7 | 0 |
| CPU 秒 | 4,246.96 | 6,578.43 |
| 峰值 RSS（GiB） | 8.62 | 41.90 |
| B 臂认领／导入／串行重跑 | 0／0／0 | 23,610／23,395／98 |
| 一分钟 uptime 负载前／后 | 40.63／30.46 | 30.46／33.79 |
| 采集窗口的一分钟负载中位数 | 30.12 | 34.47 |

开启后少完成 **15 个成功根**。把两个部分提交也计入，少结束 **17 个根**。开启组 CPU 是关闭组的 **1.549 倍**，超出 **1,057.39 CPU 秒**。开启组最后七个 `translateAddrWithPBMT@13` 根的进度快照均记录于该函数 PC 104 的区域准入，在窗口内未交付翻译结果。600 秒开启组记录的 23,604 个 B 正文起点也给出 **31** 个重放事件的中位数。 [翻译根末次快照][stage2-translation] · [汇总脚本][stage2-total-script]

开启组中段另用 17 Hz 采样 12 秒。2,083 条可见调用栈里，446 条有 `ArmReplay`，334 条有 `Z3_solver_push`，88 条有 `Z3_solver_pop`，1,376 条有 `Z3_simplify`。其中 333 条 push、88 条 pop 栈同时可见 `ArmReplay`。化简栈均未显示 `ArmReplay` 帧。作用域调整和其余化简是两处可继续定位的开销。 [采样记录][stage2-perf] · [采样计数][stage2-perf-counts]

### 功能回归

Sail 0.20.1 的 I1–I5 常规与强制并行各 15 项通过。强制配置设置 `arms_as_tasks=true` 和 `min_arm_instructions=0`。MRET 用冻结 IR、T32、默认 tactic、30 秒逐路径限时和 45 秒外限运行，`make solve-MRET` 退出 0，产出 2 条用例。Rust release 按 `RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 --workspace --release --lib --no-fail-fast` 验证。Isla 根库首轮 294 项通过，7 项缺工作树根目录的 `rv64d.ir`。补上指向同一冻结 IR 的本地软链接，只复跑这 7 项，全部通过，合计 301 项。Isla 执行器库 1,386 项通过、24 项忽略，唯一失败为已知 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。其他工作区库共 20 项通过。格式检查和产品 release 构建通过。 [Rust 首轮][stage2-rust] · [IR 夹具复跑][stage2-rust-rerun] · [构建][stage2-build] · [Sail 常规][sail] · [Sail 强制并行][sail-on] · [MRET][mret]

候选位于原独立工作树，未提交、未合并。

[patch]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1.patch
[build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-product-build.log
[instrument]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-diagnostic.patch
[red]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-red.log
[green]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-rewrite-checkpoint.log
[rewrite-tests]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-rewrite-tests.log
[finite-test]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-finite-replay.log
[arm-test]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-tests-serial.log
[arm-first]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-tests.log
[arm-baseline]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-baseline-isolated.log
[runner]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/run-probe.py
[summary]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/summarize-timing.py
[bands]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-event-bands.json
[raw]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-120/
[candidate]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-rewrite-120/
[assert]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-raw-asserts-120/
[matched]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-original-bindings-120/
[profile-first]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-120/perf-script.txt
[profile-assert]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-raw-asserts-120/perf-script.txt

[pool]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/arm_workers.rs
[arms]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/region_merge/parallel_arms.rs
[replay]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/smt/arm_replay.rs
[stage2-patch]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2.patch
[stage2-red-pool]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-red-pool.log
[stage2-red-replay]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-red-replay.log
[stage2-red-replay-corrected]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-red-replay-corrected.log
[stage2-green-replay]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-green-replay.log
[stage2-green-arms]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-green-arms.log
[stage2-short]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-120/
[stage2-timing]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-120/timing.json
[sail]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-sail.log
[sail-on]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-sail-forced.log
[mret]: ../../../../../.worktree/isla-pg-fix-20261124/output/log/MRET.log

[stage2-off]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-off-600/
[stage2-on]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-on-600/
[stage2-total]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-total.json
[stage2-total-script]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/summarize-step2-600.py
[stage2-translation]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-on-600/translation-inflight.json
[stage2-perf]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-on-600/perf-script.txt
[stage2-perf-counts]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step2-on-600/perf-counts.json

[stage2-rust]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-rust-release.log
[stage2-rust-rerun]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-rust-ir-rerun.log
[stage2-build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step2-product-build.log
