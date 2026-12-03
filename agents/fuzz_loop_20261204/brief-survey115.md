# 简报：调研协作者的 fuzz loop 设计与并行机制（fuzzsurvey115，gpt-5.6-terra high，只读，2026-12-04）

## 背景

本仓库的 T2 要在 Rust isarch 里跑通并扩大 CPU 差分 fuzz loop（Sail 模型符号 DAG → 变异 → testcase → 香山 emu 与 NEMU 差分）。协作者在 `/home/wenhao/data1/isla-runner` 有一套以 Python 做过程管理的实现。我们要它的**设计与经验**，不移植它的 Python 进程管理。

## 只读规则

- 只读 `/home/wenhao/data1/isla-runner`，不写、不运行其中任何程序，不改任何 git 配置。查 git 历史用 `git -c safe.directory=/home/wenhao/data1/isla-runner -C /home/wenhao/data1/isla-runner log ...`。
- 不运行 cargo／isarch／emu。产物只写本工作树 `codex-out/`。

## 线索

`agents/overview.md`、`agents/semantic_mutation_fuzzing/`、`agents/xiangshan_nutshell_fuzzing/`、`agents/multi_core_difftest/`、`agents/difftest_xiangshan_v/`、`tools/`、`difftest-xiangshan/`（`pipeline.py` 等）、`isla/src/isarch/`（若有 fuzz 目录）、根目录的 `DifuzzRTL_*.pdf`、`divefuzz.pdf`、`goldenfuzz.pdf`、`测试需要改进的问题`。以实际代码为准，文档只作线索。

## 要回答的问题（每条给 文件:行号 证据，区分“设计意图”“实现现状”“实测数据”）

1. 流程分阶段：准备与初始 corpus 来源；如何挑父样本（调度）；变异算子有哪些、作用在什么表示上；testcase 如何生成与编译；DUT 与参考模型怎么跑、几线程、单例耗时、超时处理；判定与分歧归类、去重；反馈量是什么；什么条件下新增 corpus entry。
2. 并行机制：进程／线程结构；corpus、覆盖、评分多久同步一次，同步批次还是异步；是否延迟批量更新、批大小多少；慢样本是否拖住整批；并行度上限与资源占用实测；与哪篇论文的做法对应（对照三篇 PDF，说明借鉴了什么、改了什么）。
3. 找 bug 的实绩：发现过哪些分歧／bug，靠什么配置发现，误报来源。
4. 除上述外值得借鉴的设计。

## 对照我们的实现（简要）

读主仓 `isla/src/isarch/fuzz/{campaign,corpus,feedback,mutator,difftest,options}.rs` 与 `difftest/`，列一张表：各阶段他们怎么做、我们现在怎么做、差距与建议（只提设计建议，指出会影响并行的地方）。

## 交付

`codex-out/result-fuzzsurvey115.md`，中文，先结论（并行机制是什么、最值得借鉴的 3–5 点），再分节。总时长上限 90 分钟。
