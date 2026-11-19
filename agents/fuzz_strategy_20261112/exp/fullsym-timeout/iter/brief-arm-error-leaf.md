# 区域里某条臂执行出错：不作废整个区域；无 SMT 保留为带守卫的叶子，有 SMT 出口证明死则丢

## 背景（用户 2026-11-18 要求，不接受"拒绝整个区域"）
区域里一条臂执行出错（例如 "No possible value for constructor"、其它执行臂错误），现在直接让整个区域作废，退回普通分叉（`region_merge.rs` 的 `execute_arm` 错误映射 :867、根错误归类 :682 等）。用户的要求：
- **无 SMT 模式**：不要丢，也不要拒绝区域——把出错的臂作为带完整守卫的"失败叶子"留进 DAG（标 uncertified），区域用其余臂继续合并；之后真正求解（judge／用 Z3）时再判断这条叶子是不是死的。
- **有 SMT 模式**：若这条臂被判定为死（在 defer 区域里就是出口处对"到达守卫成立"的义务检查得 UNSAT），**直接丢掉，不留残余**；只有出口检查 SAT（臂可达，错误是真的）或 Unknown 才拒绝区域/保留为真实错误路径。
（构造子缺载荷的特例已在分支 `perf/ctor-unpack-20261118`@a201c1c7 有 `defer_ctor_unpacks` 候选：它只处理 SymbolicCtor 缺载荷，且无 SMT 下要求守卫结构恒假，否则拒绝区域，5 分钟对照未过性能门；可参考其"到达守卫义务、撤销事件足迹、恢复周期计数"的实现与测试，但本任务要做**通用**的臂内执行错误处理，不限构造子。）

## 工作树
`.worktree/isla-arm-error-20261118`，分支 `perf/arm-error-leaf-20261118`（基于 isarch@fc7cc763）。只改此树。

## 步骤
1. **只读设计（先一页）**：现在臂错误如何传播（`execute_arm` 结果、`ExecError` 种类：哪些是"臂不可行/死"类，哪些是真正致命或需要上抛）；已有死臂机制（`commit_dead_transaction`、断言恒假死臂、乐观断言丢弃路径）如何复用；"失败叶子"在 DAG/路径缓存/samples 里如何表示（现有 `sail_exception`／模型异常终态、`certification=uncertified` 标记；参照 `src/isarch/exec.rs` 终态输出、`isla-lib/src/executor/path_cache/`），保证它带完整到达守卫、不被当成正常终态、不污染 judge 的接纳结果（judge 对它的处理：求解时若守卫 UNSAT 则忽略）。区分错误类别并给出白名单：仅"臂内执行错误"类进入此机制；致命/不变量违反仍 panic。
2. **实现（TDD）**：开关 `[execution_limits.path_merge] arm_error_leaf`（默认关；CLI `--arm-error-leaf`）。先写红测：合成小 IR（符号 if，一臂在不可行条件下触发执行错误），三种模式——普通 SMT 非 defer（行为不变）、defer＋有 SMT（出口 UNSAT→丢、SAT→拒绝区域保留真实错误）、无 SMT（保留叶子并标 uncertified，其余臂合并成功）；再实现。`cargo fmt`；区域 137／去重义务 18／共享历史／配置既有测试通过。**不得含 RISC-V/模型名/函数名/位置特判**；不放宽任何检查，Unknown 仍拒绝。
3. **对照（先小后大）**：无 SMT（`no_smt=true`，沿用 raw/ctor-unpack-20261118 的 5 分钟 LOAD/STORE 任务写法，本机）30 秒→2 分钟→5 分钟，开关关/开；另有 SMT 的 defer＋lazy 2 分钟（4090）。指标：`incompatible_state`（臂错误类）数、区域成功率、总/正常终态每分钟、失败叶子数及其来源位置（IR→Sail 行号）、RSS。对照口径与 ctor-unpack 报告同（LOAD off 总终态 340.95/分钟、正常 194.77/分钟；STORE off 337.03/196.28）。
4. **语义门**：数据好则 PMP=2 两输入 judge（开关开）逐字段比对，并核对失败叶子不影响接纳结果。
5. 报告：设计、数据、风险；不合入。

## 规则
- 只改本工作树；防御性编程不写 fallback；中文；不用环境变量；实验走 scheduler（本机/4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；预算由小到大；不过度测试。
- 报告追加到 iter/result.md 新章节「臂内执行错误叶子」，原始数据 raw/arm-error-leaf-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆（4090 仅 62.46 GiB）。

## 追加（用户 2026-11-18）：删除与保留的判断标准是"能不能确定"
- **不需要 Z3 就能确定这条臂是死的 → 直接删，不留残余、不标未认证**：例如到达守卫经 `structural_bool`（`isla-lib/src/smt/no_smt.rs:45–51`）/常量折叠可判定恒假、条件是具体布尔、断言是对单个具体值的恒假断言（类似 `assert(0)`／恒等式 `#x1 == #x2`）等。这是基于表达式本身的确定，不是推测。
- **无法在不用 Z3 的情况下确定 → 保留**：无 SMT 模式保留为带完整守卫的失败叶子（标 uncertified），区域用其余臂继续合并；有 SMT 模式留出口义务，出口 UNSAT 则删，SAT/Unknown 才拒绝区域。
- 实现时先走"可确定"判定（复用 `structural_bool`、常量折叠，不新写一套），再落到保留路径；报告里分别统计两类的数量与来源位置。

## 追加原则（用户 2026-11-18）：有 Z3 与无 Z3 共用一套逻辑
无 SMT 只是"把走 Z3 的判定断开"，不是另一套实现。判定走分层接口：先结构判定（常量折叠、`structural_bool`、具体值）→ 能确定则得出死/活；确定不了再交给 Z3（仅开启时），无 SMT 时该层返回 Unknown。对判定结果的后续处理（删除死臂、保留为带完整守卫的叶子、合并、认证标记）**只写一份**，两种模式差别只在判定层实现与认证标记（Z3 判出可认证，Unknown 标 uncertified）。禁止写成 `if no_smt {一套} else {另一套}`；`no_smt`/`skip_*` 判断只应出现在判定层与认证标记。已写入 isla/agents/guides.md。
