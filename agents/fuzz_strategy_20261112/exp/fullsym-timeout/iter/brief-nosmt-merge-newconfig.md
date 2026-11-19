# 把 perf/nosmt-memory-20261118 并入已迁移配置的新 isarch，并把无 SMT 字段迁入新结构

## 背景
`perf/nosmt-memory-20261118`（HEAD 6ff879d5，含无 SMT 开关 + 终态保存共享合并历史）已通过 PMP=2 语义签收（result.md「共享终态保存历史语义签收」）。isarch 已经合入"配置统一迁移"（isla@ae8db4b3）：旧 `path_merging`、`region_step_budget`、`region_options` 等字段全部删除并报错，新结构 `[execution_limits.path_merge]`（含 `.diagnostics`、`.regions`、`.enumeration`）与 `[execution_limits.solver]`。本分支里新增的无 SMT 字段仍按旧结构写在 `[execution_limits.region_options]`，需迁到新结构后才能合入。

## 工作树
`.worktree/isla-nosmt-mem-20261118`（分支 `perf/nosmt-memory-20261118`）。在此树里做：先 `git merge isarch`（你可以执行 merge 并解决冲突，但**不要 commit 之外的 git 写操作**——合并提交由你完成即可，不 push、不动别的分支）。

## 要做
1. 合并 isarch，解决冲突（主要在 `isla-lib/src/config.rs`、`config/` 下的 region_options/path_merge、`src/isarch/region_options.rs`、`src/isarch_main.rs`、测试）。
2. 字段归位（不保留旧位置、不兼容、不写别名）：`no_smt`、`skip_branch_checks`、`skip_bool_proofs`、`no_smt_keep_bool_proofs` → `[execution_limits.solver]`（与已有 `bool_proof_rlimit` 同表）；`defer_exit_check`、`lazy_z3_scope`、`witness_eval` 等沿新结构已有位置；诊断仍在 `path_merge.diagnostics`。CLI flag 名不变。
3. 同步：测试里内嵌配置、README/文档/`agents/` 之外的现用配置示例；本分支新增的无 SMT 相关文档里的字段位置。
4. 验证（有限，不过度测试）：`cargo fmt`；区域/去重义务/共享历史/config/isarch 既有单测在新结构下通过（数量按实际记录）；旧字段（含 `region_options.no_smt`）报错的测试；默认小样本（ITYPE/0x00000013，沿用 raw/nosmt-2h-20261118/default-comparison.json 写法）与 isarch 基线逐字节一致；无 SMT 30 秒 LOAD 小跑一次，确认零真实 check、产物标 uncertified（新结构 TOML 配置）。

## 规则
- 只改本工作树；防御性编程不写 fallback；Isla 保持模型通用；中文；不用环境变量；实验走 scheduler（本机，不指定 preston），本回合内轮询到结果；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；写明程序限时与外限；不过度测试。
- 报告追加到 iter/result.md 新章节「无 SMT 与内存修复并入新配置结构」，原始数据放 raw/nosmt-merge-newconfig-20261118/；先结论后证据，写清未验证项。
- 术语：fuzzing 语境写 corpus / corpus entry。
