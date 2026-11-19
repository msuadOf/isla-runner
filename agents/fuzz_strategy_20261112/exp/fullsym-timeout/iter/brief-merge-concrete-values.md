# 区域合并时"两臂的存活值是不同的具体值（String／I64）"合不了：通用解决

## 背景（用户 2026-11-18 要求解决，不接受"表示不支持就拒绝"）
无 SMT＋构造子折叠修复前后，区域 `incompatible_state` 里"值合并"类叶子（result.md「构造子解包回退」表、raw/ctor-unpack-20261118/leaf-causes.json）：LOAD 开启侧 781 个叶子里 771 个是 `merge_states` 阶段（`exceptionType_to_str` pc64）`String` 对 `String`、`difference=concrete_required`；另有 `vmem_read_addr` pc222 等位置的 `I64` 对 `I64`（sort BV64）同样 `concrete_required`。用户的论点：区域内局部变量若后续用不到，忽略即可（出口活跃值分析已做）；后续要用，两臂都有该变量——所以问题不是"变量有没有"，而是**两臂各有一个不同的具体值（例如一条臂是字符串 "load-access-fault"，另一条是 "breakpoint"），而这些类型在现有表示里只能是具体值，无法写成 ite**。我们需要通用办法，而不是拒绝区域。

## 工作树
`.worktree/isla-merge-values-20261118`，分支 `perf/merge-concrete-values-20261118`（基于 isarch@fc7cc763，含配置新结构）。只改此树。

## 步骤
1. **只读取证**：列出所有 `concrete_required` 的位置、值类型（String / I64 / 其它）、两臂值例子，以及**这些值之后被谁消费**（沿 IR 追踪：只传给 print/调试原语？参与分支条件？做算术/下标？作为返回值写入事件/寄存器？）。给出分类与占比，附 IR 位置与 Sail 行号（`sail-riscv/model/...`）。看 `isla-lib/src/executor/region_merge.rs` 的 `merge_states`（约 :1111 起）、值合并函数及其对 String/I64 的拒绝处（`concrete_required` 的来源）。
2. **设计通用方案（先一页）**：候选——(a) 带守卫的候选值表示（`Val` 新变体或等价结构：`Alternatives[(guard, concrete_val)]`），合并时不报错；被只接受具体值的消费者使用时，在该处**按守卫分裂（fork）出具体值**（把合并"延后拆开"，正确性不变，只在真正需要具体值时付代价）；(b) 对只被诊断原语消费（如 print）且不影响任何后续状态的字符串，允许合并成不透明占位（需证明/判定消费者仅限诊断，无副作用），否则不得使用；(c) 具体 I64 用受限域枚举/符号位向量（仅当消费者全部可接受符号值）。按步骤 1 的占比选；**不得含 RISC-V/模型名/函数名/位置特判**，不得放宽正确性检查，不静默丢信息；不支持的消费者明确拒绝并计数。
3. **实现（TDD）**：新开关 `[execution_limits.path_merge] merge_concrete_values`（默认关；CLI `--merge-concrete-values`）；先写红测（两臂不同具体字符串/I64 后各种消费者：打印、比较分支、算术、返回），再实现；`cargo fmt`；区域 137／去重义务 18／共享历史／配置既有测试通过。
4. **对照（先小后大）**：无 SMT（`[execution_limits.solver] no_smt=true`，沿用 raw/ctor-unpack-20261118 5 分钟 LOAD/STORE 任务写法，本机）30 秒→2 分钟→5 分钟，开关关/开：值合并类叶子数、区域成功率、总/正常终态每分钟、RSS；分裂（fork）次数。若开启 `fold_constant_conditions` 的分支尚未合入，在你的树里**不要**依赖它，单独评估本改动。
5. 语义门：数据好则 PMP=2 两输入 judge（沿用 raw/owed-verify-20261118）逐字段比对。
6. 报告：消费者分类、方案、数据、风险；不合入。

## 规则
- 只改本工作树；防御性编程不写 fallback；中文；不用环境变量；实验走 scheduler（本机优先，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；预算由小到大；不过度测试。
- 报告追加到 iter/result.md 新章节「区域合并具体值」，原始数据 raw/merge-values-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。

## 追加（用户 2026-11-18）：方案已确认
用户同意方案 (a)：带守卫的候选值（合并时不报错，在真正需要具体值的消费者处按守卫分裂）；方案 (b)：若消费者仅为诊断打印且不影响任何后续状态，才允许合并成不透明占位。按步骤 1 的消费者分类选用，两者可并存。

## 追加原则（用户 2026-11-18）：有 Z3 与无 Z3 共用一套逻辑
无 SMT 只是"把走 Z3 的判定断开"，不是另一套实现。判定走分层接口：先结构判定（常量折叠、`structural_bool`、具体值）→ 能确定则得出死/活；确定不了再交给 Z3（仅开启时），无 SMT 时该层返回 Unknown。对判定结果的后续处理（删除死臂、保留为带完整守卫的叶子、合并、认证标记）**只写一份**，两种模式差别只在判定层实现与认证标记（Z3 判出可认证，Unknown 标 uncertified）。禁止写成 `if no_smt {一套} else {另一套}`；`no_smt`/`skip_*` 判断只应出现在判定层与认证标记。已写入 isla/agents/guides.md。
