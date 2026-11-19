# 移植延迟 Z3 作用域到最新 isarch：环境变量改配置，然后可合入

## 背景（用户 2026-11-18：做完且无异议的分支可以合并；延迟作用域要做语义签收）
延迟 Z3 作用域（`fix/fullsym-lazy-z3-scope-20261117@96549e16`，开关原为环境变量 `ISLA_REGION_LAZY_Z3_SCOPE`，需同时开 defer）已**完成有限语义签收**：result.md「延迟作用域语义签收（第二次，15 分钟窗口）」——PMP=2 两份输入 judge：sample0 未接纳，sample1 接纳一次且唯一，后态/内存/返回结果与关闭侧及历史模型逐字段一致（范围限于该窗口完成探索的 2810 条路径；仍 partial、394 条逐路径超时，不签全域等价/完整 DAG）。性能证据（result.md「延迟 Z3 作用域」）：30 秒单轮耗时斜率 STORE/LOAD 降 43.5%/42.0%，2 分钟档完成 64 轮目标提交 STORE 30/LOAD 29（关闭侧 0）；开启侧内存更高（STORE 2 分钟 RSS 峰 10.4 GiB 对 8.9 GiB；judge 阶段本机峰值 68.8 GiB，需 >62 GiB 节点）。因此合入时必须**默认关闭**，说明文档写明内存代价。

isarch 现在是 `e2a2fe08`，已含：分段＋去重＋defer/死臂线（`[execution_limits.region_options]`，16 项迁移）、模型异常终态过滤、`region_step_budget`、慢查询导出。延迟作用域增量即 `96549e16` 一个提交（改 `isla-lib/src/smt.rs`、`isla-lib/src/smt/transaction.rs`、`isla-lib/src/executor/tests/region_merge_tests.rs`，含 T1–T5 测试），它的父提交链已全部在 isarch 里（a286b00c 及以前），预计移植冲突较少，主要是开关读取方式。

## 工作树
`.worktree/isla-lazy-scope-port-20261118`，分支 `merge/lazy-scope-20261118`，基于 `isarch@e2a2fe08`（已建好）。

## 步骤
1. `git show 96549e16` 看增量；移植到本树（可 cherry-pick 后解冲突，或手工应用，仅带延迟作用域本身，不带其它）。
2. **开关**：把 `ISLA_REGION_LAZY_Z3_SCOPE` 环境变量读取改为 `[execution_limits.region_options]` 的 TOML 字段（建议 `lazy_z3_scope`）＋ CLI（建议 `--region-lazy-z3-scope=true/false`，风格与现有 `--region-defer-exit-check` 等一致），由 `isla-lib/src/config/region_options.rs` 的 RegionOptions 提供；保留"必须同时位于 defer 内才生效"的语义（若 defer 未开而开了 lazy，行为与现行一致——先核对现行是静默无效还是报错，沿用并写明；不新增 fallback）。**不再读环境变量**。更新 `specs/isarch-cli.md`、README 的开关说明，写明内存代价和与 defer 的依赖。
3. 测试：把 T1–T5（合成 IR）移植，原来用环境变量切换三种模式（未设置/0/1）的测试改为通过 RegionOptions 配置切换；新增 TOML/CLI 读取与覆盖测试（默认 false；TOML 开；CLI 覆盖 TOML；非法值报错）。`cargo fmt`。数目对照基线（isarch@e2a2fe08：区域 113 通过/5 忽略、去重/义务 14、转储 7；exec 7 项缺 `rv64d.ir` 既有失败保持）；移植后区域应为 113＋新增 T1–T5 中属新增者（以实际为准，在报告里列出）。已知 `smt_savepoint_restores_model_and_check_state`（`transaction_tests.rs:189`）在基线上同样失败（见 result.md「延迟 Z3 作用域」），不扩大跑该套件、不宣称事务全套通过。
4. 默认输出一致：同冻结输入一条小编码默认配置，移植前后样本逐字节一致；lazy 关闭时无行为变化。
5. 小验证（走 scheduler，不要过度）：用新构建二进制，PMP=2 的 LOAD 输入，lazy 开（TOML）、defer 开，本机 `public-Super-Server`，30 秒起步看 STORE 或 LOAD 单轮耗时斜率与 `96549e16` 冻结结果同量级（native_scope 斜率为 0）；不重复 judge（已签收）。若冲突导致行为差异，写清。

## 规则
- 只改自己的工作树；git 写操作（commit/merge/push）由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 通用：Isla 代码不得含 RISC-V/模型名/函数名/位置特判；防御性编程不写 fallback；不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 构建/测试用独立 `CARGO_TARGET_DIR`，`RUST_MIN_STACK=67108864`，官方 Z3 库路径同前（见 result.md 相关章节）。
- 步骤 5 的实验走 scheduler，本回合内轮询到出结果；不得 nohup/setsid/& 或自写排队脚本；提交前写明程序限时与外限；一台机器只跑一次。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「延迟作用域移植到 isarch」（写前重读、局部编辑，有其它任务也在追加）；中文，先结论后证据，写清未验证项；准备按"提交"拆分的补丁（本任务一个特性，单个提交即可）。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。
