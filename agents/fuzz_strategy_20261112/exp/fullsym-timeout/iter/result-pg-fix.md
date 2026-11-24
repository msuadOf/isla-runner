# P-G 入口重放与执行线程复用

**续轮已同步 `231c36c3` 并完成自适应派发和缓存回收。LOAD 600 秒 CPU 两轮均达标，成功根数仍未达标。** 开启复跑完成 **43** 个成功根，关闭完成 **47** 个。CPU 为关闭的 **1.200 倍**。与步骤 2 的开启组相比，续轮开启复跑的 B 认领从 23,610 降到 47，峰值 RSS 从 41.90 GiB 降到 18.77 GiB。P-G 缺省关闭。 [续轮实现和验收](#续轮-a-与-b) · [简报](brief-pg-fix.md)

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


## 续轮 A 与 B

### 同步 Isla isarch

候选原来是 `d861e248` 上的未提交改动。先备份这些改动，再用 `git merge --ff-only isarch` 将分支快进到 `231c36c3`。重新应用补丁时三方合并无冲突，保留了上游在远端运行前检查有状态内存读回调的规则。快进没有创建提交。合并后区域臂组 26 通过、1 忽略。工作区 release 库测试中 Isla 根库 301 项通过，执行器库 1,387 项通过、24 项忽略，唯一失败为已知的 `i128_to_i64` 测试。 [合并前补丁][stage3-premerge] · [合并后区域臂][stage3-merge-arms] · [合并后整库][stage3-merge-rust]

### 按调用点自适应派发

调用点是函数和区域入口 PC。首次完成的 B 臂先在本地计一次正文 CPU，未取得样本时继续串行。后续用权重为 1/8 的指数移动平均更新正文、A 侧冻结派发、B 侧入口及清理、A 侧重命名与导入。记录 B 入口时计入冷启动 Context，测正文时扣除同线程帮做的子臂。首次派发以前使用 14 ms 入口及 1 ms 导入的先验。14 ms 取自步骤 2 的 13.78 ms 中位数，1 ms 用来在获得实测导入成本前保留余量。

`[execution_limits.path_merge.parallel].arm_cost_ratio_percent` 缺省为 **200**，预计正文 CPU 严格大于成本合计的 **2 倍**才尝试派发。已有 IR 指令数门槛先判定，两个门槛都设为 0 可强制尝试并行。每线程首次查找某站点时从共享表取引用，后续查询使用线程本地缓存。滑动统计用每站点原子值更新。门槛未通过时直接走原串行路径，省去入口快照和申请线程名额。

红测中，小臂四次都被认领。绿测中小臂四次均串行，大臂夹具在串行样本内加入 100 ms 的受控线程 CPU 工作，首次取样后其余三次均被认领，两个调用点每轮结果都逐项等于串行参照。两个原有强制并行夹具显式关掉新门槛，继续验证义务在 B 实际被导入时仍完整。定向组 27 通过、1 忽略。T32 的 30 秒预探针记录 12,332 次门槛转串行和 13 次认领。正式计时二进制省去逐次转串行日志，避免把日志锁引入热路径。 [红测][stage3-gate-red] · [绿测][stage3-gate-green] · [短探针][stage3-short] · [实现][stage3-cost]

### Context 与 Solver 的驻留内存

先用已同步的步骤 2 代码在本机顺序跑 45 秒 T32、T64，维持旧并行准入。只在诊断副本采样，每份 B 缓存首次完成与随后每 32 个臂时，统计冻结入口事件、原生断言及作用域，并遍历从断言、当前绑定和撤销记录可达的唯一表达式 AST。数据不包含原生求解器内部学习项，也不把函数声明或 sort 计入表达式节点。多份 Context 的 AST 各自计数。全进程 Z3 已分配字节估计使用现有 Z3 API。采样可能漏掉在首次完成前仍处于活动中的 Context，表中缓存数为已采到的下界。

| 45 秒探针 | 旧 T32 | 旧 T64 | 回收后 T64 |
| --- | ---: | ---: | ---: |
| 窗口末仍有样本的缓存数 | 41 | 57 | 38 |
| 每缓存断言中位数 | 141 | 200 | 195.5 |
| 每缓存 AST 节点中位数 | 6,620 | 14,390 | 14,220 |
| 窗口末断言总数 | 6,007 | 10,671 | 6,426 |
| 窗口末可达 AST 总数 | 297,639 | 658,223 | 377,631 |
| 窗口末 Z3 分配估计（GiB） | 8.63 | 14.93 | 9.08 |
| 进程峰值 RSS（GiB） | 9.46 | 16.73 | 15.06 |
| 观察到的缓存销毁 | 9 | 0 | 208 |
| 一分钟 uptime 负载前／后 | 28.33／33.07 | 33.07／34.68 | 21.13／20.32 |

线程预算翻倍时，样本中的峰值 RSS 增长 1.77 倍，窗口末缓存数增长 1.39 倍，可达 AST 总数增长 2.21 倍。T64 在时窗内推进到更长的入口，所以这一组数据无法把 RSS 对线程数的关系单独拟合为线性。T32 在 32 个物理执行线程采到 41 份活缓存，同一线程最多两份，来自挂起的父臂与独立帮忙求解器。曾测得 41.90 GiB 的旧 600 秒运行中没有逐 Context 样本，不能对该峰值逐字节分账。短窗的 Z3 分配量与 RSS 同量级，旧 T64 采样窗口中无 B 缓存销毁，显示应先释放已空闲的原生求解状态。 [旧 T32][stage3-memory-pre32] · [旧 T64][stage3-memory-pre64] · [统计程序][stage3-memory-summarizer]

池线程空闲 **1 秒**即销毁 B 的 Solver 和 Context，同一 Context 最多领取 **128** 个池任务。等待中临时帮忙的状态仍在该次等待结束时释放。回收以新建 Context 清除原生状态，在被回收后首次领取时完整恢复入口。带回收的 T64 内存探针显式关闭自适应门槛，用来观察回收本身。在同线程配到的 208 次销毁中，全进程 Z3 分配估计在销毁 Solver 与 Context 前后的下降中位数为 **191.7 MiB**。只看 Context 析构调用前后为 **75.4 MiB**。其他线程同期分配和释放会影响估计，因此这些数值不等于单个 Context 的精确字节数。 [回收实现][stage3-worker] · [回收探针][stage3-memory-bounded]

### 续轮 LOAD 600 秒

本机同一个产品二进制，先开启再关闭，各 T64／600 秒，程序／外限 600／620 秒。使用冻结 RV64D IR、B-retry、默认 tactic 和 3,600 秒逐路径限时。根数按 600 秒日志边界去重，CPU 使用整进程用户态与内核态之和。两组均在外限内收到 TERM 并退出，未见 panic 或栈溢出。续轮固定开工时同步的 `231c36c3`。测量进行期间，上游另加入了选择图、约束切片及相关有限域改动，本对照只适用于固定版本。 [开启首轮][stage3-on] · [关闭][stage3-off] · [首轮对照汇总][stage3-pair]

| 项目 | 关闭 | 开启首轮 | 开启复跑 |
| --- | ---: | ---: | ---: |
| 已结束／成功根 | 48／47 | 47／45 | 43／43 |
| `translateAddrWithPBMT@13` 成功根 | 7 | 7 | 7 |
| `translateDataAddr@6` 成功根 | 7 | 5 | 3 |
| `vmem_read_addr@149` 成功根 | 2 | 2 | 2 |
| CPU 秒 | 4,223.30 | 5,247.25 | 5,067.42 |
| 峰值 RSS（GiB） | 8.75 | 18.90 | 18.77 |
| B 臂认领／导入／串行重跑 | 0／0／0 | 47／44／3 | 47／44／3 |
| 一分钟 uptime 负载前／后 | 39.45／12.44 | 10.04／39.45 | 13.68／12.02 |
| 窗口的一分钟负载中位数 | 13.99 | 28.77 | 13.13 |

开启首轮和复跑 CPU 分别是关闭的 **1.242、1.200 倍**，低于上限 **243.04、422.87 CPU 秒**。成功根分别少 **2、4 个**，按全部已结束根则少 **1、5 个**。复跑与关闭组负载接近，仍未通过根数门槛。复跑同样在外限内收到 TERM 并退出，未见 panic 或栈溢出。 [开启复跑][stage3-repeat] · [复跑对照汇总][stage3-repeat-pair] · [汇总程序][stage3-load-summary]

两次差距都集中在 `translateDataAddr@6`。复跑末次快照显示，任务 277 在该根的 `finish_arrivals`，任务 274 在 `pmpRangeMatch@6` 汇合，任务 278 在执行 `translateDataAddr@21`。下一个可疑点是开启 P-G 后仍独立启用的根错误叶并行认证及地址根汇合成本。两次开启分别完成 12／10 批并行认证，复跑有 7 批各认证 443 个叶、每批分 13 组。认证会另建私有 Context，且不经过 B 臂的自适应门槛。现有数据定位了差距和额外工作，尚无法归因到认证本身。 [复跑根位置和认证批次][stage3-repeat-pair]


最终候选再次跑完整工作区 release 库测试。Isla 根库 301 项通过，执行器库 1,388 项通过、24 项忽略，唯一失败仍为约定的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。区域臂定向测试组为 27 项通过、1 项忽略。产品 release 构建与格式检查通过。 [最终整库][stage3-final-rust] · [产品构建][stage3-final-build] · [复现实参][stage3-load-runner] · [最终补丁][stage3-final-patch]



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

[stage3-premerge]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pre-stage3.patch
[stage3-merge-arms]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-merge-arms.log
[stage3-merge-rust]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-merge-rust.log
[stage3-gate-red]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-gate-red.log
[stage3-gate-green]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-gate-final-arms.log
[stage3-short]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-adaptive-on-30/
[stage3-worker]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/arm_workers.rs
[stage3-cost]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/arm_cost.rs
[stage3-memory-pre32]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-memory-pre-t32/memory-summary.json
[stage3-memory-pre64]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-memory-pre-t64/memory-summary.json
[stage3-memory-bounded]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-memory-bounded-t64/memory-summary.json
[stage3-memory-summarizer]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/summarize-stage3-memory.py

[stage3-on]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-load-on-600/
[stage3-off]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-load-off-600/
[stage3-pair]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-total.json
[stage3-load-runner]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/run-stage3-load.py
[stage3-load-summary]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/summarize-stage3-600.py
[stage3-final-patch]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-final.patch

[stage3-final-rust]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-final-rust.log
[stage3-final-build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-final-build.log

[stage3-repeat]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-load-on-repeat-600/
[stage3-repeat-pair]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/stage3-total-repeat.json

## Astra 审查后

### 根错误叶并行认证

按 [Astra 审查](result-pg-expected-model-review.md) 的建议，只调整根错误叶认证的门槛。六场在本机 `public-Super-Server`（128 个逻辑核）顺序运行，均用同一份候选 release（基于 `231c36c3` 加本报告的增量重放、调用点门槛和缓存回收）、冻结 RV64D IR 和 B-retry 配置，`LOAD -T 64`。正常开启组沿用 `min_error_leaves = 64`、`arm_cost_ratio_percent = 200`。串行认证组保留 B 并行，单独设 `[execution_limits.path_merge.parallel].min_error_leaves = 9223372036854775807`。两轮正常开启观测到的最大并行认证批次均远低于此值。 [运行器][astra-pg-load-run] · [反序复跑][astra-pg-repeat-run] · [候选补丁][stage3-final-patch]

每场程序窗口 600 秒，外限 620 秒。到限先记日志边界再发 TERM，按边界前的根结束事件去重。已结束根包含部分提交前缀，成功根取 `outcome = "success"`。CPU 为进程的用户态加内核态秒数，峰值 RSS 为进程的 `wait4` 统计。 [统计程序][astra-pg-load-summary] · [首轮原始统计][astra-pg-r1] · [反序复跑原始统计][astra-pg-r2]

| 轮次 | 设置 | 已结束／成功根 | `translateDataAddr@6` 成功根 | 并行认证批次 | B 认领 | CPU 秒 | 峰值 RSS（GiB） | uptime 一分钟负载 前 → 后 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 关闭 | 48／46 | 6 | 0 | 0 | 4,275.45 | 8.82 | 21.09 → 19.15 |
| 1 | 正常开启 | 48／46 | 6 | 13 | 40 | 5,129.19 | 20.64 | 19.15 → 18.37 |
| 1 | 开启，错误叶串行认证 | 48／47 | 7 | 0 | 52 | 4,369.72 | 15.68 | 17.86 → 15.93 |
| 2 | 开启，错误叶串行认证 | 47／47 | 7 | 0 | 40 | 4,302.61 | 12.06 | 15.33 → 11.85 |
| 2 | 正常开启 | 46／45 | 5 | 12 | 44 | 5,106.25 | 24.29 | 11.30 → 12.84 |
| 2 | 关闭 | 49／47 | 7 | 0 | 0 | 4,292.03 | 8.89 | 12.53 → 12.53 |

**正常开启两轮均通过 CPU 门槛，根数只在首轮持平。** 正常开启分别用关闭组的 1.200／1.190 倍 CPU，成功根差 0／−2 个，全部已结束根差 0／−3 个。串行认证组分别用 1.022／1.002 倍 CPU，成功根比关闭组多 1 个／持平。复跑关闭组另结束了 2 个部分提交前缀，所以按全部已结束根计，串行认证组仍少 2 个。 [六场配置与限时核对][astra-pg-matrix-check] · [首轮][astra-pg-r1] · [复跑][astra-pg-r2]

本机同时有其他任务。首轮各场后台 CPU 中位约 2.03–4.48 核，系统 I/O 全阻塞压力中位约 18.44%–22.22%，诊断副本初次构建与首轮正常开启部分重叠。第二轮反序执行，构建和原型已结束，后台 CPU 中位约 1.60–1.67 核，I/O 全阻塞压力中位约 9.96%–11.89%。两轮方向一致，具体根数仍随运行波动。矩阵保留每场完整的前后 `uptime`。 [首轮负载][astra-pg-r1] · [复跑负载][astra-pg-r2]

两轮关闭并行认证后仍有 52／40 次 B 认领，已完成的并行认证从 13／12 批降到 0。相对同轮正常开启，`translateDataAddr@6` 分别多完成 **1／2 个**，进程少用 **759.47／803.64 CPU 秒**，峰值 RSS 低 **4.96／12.23 GiB**。正常开启的每轮均有 7 批来自上游 `translateAddrWithPBMT@13`，每批 431–443 个错误叶。 [首轮][astra-pg-r1] · [复跑][astra-pg-r2] · [按任务配对的根阶段][astra-pg-phases]

反序复跑里，正常开启的任务 274、277 到 600 秒还没进入各自 `translateDataAddr@6` 的提交阶段。与串行认证组相比，它们进入该根正文晚了 **76／106 秒**，上游 `translateAddrWithPBMT@13` 的提交阶段多用了 **63／40 秒**。到限前的样本分别停在 `pmpAddrMatchType_encdec_backwards@9` 汇合和 `pmpCheck@80` 折叠出口前沿。提交阶段同时计入错误叶认证和其他交付工作，差值可以定位到上游阶段，无法单独作为认证耗时。 [按任务配对的根阶段][astra-pg-phases]

**错误叶并行认证会增加候选的整程 CPU 和峰值 RSS，关闭它对目标根的完成数有可重复的改善。** 旧复跑少 4 个目标根，这次隔离分别挽回 1 个和 2 个，证据不足以归因全部 4 个。旧日志中，缺失的 3 个任务到第 528–570 秒才进入目标根，另 1 个未进入。若继续定位，优先分开记录上游翻译根的正文、错误叶认证与其余提交时间，以及多个根之间的重叠。 [历史阶段][astra-pg-historical] · [按任务配对的根阶段][astra-pg-phases]

### Z3 入口搬运原型

从实际 LOAD 的任务 276 采到 `pmpCheck@83` 的 B 入口。它有 **3,712 个事件、13,538 个 Isla 表达式节点**（按事件累加）、10 个迹段、129 条原生断言、2,516 个绑定、9 个枚举和 5 个原生求解器作用域。采集用诊断版 `-T 32`，关闭调用点耗时门槛以尽早捕获。计时用独占线程，冻结源求解器，每次新建目标 Context，四种方法每轮轮换顺序，各测 **100 次**。Z3 为 5.4.0（`d6c9b4fbb`）。 [入口捕获][astra-pg-capture] · [原型源码][astra-pg-prototype] · [计时命令][astra-pg-translate-run]

| 方法 | 整段线程 CPU 中位数／P90（ms） | 搬运阶段中位数／P90（ms） | 恢复阶段中位数／P90（ms） |
| --- | ---: | ---: | ---: |
| 新 Context 用增量恢复循环重放完整入口 | 32.51／33.06 | — | 31.63／32.11 |
| `Z3_translate` 打包搬运断言，再恢复 Isla 绑定 | **11.07／11.49** | 0.43／0.45 | 9.83／10.16 |
| `Z3_solver_translate`，再恢复 Isla 绑定和作用域 | 273.04／283.39 | 200.74／207.34 | 71.28／75.26 |
| 预热到上一个检查点，再恢复后缀（2,953 个事件） | 26.65／27.01 | — | 26.65／27.01 |

前三行整段含目标 Context 创建、求解器及 Isla 状态恢复。热后缀只计恢复后缀，已预热的 759 个事件和 Context 创建在计时之外。采样结束于恢复完成，析构、B 正文和 A/B 协调均在窗外。原型把断言放进一个合取 AST，以一次 `Z3_translate` 搬运共享子表达式，目标端取出各条断言。搬运后登记目标 Context 中的枚举，避免恢复定义时重复声明。重放循环照常恢复绑定、有限域索引和回滚位置。逐条断言、符号绑定及回滚后再恢复的一致性检查在计时之外，结构不同的表达式由独立求解器检查两者不相等为不可满足，检查通过。 [逐次样本][astra-pg-translate-samples] · [分位数汇总][astra-pg-translate-summary] · [一致性检查日志][astra-pg-translate-log]

**`Z3_translate` 把这个冷入口的中位 CPU 降了 66%，约为重放的三分之一。** `Z3_solver_translate` 拷贝出来的 Solver 有 0 个原生作用域，源有 5 个。原型取出复制后的断言，并在目标重新登记 5 个作用域，因此表内含恢复增量回滚能力的代价。该冷入口上的收益适用于需要恢复大量入口事件的场景。产品此前的热入口中位只重放 31 个事件，本轮未测共享源 Context 的同步成本或 LOAD 整程收益。 [分位数汇总][astra-pg-translate-summary]

[astra-pg-load-run]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py
[astra-pg-repeat-run]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-second-round.sh
[astra-pg-load-summary]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/summarize-load.py
[astra-pg-matrix-check]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/check-load-matrix.py
[astra-pg-r1]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/matrix-r1.json
[astra-pg-r2]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/matrix-r2.json
[astra-pg-phases]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/compare-root-phases.json
[astra-pg-historical]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/historical-root-phases.json
[astra-pg-capture]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/entry-capture/exit.json
[astra-pg-prototype]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/translate-src/isla-lib/src/smt/pg_translation_probe.rs
[astra-pg-translate-run]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-translation.sh
[astra-pg-translate-samples]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/translate-samples.jsonl
[astra-pg-translate-summary]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/translation-summary.json
[astra-pg-translate-log]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/translate-run.log
