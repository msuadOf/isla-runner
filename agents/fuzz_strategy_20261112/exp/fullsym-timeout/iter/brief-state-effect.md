# 续：LOAD 的下一个拒绝——`translateAddr@13` 的 `state_effect`，以及 `sail_zero_extend` 符号位宽错误（本机直接运行，不使用 scheduler）

规则同 `$D/brief-translateaddr-c.md`：本机直接运行；重实验用 `flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock <命令>`；-T 32；中文；单步 30 分钟无进展停下；Isla 通用、无环境变量、有/无 Z3 共用逻辑、无任何数量上限、配置在 `[execution_limits.path_merge]`；Sail 改动只放独立分支 `fix/sail-*`。**为减少无关上下文，不要通读 result.md 历史章节**，只读：本简报、上一轮材料 `.worktree/isla-translateaddr-20261119/artifacts/continuation-c/rejections.md`、`isla/agents/guides.md`、涉及源码。**cargo 构建注意**：`export Z=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb LD_LIBRARY_PATH=$Z/lib LIBRARY_PATH=$Z/lib CPATH=$Z/include RUST_MIN_STACK=67108864`，共享 `CARGO_TARGET_DIR=/data1/baiyifan/workplace/isla-runner/.worktree/target-isarch-check` 若链接到系统 libz3.so.4（`ldd` 检查），先 touch isla-lib/src/lib.rs 重链。

## 现状
isarch 已含：统一区域引擎、分组合并、过滤、有限域枚举、`bv_rewrite`（正在改缺省开启）、恒值分支裁剪/臂内错误叶子/具体值合并（缺省关闭）、以及 `2a8cfa62`（延后查询时剪去恒假分支，已合入，isarch `4b893284`）。上一轮（同配置、原 IR、全符号 LOAD、T32）：10 分钟根成功 79，已结束 67 次 `translateAddr@13` 尝试全部因 **`state_effect`** 拒绝；下游还出现 `sail_zero_extend` 符号位宽枚举错误；`bv_rewrite` 开启后 PMA 查询中位耗时 25.16→6.24 秒。

## 任务
1. 工作树 `.worktree/isla-state-effect-20261119`（分支 `perf/state-effect-20261119`，基于 isarch `4b893284`）。
2. `state_effect`：弄清拒绝的精确含义（根区域准入时发现被调函数传递地写了寄存器/内存等状态，而该区域要求无状态效应？）并写最小例子。已知旧候选 `exp/merge-all-candidates-20261118` 的提交 `f38c7843`（`defer_call_effect_checks`：已定义被调函数的传递状态效应检查延至指令实际到达处，直接效应仍先检查）与此直接相关，历史上让根进入更深阶段；主线有 `region_summary.rs::function_effect_summaries` 静态摘要但没有该通用开关。请评估并以通用方式移植（遵守 guides.md；配置字段放 `[execution_limits.path_merge]`，缺省策略按语义决定并写明；递归/平铺一致；不加模型/函数名特例），补不可达效应夹具与回归测试。
3. `sail_zero_extend` 符号位宽枚举错误：写最小例子，判定是否属于符号长度有限域枚举应覆盖的情形（`symbolic_length.rs` 与有限域枚举），通用修复或说明为何不属于。
4. 每步修复后在同配置复测 120 秒、5 分钟、10 分钟，记录根成功、拒绝分布变化、峰值 RSS、墙钟。每个修复一个提交；PMP=2 judge 语义签收（per-path `--timeout` ≥120 s）。进展追加 `$D/result.md`「translateAddr 调查」章节；汇报：当前首个拒绝、已提交修复与提交号、最新探针数据。不合入主线。
