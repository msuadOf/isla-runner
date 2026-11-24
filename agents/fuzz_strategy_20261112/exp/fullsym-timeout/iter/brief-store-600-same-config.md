# 简报：STORE 600 秒同等配置重比

背景：合入前基线（Isla `42ded6f1`，见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md#store-基线`）与合入后复测（`0d6431cc`，见 `result-store-600-retest.md`）配置不同（基线用 `--solver-on-unknown dead`、64 GiB RSS 上限、`public-Super-Server`，复测用 `panic`、开了 B-retry 的十项部分提交开关、4090），不能直接比。

目标：在**同一台机器、同一配置**下，只换二进制，重跑 STORE 600 秒：
- 臂 1：基线二进制（`42ded6f1`；若没有现成二进制，在新工作树里用 `.worktree/unknown-taxonomy-artifacts/target-merge` 作为 `CARGO_TARGET_DIR` 构建 release，不改源码）。
- 臂 2：当前二进制（`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/isarch`，Isla `33d18fcc`）。
两臂都用基线那轮的命令行参数（照 result-within-clint.md 里的 STORE 基线一节与该目录的 `argv`，同一份 IR、`-T 64`、程序限时 600 秒、外限 660 秒）；其中 `--solver-on-unknown` 两臂都用 `panic` 与 `dead` 各跑一遍（共 4 次），以便把策略因素也分开。部分提交开关两臂都不开（基线没有这些开关；若当前二进制必须显式写才能关，就显式关）。

机器：4 次都钉同一台 `public-4090server`（经 scheduler 排队，不用 preston、不用本机——本机同时有别的任务在编译，会干扰计时），`-T 64`，顺序执行，不同时占用；每次 RSS 上限 64 GiB。若 4090 被占用就让 scheduler 排队，等到它空出。记录：600 秒内完成的翻译长根数（`translateAddrWithPBMT@13`）、各根完成时间、`MERGE_STATS` 尝试／成功／拒绝原因计数、峰值 RSS、有无 panic。

报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-same-config.md`，先结论后表。结论要回答：合入后在同等配置下是否变慢；若变慢，慢在哪（用日志里的区域计时对比）。

规则：中文；不编辑 STATUS.md；不 git 提交；不删 scheduler 队列引用的文件；输出放 /data1；在回合内等到结果。
