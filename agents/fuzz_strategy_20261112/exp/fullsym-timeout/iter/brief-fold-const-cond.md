# 修通用缺口：分支条件的符号包装背后已是恒值时，按具体布尔处理（只取一臂）

## 背景
追问报告（result.md「构造子解包回退 → 追问：具体条件为何仍执行不可能臂」）确认：构造子解包回退的根因里，`exceptionType_to_str` pc13 的条件值是 `Val::Symbolic(v9832)`，其后台表达式 `#x000008d0 != #x000008d0` 在 `smt.rs:2691–2705` 已被化简成 false，但执行器拿到的仍是符号包装，Jump 在 defer／skip_branch_checks／no_smt 下把两个方向都当可行，于是执行不可能臂，最终在解包处失败并作废整个区域。真正的 `Val::Bool(false)` 一直只取一臂（`executor.rs:2343–2349`）。已有无查询工具 `structural_bool`（`isla-lib/src/smt/no_smt.rs:45–51`）能读符号背后的 AST 并取布尔恒值，Jump 路径没用。用户要求："发现死的就丢掉"，且这是通用缺口，不是函数特判。

## 工作树
`.worktree/isla-fold-const-20261118`，分支 `perf/fold-const-cond-20261118`（基于 isarch@fc7cc763）。只改此树。

## 做法
1. **实现（TDD）**：先写失败测试（合成小 IR／单元测试，参照 `region_merge_tests.rs`：符号包装背后恒假/恒真的条件，在 defer 区域、无 SMT 普通分叉、普通执行三种路径上都只取一臂；背后非恒值时行为不变；`structural_bool` 返回 None 时保持原语义）。再在共用 Jump 条件求值成功后、进入执行限制决策与值类别分派前（`executor.rs:2104` 之后），对 `Val::Symbolic(v)` 先尝试 `structural_bool(Var(v))`；`Some(b)` 时按 `Val::Bool(b)` 处理，复用现有单臂路径；`None` 保持原符号处理。只用这次已求得的 Sym，不重跑 IR 表达式；不查 SMT、不用模型见证或出口条件当证明。
2. **开关**：新增 `[execution_limits.path_merge] fold_constant_conditions`（bool，CLI `--fold-constant-conditions`），**先默认关闭**用于 A/B，数据好再提议改默认。旧位置不兼容报错的规则按新配置结构；不用环境变量。`cargo fmt`；区域 137／去重义务 18／共享历史／配置既有测试在新结构下通过。
3. **对照实验（先小后大）**：同二进制同输入同 T32，开关关/开：(a) 无 SMT（`[execution_limits.solver] no_smt=true`，沿用 raw/ctor-unpack-20261118 的 5 分钟 LOAD/STORE 任务写法，本机）30 秒→2 分钟→5 分钟；(b) 有 SMT 的 defer＋lazy 2 分钟（4090）。指标：被折叠的条件数、`incompatible_state` 数及其中构造子解包类占比、区域成功率、总/正常终态每分钟、真实查询线程秒、RSS；与 ctor-unpack 报告里同口径 5 分钟基线（LOAD off 总终态 340.95/分钟、正常 194.77/分钟，STORE off 337.03/196.28）对照。
4. **语义门**：若数据好，PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法，开关开）与已签收结果逐字段比对。数据不好则不做。
5. 报告：缺口是否被消除、剩余的构造子解包回退是什么、对照数据、是否建议改默认；不合入。

## 规则
- 只改本工作树；Isla 模型通用（不得含 RISC-V/模型名/函数名/位置特判）；防御性编程不写 fallback；中文；不用环境变量。
- 实验走 scheduler（本机/4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；预算由小到大；不过度测试。
- 报告追加到 iter/result.md 新章节「条件恒值折叠」，原始数据 raw/fold-const-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆（4090 仅 62.46 GiB）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加原则（用户 2026-11-18）：有 Z3 与无 Z3 共用一套逻辑
无 SMT 只是"把走 Z3 的判定断开"，不是另一套实现。判定走分层接口：先结构判定（常量折叠、`structural_bool`、具体值）→ 能确定则得出死/活；确定不了再交给 Z3（仅开启时），无 SMT 时该层返回 Unknown。对判定结果的后续处理（删除死臂、保留为带完整守卫的叶子、合并、认证标记）**只写一份**，两种模式差别只在判定层实现与认证标记（Z3 判出可认证，Unknown 标 uncertified）。禁止写成 `if no_smt {一套} else {另一套}`；`no_smt`/`skip_*` 判断只应出现在判定层与认证标记。已写入 isla/agents/guides.md。
