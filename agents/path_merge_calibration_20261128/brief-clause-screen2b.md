# 简报：clause 续筛收尾与报告（sol high，只读，2026-11-29）

## 背景

前一会话按 [brief-clause-screen2](brief-clause-screen2.md) 对剩余 clause 做 120 秒短档筛查，并对各类到限位置挑代表做 600 秒补测，已收齐 291／345 项，然后因模型侧内容过滤误报中断（不是任务本身的问题）。全部数据、清单、汇总脚本在 `/data1/baiyifan/tmp-codex/clause-screen2-20261129/`（`attempts.json`、`attempts.tsv`、`collect.py`、`make-report.py`、`audit.py`、各 `batch-*.json`、`cases/`）。

## 做法

1. 先读该目录和 scheduler 队列状态，弄清哪些 clause 已有结果、哪些仍在跑或未派发。不重跑已有结果的项。
2. 把剩余项按原简报的同一配置、同一限时交 scheduler 跑完（优先 `public-4090server`，不可用则本机；不指定 preston），等到结果。
3. 用已有 `collect.py`／`make-report.py` 汇总（必要时修脚本，脚本只在该数据目录）。
4. 汇报中的 clause 只写名字和 Sail 位置，不展开指令语义说明。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 并行任务 `join-2h13`、`seg-account14` 在用本机与 scheduler，不挤占内存。长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。删目录前确认 scheduler 队列未引用。临时文件放该数据目录或 `/tmp` 独立目录，禁止 `/var/tmp`。

## 汇报

`agents/path_merge_calibration_20261128/result-clause-screen2.md`，中文：先结论（345 项合计完成／到限／出错／无编码各多少；与主题 A 分段访存循环无关的问题按类列出，每类给代表 clause、Sail 位置、到限或出错时的在途函数、复现命令），再写 600 秒补测结果、配置、全表位置。
