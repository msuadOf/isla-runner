# 简报：剩余开关改为缺省开，并用实测判断能不能开

## 背景与原则

用户的原则：能合并的都要合并，缺省开；内部优化不保留开关。还剩这些开关缺省关：

- 十项 `partial_commit_*`（`isla-lib/src/config/path_merge.rs:139-149` 一带，`finite_domain`、`unknown_z3`、`z3_timeout`、`z3_resource_exhausted`、`deferred_mode`、`retry_operand`、`prefix`、`structure`、`state_effect`、`control`），对应 `isla-lib/src/config/region_options.rs:38` 等。2 小时长跑的场景已经全部显式写成 `true`（见 `.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml:289-298`），所以改缺省只是把生产配置变成代码缺省，行为应与长跑相同。
- 阶段 2：`width_closed_continuation`（`path_merge.rs:173`，`region_options.rs:57`）。历史 600 秒 LOAD 开／关各 33 根，没有可见提速。
- 阶段 3：`incremental_choice_dag`、`coi_query_slicing`（`path_merge.rs:130-132`，`isla-lib/src/smt.rs:971-972`）。历史 4090 对照 LOAD 完成根 33→34，STORE 持平，原生分支检查次数下降但累计耗时升（0.92→2.29 秒），RSS 上升。
- P-G `arms_as_tasks` 无净收益，**保持关，不动**。

## 做法

工作树 `.worktree/isla-defaults-on-20261128`，私有分支 `perf/defaults-on-20261128`，基点 `isarch@e80727c4`。

1. 改缺省（每组一个提交）：
   - A 组：十项 `partial_commit_*` 缺省改 `true`。改相应的缺省断言测试（如 `isla-lib/src/config.rs:2812` 的 `assert!(!RegionOptions::default().partial_commit_prefix)`、`src/isarch/region_options.rs:264` 一类）。TDD：先改测试为期望 `true`，看它红，再改缺省。
   - B 组：`width_closed_continuation` 缺省改 `true`。
   - C 组：`incremental_choice_dag`、`coi_query_slicing` 缺省改 `true`。
   - 这一轮先保留字段本身（暂不删开关），方便对照；结论出来后由 Claude 决定是否删字段。
2. 功能回归：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）、`isla` 套件、Sail 场景 I1–I8、MRET。有失败如实记录，逐项判断是否由缺省变化引起。
3. 性能对照，全部交 scheduler，本机 `public-Super-Server`，`-T 64`，`--program-timeout 600`，外限 690 秒，逐路径限时 600 秒，不用 `--on-path-timeout dead`。输入复用 `.worktree/isla-load-long-20261126/artifacts/merge2h-load/` 与 `merge2h-store/` 的冻结 `rv64d.ir` 和 `scenario.toml`。为了让 TOML 不盖住缺省，对照时从场景副本里**删掉**被测开关那几行，让代码缺省生效：
   - 基线：`e80727c4` 构建，场景副本只删 B、C 组行（如有），A 组保持场景原样 `true`。
   - B 臂：分支构建，开 A+B。
   - C 臂：分支构建，开 A+C。
   - 全开：分支构建，A+B+C。
   每臂 LOAD、STORE 各一场，共 8 场，可同时跑 4 场。本机同时还有另一个 LOAD 探针在跑，共享机负载会有波动，照实记录。
4. 判断标准（按用户口径，不看正常终态数，不拿步数当成绩）：成功根与完成根数、长根是否推进得更远（到达位置）、整场 CPU 与墙钟、峰值 RSS、已发布路径的叶数是否不多于基线、读回 `dto_equal`、无 panic／栈溢出／新增拒绝。

## 报告

写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on.md`，先结论后例子：每组能不能缺省开（能／不能，依据数字）；一张 4 臂 × LOAD／STORE 的对照表；回归结果；不能开的写明是哪一项指标变差、差多少、在哪个根。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；在私有分支 `perf/defaults-on-20261128` 按组提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程（不用 nohup、setsid、&），长任务交 scheduler 并在本回合内轮询到结果、写进报告后才结束回合；节点调度交给 scheduler；磁盘卡住的命令直接重试；单步 30 分钟无进展就停下写进报告；总时长上限 4 小时，到点先交报告。
