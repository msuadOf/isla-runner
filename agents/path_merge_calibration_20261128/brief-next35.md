# 简报：正式验收、合并移植的变慢定位、交付前错误路径检查（2026-12-01）

三个任务共用本简报，每个任务只做启动指令指定的那一节。三节互不依赖。

## `formal-2h35`：T1 正式 2 小时验收（sol high，只读运行）

- **版本**：isarch `7c61e199`。已合入按片检查出口可行性、交付后续接分支复用出口片模型等改动。
- **输入**：冻结 SD `STORE / 0x0020b023`、冻结 LOAD `LOAD / 0x0000b103`。IR 与 TOML 沿用 [ok-branch34](result-ok-branch34.md) 的正式运行，命令行为 `-T 32 --path-merging --path-cache-only`。不加计时探针，只用现有诊断输出，避免探针本身拖慢运行。
- **限时**：程序限时 7200 秒，外限 7260 秒。两项可以同时跑；4090 空闲就分一项过去，不指定 preston。
- **进度判定**：复用 [ok-branch34](result-ok-branch34.md) 修正后的监督器 `output/ok-branch34-20261130/run-completed-checks.py`。片内步数、执行位置、已返回的原生查询都算进展。连续 1800 秒无进展才停。
- **要记录的**：
  - 各阶段时刻：四片到齐、义务认证、首片 Sat、交付、交付后各检查、程序结束；
  - 是否写出 DAG 清单、`completeness` 是否为 `complete`；
  - 错误、panic、未完成路径的最终汇总；
  - 峰值 RSS。
- **到限时**：给出在途的 Sail 函数与源码行，以及已经停留的时间。
- **报告**：`result-formal-2h35.md`，先写结论：SD、LOAD 是否在 2 小时内无错误、无 panic、无未完成路径地写出完整 DAG。

## `bisect36`：路径合并完备化第二批的冻结变慢定位（sol high）

- **背景**：私有分支 `perf/merge-recheck17b-20261129` 有 11 个功能提交，见 [result-merge-recheck17.md](result-merge-recheck17.md) 的"第二批移植"。路径合并矩阵逐格一致或按预期多合并，但冻结 SD/LOAD 在 600 秒内推进明显变慢。以 `n=4` 第 4 段访存返回时刻为例：SD 从 289.83 秒变成 450.36 秒，LOAD 从 291.93 秒变成 473.60 秒。峰值 RSS 下降 13.8% 和 19.0%。
- **要做的**：
  - 逐提交或二分定位，找出是哪几个提交造成推进变慢、为什么变慢：多了什么工作、在哪个站点（文件:行号）、次数和耗时各多少；
  - 每个配对用冻结 SD/LOAD，`-T 32`，同一机器同时启动，程序限时 600 秒；可以用 300 秒档先粗筛；
  - 对每个造成变慢的提交，给出不放弃其合并能力的修法候选。
- **约束**：不实施修复。不在本任务判断提交该不该合入，只给数据和候选，由 Claude 定夺。
- **工作树**：`.worktree/isla-bisect36-20261201`，基于 `perf/merge-recheck17b-20261129`，各提交另开 detached worktree。
- **报告**：`result-bisect36.md`。

## `arm-error37`：交付前 `vmem_pte.sail:143` 的错误路径检查（sol high，先诊断）

- **背景**：[ok-branch34](result-ok-branch34.md) 的 LOAD 补跑中，首片返回 Sat 之后、整组交付之前，同一处 `sys/vmem_pte.sail:143` 断言的 `purpose=arm_error` 错误路径检查依次返回 8 次，耗时分别约 3.63、2.38、79.47、65.40、4.26、118.85、222.79、148.12 秒，合计约 645 秒。
- **要回答的**：
  - 这 8 次检查在检查什么，即哪个臂、哪条断言；
  - 为什么在交付前要逐次查；
  - 公式有多大；
  - 能否像出口可行性那样按片拆分、复用已验真的出口模型或片信息、批量化，从而避免逐次原生查询；
  - 为什么后几次越来越慢。
- **做法**：
  - 先读日志：`output/ok-branch34-20261130/completed-checks-load/evidence/probe.log`，以及相关源码 `region_engine.rs` 的错误快照与 `deferred_assertions.rs`；
  - 必要时加探针重跑冻结 LOAD 到交付前（约 50 分钟）；
  - 给出 1–2 个修法候选，标出文件:行号、语义为什么不变、预计收益；
  - 不实施。
- **工作树**：`.worktree/isla-arm-error37-20261201`，基于 isarch `7c61e199`。
- **报告**：`result-arm-error37.md`。

## 通用规则

- 源码和构建一律用 git worktree，不复制源码；cargo target 放在 worktree 内。
- 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；只写本任务报告。不加开关、白名单、探索限制、环境变量。
- 报告写到 `agents/path_merge_calibration_20261128/` 下，中文，先写结论，再列证据位置。
- 长任务交 scheduler（持久队列），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。单步 30 分钟无进展就停下汇报；正式验收以监督器的进度判定为准。
