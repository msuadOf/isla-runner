# 简报：评审“循环与跨段状态”能力定义与回归草稿，并补完跑通（Astra，2026-11-28）

**总时长上限 3 小时**（评审 ≤ 45 分钟，补完与运行 ≤ 2 小时 15 分钟）；到点按已完成部分写报告结束。

## 输入

- 能力定义：`agents/path_merge_calibration_20261128/loop-capability/capability.md`（Claude 草稿，R1–R10，第 4 节是建议新增的观测字段）。
- 回归草稿：同目录 `L1`–`L9` 的 `.sail`（及 `L1` 的 `.shape`）。格式沿用 `isla/test/path-merge/README.md`（TOML 元数据写在 Sail 注释里）。
- 背景：[宏观分析](analysis-macro-feasibility.md) 第 6–8 节；[增长诊断](result-segment-growth.md)；[合并条件选边结果](result-merge-cond-specialize.md)（单测能收回，真实 STORE 写根第二段仍沿用首段两层合并 RAM 版本，路径守卫 105,325 → 228,484 节点）。
- 用户的界定：用“循环展开”的视角——循环控制变量展开后消失，不合并（入口按值拆开）；循环里被写的数据展开后仍在，要合并；不必真的展开代码。循环分有限次与次数为无界符号量两类，后者只需识别并报告。

## 第一步：评审（只写报告，不改代码）

逐条回答，写进 `agents/path_merge_calibration_20261128/loop-capability/review-astra.md`：

1. **定义是否准确**：R1–R10 的表述是否和用户的界定一致；“循环控制变量”的判定（流入回边或退出分支的条件）是否可在 Isla 里做成与模型无关的规则；有无歧义。
2. **定义是否完整**：还缺哪些情形（例如：控制变量在循环内被改写、循环次数依赖前一轮写入的数据、两个循环共用一个控制变量、循环出口后控制变量仍被当作数据使用、`foreach` 与 `repeat`／`while` 的差别、函数递归形式的有限次循环）。缺的补成新的 R 条与新草稿。
3. **指标是否可测**：第 4 节五个新字段在现有 property 运行器和 Isla 诊断里能否观测；给出每个字段的具体取数位置（文件:行号）与定义；不可测的给替代指标。
4. **草稿与定义是否一一匹配**：每个 `L*` 是否真的检验其对应的 R 条；有无 Sail 语法或类型错误；`expected_outcomes` 是否正确（L4、L5、L7 留给你补全）；路径数期望是否正确。
5. 评审中发现的问题**直接改**草稿和 `capability.md`，在报告里列出改动清单（原文 → 新文、理由）。

## 第二步：补完并跑通

可以把补完与运行交给 gpt-6.2-sol 子代理执行（显式指定模型 gpt-6.2-sol、强度 high）；你负责给它写清楚任务并核对结果。

1. 从 isarch 最新提交开新工作树 `.worktree/isla-loop-capability-20261128`，分支 `perf/loop-capability-tests-20261128`。
2. 把评审后的草稿放进 `isla/test/path-merge/scenarios/`（编号组 L，若与运行器命名规则冲突就按规则改并在报告说明）。
3. 在运行器（`isla/test/path-merge/run_scenarios.py`）和 Isla 诊断输出里实现第 4 节确认可测的观测字段；**只加观测，不改合并行为**。观测需要 Isla 侧输出时，复用现有 `--merge-diagnostics`、`--dump-paths` 等通道，不加环境变量。
4. 运行 `make -C isla test-path-merge PATH_MERGE_FILTER='^L'` 和全矩阵 `make -C isla test-path-merge`（两种位宽）。现有能力不满足的 L 场景标 `xfail` 并写明缺的是哪条 R；不得为了通过而放宽期望。原有 88 个场景的结果须与基点一致。
5. 单测与运行器自测：`python3 -m unittest discover -s test/path-merge`（在 `isla/` 下），`cargo fmt`，相关 cargo 测试通过。

## 不许做

- 不实现入口拆分、条件收回等合并能力本身（下一步另派）；不改 Sail 模型；不加配置开关、环境变量或探索限制。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。私有分支可按功能提交，中文提交说明。
- 长任务交 scheduler（`remote-run` 技能），不留 `nohup`／`setsid`／`&` 进程；本回合内等到结果再结束。节点由 scheduler 选，不指定 preston。

## 汇报

`agents/path_merge_calibration_20261128/result-loop-capability.md`，中文，先结论后例子：评审结论与改动清单（链接 `review-astra.md`）、最终 R 条清单、每个 L 场景在 B64／B129 × 缺省／长跑 × off／recursive／flat 的状态表、xfail 对应的缺口、全矩阵与基点对照、提交号。
