# 查因 C：Sail 还原收尾、translateAddr/SATP 现状、translationMode 的 solver_unknown


## 共同背景
smt-long3（带 SMT，LOAD/STORE 各 -T 32，2 小时，isla `isarch@5af7617e`，还原版 IR，父仓 `a3ba3310`）未生成完整 DAG。报告在 `result.md` 章节"带 SMT 长跑第三轮（含错误叶认证优化）"（约 13762 行起），原始数据在 `.worktree/isla-smt-long3-20261121/artifacts/`（raw.log、progress.tsv、comparison.md、log-evidence.json、scenario.toml、load/、store/）。用户要求：**每一个现象都要查清"是什么原因"，不是只描述现象**。给出因果链和证据（日志行、IR/Sail 位置、小复现、计数），分清"已证实"和"推测"。本简报是**只做诊断**：除非明确写了可改，不改生产源码，不改默认配置，不为让数据好看而放宽限制（不具体化前态、不关 PMP/misaligned、不改 Sail 标准行为）。
## 规矩
中文；实验走 scheduler 或本机 `-T 32`、预算由小到大（30 秒/1–2 分钟起，够判断即停）；本机另有其他任务，不要碰别人的进程和文件；不留脱离会话的进程，长任务在本回合内等结果；不 push、不动 T2（fuzz*）；git 只在自己的 `.worktree/` 分支；报告写绝对路径 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节（写前重读、局部编辑），原始数据放 `raw/<名字>-20261121/`；汇报先结论后例子，白话。每个现象的结论格式：现象 → 直接原因 → 根因 → 证据 → 建议的修法（不实施）。

## 任务
### 1. Sail 符号写法还原（"P2 的 assert_* 与内外层重复"）是否完成？
现状（Claude 已核）：Sail 主线 `6dc62eaf` 已合入 `fix/sail-revert-symbolic-patterns-20261118` 的 P1（LOAD/STORE/LR/SC/AMO/STORE_FP 泛型写法）和部分 P2（向量加密 SEW 守卫）；段字段 `assert_nfields` 的还原因"负长度 panic"被 revert（`2edce019`）；`model/extensions/V/vext_control.sail` 仍有 13 个 `assert_*` 函数，全模型 104 处引用。用户说"sail revert symbol patterns：去除内外层重复的任务，未完成"。
- 先在 `brief-sail-revert-patterns.md`、`result.md` 章节"Sail 模型符号写法还原"/"…分支复验"、`codex-sail-revert*.log` 中找出"内外层重复"指的是什么（可能是：外层 execute 里的 `assert_*` 与被调函数内部/编码映射的守卫重复约束同一值；或复制展开的外层 match 与内层 vmem 分派重复）。找不到明确定义就**如实写"无记录"**，并按这个合理推断列出全部"内外层重复"实例（文件:行号、被重复约束的值、内外层各自的约束）。
- 逐个 `assert_*` 函数/调用点判定：已还原/应还原/确需保留（给 panic 或错误的复现证据，如 `assert_nfields` 的负长度）。**要点**：`assert_nfields` 的负长度 panic 说明当前 Isla 在 nf 取值域未被约束时无法处理——查清它的根因（哪个原语、哪行 IR、为什么编码映射给的域没传进来），判断是 Isla 缺口还是 Sail 写法要保留。
- 在独立 Sail 工作树 `.worktree/sail-revert-p2-20261121`（分支 `fix/sail-revert-p2-20261121`，基于子模块 `isarch@6dc62eaf`）完成**可还原的**P2 项（标准行为不变；每文件/每类一个提交），重生成 IR（按 `specs/ir-workflow.md`，输出放 `raw/sail-revert-p2-20261121/`，不覆盖现有 IR），对 V 扩展典型 clause（VVTYPE、VLE、VLSEG、一个宽化算术、一个掩码指令）用 isarch 默认配置与旧 IR 做 `--check-samples`/路径数对照。不合入，报告给 Claude。

## 用户追加要求（2026-11-20，覆盖上文相应部分；本任务上一轮因内容过滤误报中断，已有的 raw/longcause-c-2026* 产物可继续用）
1. Sail 还原符号写法必须**写完**：全部可还原的 P1/P2 在独立分支做完；确需保留的项给出失败证据与根因（尤其 `assert_nfields` 负长度 panic：查清是 Isla 缺口还是 Sail 写法要保留；若是 Isla 缺口，在独立 isla 分支修）。