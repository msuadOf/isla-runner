# 无 SMT 路线内存：先找问题，再解决（基于最新 isarch 基线）

## 目标
无 SMT 2 小时长测（result.md「无 SMT 两小时长测」）LOAD 50 分钟、STORE 28 分钟触 70 GiB 停止线；共享合并历史后 RSS 仍线性增长（末 5 分钟 +1.3/+2.6 GiB/分钟），resident_paths 约 5460/6833 时 RSS 70 GiB（约 12 MB/路径），原因未归因。用户 2026-11-18 要求：用最新基线（已含共享合并历史、延迟作用域、resident 分批恢复）先找问题后解决。

## 工作树
`.worktree/isla-nosmt-mem-20261118`，分支 `perf/nosmt-memory-20261118`（isarch@fe2c9e08 + 并入 merge/no-smt-20261118，已合并无冲突，已含 no_smt 开关）。只改此树。

## 步骤
1. **先构建并确认**：本树 release 构建 isarch（沿用 raw/nosmt-2h-20261118/verify.py 的构建环境写法：独立 target、RUST_MIN_STACK=67108864、官方 Z3 5.4.0）。
2. **长测归因（找问题）**：沿用 raw/nosmt-2h-20261118/load-task.json 的参数（本机、T32、`no_smt` 等七项 TOML），换本树新二进制，LOAD 先做；程序限时 40 分钟、外限 45 分钟，RSS≥70 GiB 取消。在 RSS 增长的多个时间点（如 5/15/30 分钟）取**存活分配归因**（沿用上一轮"无 SMT 内存归因"用的取样手段，见 result.md 该章节；记录用的工具与参数），按调用栈聚合：哪些数据结构占内存、各占多少、随时间增长的是哪类（保存的路径/事件缓冲/合并记录/冻结的 solver/读取载荷/其它），逐路径平均多大。`--memory-stats` 逻辑分账只作辅助。
3. **解决（只在找到原因后）**：针对占比最大且线性增长的类别做通用内存表示优化（共享、去重、延迟物化、释放已完成帧等），**不得改变语义**；TDD；`cargo fmt`；区域/共享历史/resident 回归不变。一次只做一个优化，每次先 5 分钟对照（同 -T32），RSS 斜率与终态/分钟都报。
4. 附带（低优先）：`skip_branch_checks + skip_bool_proofs` 同开时 panic（缺 SMT 符号声明，根因已在 result.md「无 SMT 生成 DAG」，按 Codex 当时记录），修掉并加测试。
5. 报告：归因表（类别、占比、增长斜率）、做了哪些优化及前后曲线、是否能让 LOAD/STORE 无 SMT 在 80 GiB 内跑完；不合并任何东西。

## 规则
- 只改 `.worktree/isla-nosmt-mem-20261118`；git 写操作由 Claude 做；不改 Sail 模型/基础配置；不加环境变量开关；防御性编程不写 fallback；Isla 保持模型通用。
- 实验走 scheduler，只在本机（247 GiB，80 GiB scope）跑，不指定 preston；本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；定位类实验预算由小到大（先 30 秒/1–2 分钟看是否能取到归因数据），数据够判断提前取消。
- 报告追加到 iter/result.md 新章节「无 SMT 内存归因（长测）」（写前重读、局部编辑），原始数据放 raw/nosmt-mem-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS≥70 GiB 取消；与另一个并行任务（区域合并利用率）抢核时由 scheduler 调度，不自行改线程数。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加要求（用户 2026-11-18）
归因出结果后，候选优化请**优先评估"按块写时复制/共享"**：把状态里体量大且在分叉/保存时被整份复制的部分（寄存器绑定、内存区域/页、事件缓冲、保存的路径载荷等，以归因实际占比为准）改成分块共享 + 写时复制，使状态复制变便宜。通用实现（不得依赖模型名/位置），默认行为与输出不变；先量化"复制成本"（每次分叉/保存复制的字节数与 CPU 占比）再改；报告里给复制前后曲线。若归因显示主因不在这些结构，如实写明并按实际主因处理。

## 追加要求：配置位置（用户 2026-11-18）
path merge 的参数应是全局的，不属于 region_options。本任务**新增**的开关一律放在 `[execution_limits]` 顶层（与 `path_merging`、`region_step_budget` 并列）并配同名 CLI flag，不要加进 `[execution_limits.region_options]`；已有 region_options 字段本任务不搬动、不改名（统一迁移由 Claude 另做）。
