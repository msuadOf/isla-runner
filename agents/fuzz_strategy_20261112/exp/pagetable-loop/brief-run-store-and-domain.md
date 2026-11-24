# 任务：补跑 STORE 四臂（新二进制）+ 核对共同输入域是否过窄

背景：合并首轮（见 `result-merged-run.md`、`status.md`）里 STORE 只完整跑完 B0，B1 被预算取消、B2/T 未启动。共同输入域让大部分守卫类“域内为空”（LOAD 55/64、STORE 47/64），而这个域来自旧的三段 PMA 冻结平台，怀疑过窄。`fuzz/main` 此后合入了 isarch 主线（`b73f8539`），二进制 `.worktree/target-fuzz-witness-20261119/release/isarch` 已是新版，**不要重建**。

## 排期（总时限 4 小时；节点只放 4090 与 preston）
节点现状：4090 正被 T1 的另一个 controller 独占（`nodes-load2h.conf`，session 活跃），不是陈旧锁，**不要去抢、不要杀远端进程、不要改 scheduler**。队列项**不要钉节点**，用会话 `t2`（sessions.toml 已映射到 4090 与 preston），4090 空出来会自动用上，现在会落在 preston。daemon 已由我重启并就绪（PID 见 `sched_ctl.py status`）；若它再崩，按 `--continue-on-timeout --continue-on-error` 重启**一次**并记录，不改 scheduler 代码。

阶段 A（先做，约 1.5 小时）：STORE 四臂，全部用新二进制，同一随机初值 314159，预算 200，程序限时 1200 秒/外限 1260 秒，`-T 32`，B0/B1/B2/T 各一项，复用 `raw/merged-run/` 里已有的 STORE corpus（`inputs/corpus-store.jsonl`，12 个 corpus entry）与已准备好的初始硬件观察缓存（`prepare-store` 的产物；观察缓存与二进制无关，条件是协议/平台/组件/输入/观察超时，不要重做）。任务定义以 `raw/merged-run/make_loop_tasks.py`、`tasks/fuzz-merged-store-{b0,b1,b2,t}-1200s-20261119/`、`queues/arms-store-1200s.json` 为模板，改动：①二进制换成新版；②任何 `execution_limits` TOML 里表头 `[execution_limits.merge_enumeration]` 必须改为 `[execution_limits.path_merge.enumeration]`（旧表头已被删除，会报错）；③`--fuzz-output` 等路径必须绝对路径或 `@/` 占位，参照模板；④不要带路径生成专用开关 `--symbolic-scalar-resolver`；⑤新任务 id 加 `-v2`；⑥远端用官方 Z3 5.4（见合并首轮的 `bin/isarch-z3-5.4` 做法与 `LD_LIBRARY_PATH`，远端 Z3 4.8.12 会加载失败）。先小后大：先对任一臂跑一次 120 秒冒烟确认新二进制能启动、读到缓存、产出 lineage，再放 1200 秒正式四项。四项可同时入队，由 scheduler 分配。

阶段 B（与 A 并行或之后，约 30 分钟）：域宽度核对，**只做导出对比，不跑四臂**。把共同域的 `allowed_ranges`/`reserved_ranges` 换成按 XiangShan 九段 PMA 平台（`isla` 的 PMA `[[pma_regions]]` 九段配置，在 ablation 冻结平台之外，参见 `agents/fuzz_strategy_20261112/status.md` 的 PMA 条目与 `isla/` 内对应 TOML；找不到就写明并只做下面的 B2）派生的宽域：可读写的 RAM/主存类区间进 `allowed_ranges`，设备/CLINT/PLIC/UART 等禁区进 `reserved_ranges`。对 LOAD 与 STORE 各用旧域、宽域做 `export-corpus`（`class_cap=1`、`path_cap=1`、抽样 64 类，`domain_witness=true`），120 秒起步，超时放到 5、10 分钟。输出 `original_ok/replaced/empty_in_domain/budget_exhausted/classes_total` 和 corpus entry 数，比较旧域与宽域。结论只陈述数据：宽域让 `empty_in_domain` 降到多少，corpus entry 增到多少。**不要因此替换冻结的共同域或重跑四臂**，由我和用户决定。

## 约束
- 总时限 4 小时；超过就取消未完成项，写明。每次提交写明程序限时与外限；数据够判断就提前结束。
- 不提交 Git；不改 `isla/` 源码；不改 scheduler；不删除 `queue.json` 引用的文件；不起脱离进程；不轮询（后台等待，回合内等任务结果出来再交付，不要在任务仍在跑时结束回合）。
- 输出放 `exp/pagetable-loop/raw/store-v2/`（阶段 A）与 `exp/pagetable-loop/raw/domain-width/`（阶段 B）。
- 统计口径沿用 `result-merged-run.md`：留出签名、corpus 新增、旧平台噪声（`nemu_cause∈{5,7} && xs_cause=0` 单列）、lineage 代数与最长链。术语写“corpus / corpus entry”，不写“种子”。

## 交付
`exp/pagetable-loop/result-store-and-domain.md`，结论先行：①STORE 四臂（B0/B1/B2/T）是否都完整结束，主要数字表（格式同合并首轮的“单臂结果”）；②旧域 vs 宽域的导出对比表；③异常与未完成项。只陈述数据，不做反馈优劣推断（单一随机初值）。
