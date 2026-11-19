# 简报（astra）：往 path merge 场景测试架子里填场景用例

## 背景
用户要逐个审核 path merge 的场景与能力。架子已由 sol 搭好并合入 isla 子模块 `isarch`：`isla/test/path-merge/`（`README.md`、`run_scenarios.py`、`scenarios/*.sail`，场景 = 一个 Sail 文件，开头内嵌 TOML 元数据，可选同名 `.shape`），填充指南在 `agents/path_merge_scenarios_20261119/FILL_GUIDE.md`，结果与取舍在同目录 `result.md`。现有 8 个样例：A1、A3、B1、C1、C2、C3、D1、D2(TODO)。

## 任务
1. 先读：`FILL_GUIDE.md`、`result.md`、`isla/test/path-merge/README.md` 与 `run_scenarios.py`、全部现有场景、`isla/test/property/README-nested-merge.md` 与 `nested_merge_s1..s6`、`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/groupmerge-review.md`。
2. 工作树 `.worktree/isla-merge-fill-20261119`，分支 `test/merge-fill-20261119`，基于 isla 当前 `isarch` 头。只新增场景文件（及必要的 `.shape`、README 的场景索引），**不改 `isla-lib/src` 的实现**；运行器若有缺陷或缺少观测能力，写进报告，不要大改运行器（小的明显缺陷可修，单独提交）。
3. 填约 40–60 个**最简、单一变量**的场景，覆盖：
   - A 值种类：相同/不同具体整数、相同/不同具体字符串、符号、具体与符号混合、bool、同宽/不同宽位向量、struct、vector/list、option、union（相同 ctor 同负载、相同 ctor 不同负载、不同 ctor、同 ctor 负载宽度不同、同标签不同字符串）、枚举、Uninit/Init。
   - B 控制结构：单菱形、无 else、三路 match、两层嵌套、内层只在一臂、提前返回/不同出口、臂内调用函数（纯/写寄存器/读寄存器）、有界循环（两臂不同迭代数）、臂内断言失败或异常（错误叶子）。
   - C 状态与事件：两臂写不同寄存器、同寄存器不同值、读寄存器、读写内存（相同/不同地址、条件读）、事件次序、局部变量与 let。
   - D 汇合点分组：3/4/5 个片段的期望分组、顺序无关性（运行器不支持打乱到达顺序的，标 `todo` 并写明需要什么能力）。
4. **必须包含**审查报告 `groupmerge-review.md` 中的这些具体场景：(a) I64 三值 3、x(符号)、7 的非传递性（期望：语义要求明确，写清"应合成几条"的依据）；(b) union 的 P("a")、Q(())、P("c")；(c) 四个叶子在写字符串前读同一寄存器 R（读事件缺失风险；运行器能观测事件就测，不能就 `todo`）；(d) {b,c} 对 {c,d} 的外层对齐；(e) S1–S6 已有 property 用例不重复，在索引里引用即可。
5. 每个场景的元数据要写清：意图（一句话）、`expect` 路径数及其语义理由（必须合并/必须不合并）、`status`（ready/xfail+原因/todo+原因）。**期望值是语义要求（应该合并出什么），不是当前实现的输出**：先按语义写期望，再运行；与当前实现不符的标 `xfail` 并写原因，不要为了让测试绿而迁就实现。不假设任何分组算法。
6. 运行全部场景（本机 debug、`-T 2`、运行器自带的外限，不要长跑），B64 与 B129 都跑；用官方 Z3 5.4。最终提交前整体通过（PASS/XFAIL/TODO 汇总，入口退出 0）。
7. 交付审核材料：用运行器导出 Markdown，并整理成 `agents/path_merge_scenarios_20261119/review.md`：按能力分组，每个场景列"Sail 源码、意图、期望、当前结果（off/recursive/flat）、状态"，末尾给能力矩阵、当前失败/xfail 的归因 Top 5、以及需要用户拍板的语义问题（例如两臂写同一寄存器不同具体值应合成 ITE 还是保持分开）。语义有分歧的场景单独列出，写明你的倾向和理由，但标"待用户审核"。

## 规矩
中文；本机运行，不用 scheduler，不用 flock（本机另有长跑任务，不要碰其进程与文件）；git 只在工作树分支提交；不留后台进程；不准派二级子代理；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
