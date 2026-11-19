# 平铺合并第二轮：并入新配置结构、支持循环区域、签收、更长窗口对照

## 背景（用户 2026-11-18 要求"去做"）
第一轮（result.md「平铺队列合并（Angr 式）」）：flat 在 30 秒内正常终态 LOAD 222–233、STORE 156–226（递归 0–1），但原型**主动拒绝带回边（循环）的区域**，这是原型未实现，不是设计必需；用户明确指出这是代码问题。isarch 已合入配置统一迁移（旧字段不兼容报错）、无 SMT 开关、终态保存共享历史。

## 工作树
`.worktree/isla-flat-merge-20261118`，分支 `exp/flat-merge-20261118`（已提交 4ef44861，基于旧 fe2c9e08）。你可以在本树内执行 `git merge isarch` 并提交合并（不 push、不动别的分支）。

## 步骤
1. **并入新 isarch 并迁字段**：`git merge isarch`，解决冲突；本分支新增的 `merge_strategy`、`ordered_events`（原在 `[execution_limits]` 顶层）迁到 `[execution_limits.path_merge]`（字段名 `strategy`、`ordered_events`，CLI 名 `--merge-strategy`、`--ordered-events` 不变），旧位置报错，不留兼容。同步测试/文档。
2. **支持循环区域（通用）**：先只读查递归实现如何处理回边（`LoopWork`、`RegionOutput.continuation`、分段、按轮折叠，见 `region_merge.rs`、`ir/regions.rs`），写一页设计：平铺队列里循环头作为汇合点，每轮迭代的状态到达循环头时按"调用实例＋PC＋迭代序号"合并，继续下一轮，直到退出；与递归的"按轮折叠"等价目标。TDD（先写失败测试：定长循环、符号条件提前退出、循环体内 if、嵌套循环），再实现；不支持的形状（迭代数不定且无界）明确拒绝并计数，不静默。**不得出现模型/函数/位置特判。** 已有 recursive 路径行为不变。
3. **对照实验（先小后大）**：同输入、同 T32、同二进制，recursive vs flat（有序/无序各一），LOAD 与 STORE，PMP 64；30 秒→2 分钟→5 分钟，看数据够就停：区域结果分布（成功/回退原因，含"拒绝循环"应降为 0）、正常/总终态每分钟、真实查询数与线程秒、RSS 斜率、PMP 64 轮提交。指出终态数量是否被"普通分叉"路径抬高（区分合并成功路径与回退路径产出）。
4. **语义签收（有结论价值时）**：PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法）与已签收结果逐字段比对；两种事件模式都做。flat 的终态集合与递归的"语义等价"以 judge 接纳结果与前后态逐字段为准。
5. 报告：设计、支持/拒绝形状、数据、签收结论、风险、推荐；不合入 isarch（我来决定）。

## 规则
- 只改本工作树；Isla 模型通用；防御性编程不写 fallback；中文；不用环境变量；新开关放 `[execution_limits.path_merge]`。
- 实验走 scheduler（本机 `public-Super-Server` 或 4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务也在跑，由 scheduler 调度，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「平铺合并第二轮」，原始数据 raw/flat-merge2-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；设计要求改默认递归路径语义；RSS 撑爆（4090 仅 62.46 GiB）。
- 术语：fuzzing 语境写 corpus / corpus entry。
