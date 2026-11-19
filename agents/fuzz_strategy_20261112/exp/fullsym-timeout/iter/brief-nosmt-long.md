# 无 SMT（`no_smt`）下前态全符号 LOAD、STORE 的串行长跑：能否在 2 小时内完成 DAG 生成

## 规则
本机直接运行，**不使用 scheduler**；每个重实验用 `flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock <命令>` 串行（本机还有其他任务争用）。`-T 32`。由小到大：先 2 分钟、10 分钟，看到有进展再 30 分钟、60 分钟，最终 120 分钟（外限比程序限时多 5 分钟收尾）；数据足够判断就提前终止。LOAD 先做，跑完（或明确卡死）后做 STORE。中文、先结论后例子汇报。单步 30 分钟无进展停下。遵守 `isla/agents/guides.md`（模型通用、无环境变量、有/无 Z3 共用判定、无任何数量上限）。不改 Sail 标准行为。

## 背景
无 SMT = 只关 Z3 求解，判定分层（结构判定先行；有限域枚举把符号值落到有限候选）。已合入 isarch（`c652949e`）：`no_smt` 开关、有限域枚举（缺省关闭，需显式开启，已无隐式上限）、`filter_model_exceptions`、`filter_match_failures`（缺省关闭，需开启）、`ordered_events` 缺省 false。历史：还原宽度 IR 在 no-SMT 下 30 秒冒烟 LOAD/STORE 有正常终态候选（SMT 查询 0），见 `result.md` 「有限域」章节（`raw/finite-domain-*`）。原 IR 在带 Z3 的 30 秒探针已越过 `translateAddr` 并进入 PMP 循环（见 `result.md`「translateAddr 调查」）。

## 任务
1. 工作树 `.worktree/isla-nosmt-long-20261119`（分支 `perf/nosmt-long-20261119`，基于 isarch `c652949e`），release 构建。命令、配置从上述章节取，记录在 `artifacts/commands.md`。
2. **原 IR**（首选）：全符号前态、完整 PMP、不对齐、全部条目，无 SMT，开启 filter_model_exceptions、filter_match_failures、有限域枚举。按档位推进。每档记录：根区域合并成功数/拒绝原因分布、已结束路径数、未完成路径数、是否出现 error/panic、峰值 RSS、墙钟、DAG 导出是否完整。
3. 失败/拒绝的处理：给出最小例子与类别（Isla 通用缺口 / 模型语义 / 本质需要求解器）。**本质需要求解器的情形要明确指出：无 SMT 能判定的结构极限在哪**，并给出有/无 Z3 共用逻辑下的分层处理建议（不要用 `if no_smt` 分叉）；通用缺口直接在 Isla 修复（提交一个修复一个提交）并复测。语义类 Sail 改动只放独立分支 `fix/sail-*`。
4. 若原 IR 无法完成，用还原宽度 IR（`fix/sail-revert-symbolic-patterns-20261118` 产物，见 `raw/sail-revert-20261118`）做**对照诊断**，注明它不是验收口径。
5. 完整 2 小时跑结束后做语义签收：导出的 DAG/样本用 `--check-samples`（可带 Z3 做校验，per-path `--timeout` ≥120 s），确认无错误、无未完成路径。
6. 进展追加到 `$D/result.md` 新章节「无 SMT 长跑」；最终汇报：LOAD/STORE 各自是否在 2 小时内完成完整 DAG；未完成则卡点、已提交修复、距离估计。不合入主线。
