# 移植无 SMT 开关到最新 isarch，为 2 小时长测做准备

## 背景（用户 2026-11-18：z3 全关的几个实验，跑 2 小时长测，看看能不能跑完）
无 SMT 实验（result.md「无 SMT 生成 DAG」）：`fix/fullsym-no-smt-20261117@bf1ef7a2`（基于旧线 96549e16；含 `isla-lib/src/smt/no_smt.rs` 及 CLI `--skip-branch-checks`、`--skip-bool-proofs`、`--no-smt`、`--no-smt-keep-bool-proofs`，产物标 uncertified）。全关模式零真实 check，30 秒终态/分钟 LOAD 142（基线 11.7）、STORE 194（基线 68），但 LOAD 两分钟在 115 秒触 64 GiB OOM。内存主因已定位（result.md「无 SMT 内存归因」）：`RegionMergeRecord::clone`/`GuardedRegisterRead::clone` 深复制合并历史（占 74.5% RSS）；修复（共享合并历史）正由 `perf/shared-merge-history-20261118`（工作树 `.worktree/isla-shared-merge-history-20261118`）实现中，**不要碰那个工作树**。2 小时长测要在共享历史修复合入后才有意义，所以现在先把无 SMT 开关移植到 isarch，等修复好后合并到一起再跑。

## 工作树
`.worktree/isla-no-smt-port-20261118`，分支 `merge/no-smt-20261118`，基于 `isarch@caa1b084`（已建好，干净）。isarch 已含：分段＋去重＋defer/死臂、`[execution_limits.region_options]`（含 `lazy_z3_scope`、`defer_exit_check` 等）、`region_step_budget`、慢查询导出、模型异常终态过滤。旧 no-smt 分支基于其祖先，所以冲突应主要在 `smt.rs`、`executor`、配置/CLI 处。

## 步骤
1. 对照 `git show bf1ef7a2`（及报告 `raw/no-smt-20261117/final.patch`），把无 SMT 增量移植到本树；**不要带入**延迟作用域/预算/慢查询/过滤等已在 isarch 的重复代码。
2. 开关形式：沿用 isarch 现有风格，放进 `[execution_limits.region_options]`（TOML 字段，如 `skip_branch_checks`、`skip_bool_proofs`、`no_smt`、`no_smt_keep_bool_proofs`）＋对应 CLI flag（保持旧 flag 名不变，TOML 与 CLI 同时可用，CLI 覆盖 TOML）；默认全部关闭；不用环境变量。保留限定：全局模式只允许 `solve-state --path-cache-only --path-cache-write`；产物 `uncertified` 标记、manifest `certification=uncertified`、普通缓存读回拒绝；不放宽 complete 判据。
3. 测试：移植旧分支的 8 项定向、未认证缓存 1、摘要 2、去重/义务（旧 18＝isarch 14＋无 SMT 新增 4 之类，以实际为准）；区域套件应为 isarch@caa1b084 的 118 通过/5 忽略（若无 SMT 带来新测试，列明）；`cargo fmt`、release 构建；7 项缺 `rv64d.ir` 的既有失败保持。默认输出一致：同冻结输入一条小编码默认配置，移植前后样本逐字节一致。
4. 小验证（走 scheduler，不过度）：新二进制 `--no-smt`（TOML 开）LOAD 30 秒，确认真实 check 为 0、终态/分钟与旧结果同量级（142 左右，量级即可）；本机 `public-Super-Server`，T32，64 GiB scope（写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`）；程序 30 秒、包装 35 秒、scheduler 外限 1 分钟；一台机器一次。
5. 修复旧分支已知问题（若移植时顺手且小）：a+b 同时开时因缺 SMT 符号声明 panic（134）——先只在报告里写清根因和最小修法，**不要自行大改**；如果根因明确且改动很小（几行）可以修，并加测试。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树（特别是 `isla-shared-merge-history-20261118`）。
- 通用；防御性编程不写 fallback（"假定安全"是显式计数标记的实验选项，不是静默回退）；不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 构建与测试用独立 `CARGO_TARGET_DIR`（`RUST_MIN_STACK=67108864`，官方 Z3 库路径同前）。步骤 4 走 scheduler，本回合内轮询到出结果；不得 nohup/setsid/& 或自写排队脚本；提交前写明程序限时与外限。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「无 SMT 开关移植到 isarch」（写前重读、局部编辑，有其它任务也在追加）；中文，先结论后证据，写清未验证项。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。
