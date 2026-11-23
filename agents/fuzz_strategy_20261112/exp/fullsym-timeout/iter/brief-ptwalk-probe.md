# 简报：pt_walk 上界修复后的 LOAD/STORE 分级探针（验证，不改源码）
背景：isla `isarch` 已合入有符号比较区间推理（`perf/ptwalk-bound-20261123`，父仓 `083b4b55`），`pt_walk` 不再越过五层。180 秒机制探针已验证 `@535` 祖先组数 0。现在要看对长根的真实影响。读 `result-ptwalk-bound.md`（本目录）和 `result-long-roots.md`、`result-pmp-loop.md` 取基线口径。
二进制：`.worktree/isla-ptwalk-bound-20261123/target/release/isarch`（与合入后 isarch 等价，仅少一处测试断言修复）。场景/IR/配置沿用该 worktree `artifacts-ptwalk-bound/candidate/` 的做法（scenario-B-retry.toml、rv64d.ir、run-diag.py、task/batch json），缓存写 `--path-cache-format bin`，输出放 `.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/`。全部 `-T 64`，节点钉 `public-Super-Server`，走 scheduler（daemon 已运行），每个新 id 的 RSS 限额写入 `scheduler/runtime/daemon/run/resource-limits.json`（临时文件+rename，合并已有条目；LOAD 64 GiB 起）。
分级（定位类实验，从小到大，数据够判断就提前停）：
1. LOAD 600 秒（外限 720），再 STORE 600 秒（外限 720），串行提交，不并行抢核。记录：完成根数、`root_outcomes`、长根数量与最长根墙钟、沿父链 `@535` 最大组数、在途区域峰值、RSS 峰值、线程 `active`、`PATH_ACCOUNT` 到限路径数，与基线（`.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122` 的 600 秒 LOAD 基线、STORE 300 秒基线、以及 2 小时整场 `.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD|STORE` 同时间点数据）对比。
2. 仅当 600 秒数据显示长根明显减少或完成速率没有衰减时，再把 LOAD 放宽到 30 分钟（程序限时 1800 秒，外限 1920，RSS 限额 100 GiB）；否则停止并说明。
3. 不要 2 小时整场。
规则：中文；不删文件；不算哈希；不留脱离进程；探针走 scheduler 本回合内等结果；不产生二级子代理；git 写操作由 Claude 做；30 分钟无进展停下。结果写 `result-ptwalk-probe.md`（先结论后例子，含与基线的对照表）。
