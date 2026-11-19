# 延迟 Z3 作用域的语义签收：PMP=2 两份输入 judge，开启侧在大内存下重跑

## 目标（用户 2026-11-18 要求"做语义签收"）
延迟 Z3 作用域（isla 分支 `fix/fullsym-lazy-z3-scope-20261117`@96549e16，开关 `ISLA_REGION_LAZY_Z3_SCOPE=1`，需同时 defer）的提速（单轮耗时斜率降约 43%、2 分钟内首次完成 64 轮目标提交）还没有语义保证。上一轮（result.md「延迟 Z3 作用域 PMP=2 judge」）：关闭侧（defer 开、lazy 关）5 分钟档完成两输入判定且与历史模型结果逐字段一致；**开启侧在 judge 阶段触发 32 GiB scope OOM**（探索 231.7 秒、保留 1923 条路径、恢复 18.2 秒后进入判定，约 301.5 秒 OOM，采样 RSS 28 GiB），判定输出 0 行，成对语义门未完成。当时在 4090（物理内存 62.46 GiB）。现在改用**本机** `public-Super-Server`（物理内存 247 GiB），内存上限放大，目标是拿到开启侧的 judge 结果并签收：
- sample0（第 0 项 cfg=0x10，A=NA4）应未接纳；
- sample1（第 0 项 cfg=0x1b NAPOT 匹配、第 1 项 cfg=0x10 NA4）应接纳一次，guard_unique/post_unique 为真，147 个后态寄存器、前后内存、返回结果与 `raw/lazy-pmp2-judge-20261117/off-vs-historical-model.json` 的历史模型结果逐字段一致；
- 并与关闭侧结果一致。

## 第二次尝试（2026-11-18，Claude 依据第一次结果）
第一次（result.md「延迟作用域语义签收」）：本机 96 GiB，包装 310 秒到期时仍在探索（RSS 仅约 5.3 GiB，无 OOM，保留 2853 条路径，本机多任务争用 CPU，比 4090 上的 231.7 秒探索慢），没进入 judge。**这一次整进程观察窗口放宽到 15 分钟**：逐路径仍 `--timeout=30s`，包装 `timeout --signal=TERM --kill-after=5s 900s`，scheduler 外限 1000 秒（提交前写明）；其余不变（本机、96 GiB scope、只重跑开启侧一次、T32）。先检查本机当前 CPU 余量，若余量明显不足 32 核（有别的实验在占），等 scheduler 排队，不降 T。judge 阶段的内存归因/分批恢复方案已在第一次写好，不重复。

## 做法
沿用 result.md「延迟 Z3 作用域 PMP=2 judge」的任务定义：同冻结程序 `raw/lazy-z3-scope-20261117/inputs/isarch-lazy-scope`、完整 IR、`pmp2.toml`/`base-frozen.toml`、两份输入（`raw/lazy-pmp2-judge-20261117/` 里的实际输入副本）、defer 开、lazy=1、T32、逐路径 `--timeout=30s`、整进程观察窗口 5 分钟（外壳约 310 秒、scheduler 外限约 6 分钟，可按需放宽到 10 分钟）。**节点改本机** `nodes:["public-Super-Server"]`；内存上限用 **96 GiB** scope（写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`，把 `MemoryMax` 与 RSS 轮询上限同改为 96 GiB；`MemorySwapMax=0`；不使用 `MemoryOOMGroup`）；不指定 preston；不加 `--smt-timeout`；只重跑开启侧一次（关闭侧结果已有，不重跑）。提交前写明程序限时、包装限时与外限。

## 若仍 OOM 或判不出
1. 记录 OOM 前的 RSS 曲线（scope 采样）、阶段（探索/保存/恢复/判定）、`--memory-stats` 逻辑分账、已保留路径数；
2. 只读分析 judge 阶段内存（`isla-lib` 的 resident judge 与 `src/isarch/resident.rs`、`exec.rs` 约 2025–2046 保存 `ResidentPath`、`checkpoint(&mut solver)`）：恢复路径时每条路径各持一份带有延迟 guard AST 和缓冲断言的 solver/checkpoint？为什么开启侧比关闭侧占用更多（开启 1923 条路径 28 GiB 对关闭 1419 条 24 GiB，每路径约 +0.0 GiB？先算每条路径均摊内存）；
3. 给出最小通用降内存方案（例如：分批恢复并在判完两份输入后释放，或不对与输入无关的路径做完整恢复），只描述，不实施；等用户定。

## 规则
- 只读运行：不改源码、配置、模型，不提交 git，不 push；只新建/追加报告与原始数据。不用 workaround（不具体化前态、不关 PMP、不减条目）。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；一台机器只跑一次。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「延迟作用域语义签收」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/lazy-judge-signoff-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：96 GiB 仍 OOM（按上面第 2–3 步分析后停）、节点失联、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
