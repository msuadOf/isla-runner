# 审计并整改：有 Z3 与无 Z3 共用同一套逻辑（准则见 isla/agents/guides.md「有 Z3 与无 Z3 共用一套合并逻辑」）

## 背景（用户 2026-11-18 要求：先把 no_smt 相关的约 50 处分类，再整改）
无 SMT 模式应是"同一套逻辑里把走 Z3 的判定断开"，不是另一套实现。判定走分层接口：结构判定（常量折叠、`structural_bool`、具体值）→ 能确定得出死/活；确定不了再交给 Z3（仅开启时），无 SMT 时该层返回 Unknown。后续处理（删死臂、保留带完整守卫的叶子、合并、认证标记）只写一份；两种模式差别只在判定层实现与认证标记。禁止 `if no_smt {一套} else {另一套}` 式的主流程分叉。现状：`isla-lib/src/executor/region_merge.rs`、`isla-lib/src/config.rs`、`isla-lib/src/smt.rs`、`isla-lib/src/primop.rs`、`isla-lib/src/executor.rs`、`isla-lib/src/smt/no_smt.rs`、`src/isarch/{memory_model,encoding,exec}.rs`、`src/isarch_main.rs` 等有约 50 处 `no_smt()`／`branch_checks_skipped`／`skip_branch_checks`／`skip_bool_proofs`／`no_smt_keep_bool_proofs` 判断（用 `rg` 全量统计，含测试排除前后的数）。

## 工作树
`.worktree/isla-unify-20261118`，分支 `refactor/smt-nosmt-unify-20261118`（基于 isarch@fc7cc763）。只改此树。

## 步骤
1. **审计（先写进报告再改代码）**：逐处列表（文件:行号、所在函数、判断内容、分类）。分类：A 判定层（合理：决定"能不能确定/要不要问 Z3"）；B 认证标记（合理：产物标 uncertified）；C 配置/CLI 解析与默认值（合理）；D **主流程分叉**（违规：合并、区域、事件、终态处理里按模式走不同逻辑）；E 其它。对每处 D 给出整改方案：能否把分叉收敛到判定层（例如"问 Z3"这一步抽成判定函数，无 SMT 时返回 Unknown，调用方统一处理 Unknown）。
2. **整改（TDD，行为保持）**：只整改 D 类，抽取统一的分层判定接口（复用现有 `structural_bool`、`skip_*` 选项与 `dedup`/义务代码；先检索现有抽象，已有能表达的必须复用，不新创平行模式），让调用方统一处理 Yes/No/Unknown；认证标记集中在判定的返回里。先补**特征测试**固定现有行为（有 SMT 与无 SMT 各自的关键路径：分支可行性、区域出口检查、断言义务、布尔证明、必需查询被拒），再重构。`cargo fmt`；区域 137／去重义务 18／共享历史／配置既有测试通过。
3. **行为不变的验证**：默认小样本（ITYPE/0x00000013，沿用 raw/nosmt-2h-20261118/default-comparison.json 写法）与 isarch 基线逐字节一致；无 SMT LOAD 30 秒小跑（沿用 raw/nosmt-merge-newconfig-20261118 的任务写法）零真实 check、终态标 uncertified、区域结果分布与整改前同口径接近；有 SMT 的 defer＋lazy 2 分钟（4090，逐路径超时 ≥120 秒）PMP64 提交次数与整改前一致（LOAD 32）。若整改改变了任何行为，指出并说明原因。
4. **范围与冲突控制**：整改尽量机械、局部；其它 Codex 分支（`perf/fold-const-cond-20261118`、`perf/arm-error-leaf-20261118`、`perf/merge-concrete-values-20261118`）也在改 `executor.rs`/`region_merge.rs`，不要借机重排无关代码；不做 D 类以外的重构。
5. 报告：审计表（计数）、整改内容、验证结果、剩余的 D 类（为什么暂不整改）；不合入。

## 规则
- 只改本工作树；Isla 模型通用；防御性编程不写 fallback；中文；不用环境变量；不新创平行抽象（先检索复用）。
- 实验走 scheduler（本机/4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「有/无 Z3 逻辑统一」，原始数据 raw/unify-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；整改会改变任何默认行为（先报告）。
