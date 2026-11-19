# 配置统一迁移：path merge 参数放入 execution 配置并分全局/局部；不兼容旧字段，遇到即报错

## 目标（用户 2026-11-18 决定并要求立即做）
path merge 是符号执行的一部分，参数应在 `[execution_limits]` 下，分全局与局部；不再挂在 `[execution_limits.region_options]`；**不保留旧字段名兼容，遇到旧字段直接报错**；所有现用 TOML、测试、文档同步改。

## 工作树
`.worktree/isla-config-layout-20261118`，分支 `refactor/config-layout-20261118`（基于 isarch@fe2c9e08）。只改此树。

## 目标布局（草案，字段名可按代码实际微调，改动需在报告说明）
```toml
[execution_limits]                         # 与合并无关的全局执行限制
filter_model_exceptions = [...]            # 其它既有非合并字段保持原位

[execution_limits.solver]                  # 求解模式（全局）
no_smt, skip_branch_checks, skip_bool_proofs, no_smt_keep_bool_proofs, bool_proof_rlimit

[execution_limits.path_merge]              # 路径合并：全局参数
enabled            # 取代原 path_merging
step_budget        # 取代原 region_step_budget（-1 关闭；本分支默认值保持现状，不改默认）
defer_exit_check, lazy_z3_scope, witness_eval, prefix_compact ...（region_options 里的功能开关）

[[execution_limits.path_merge.regions]]    # 局部：按区域/位置的覆盖（原 regions、branch_region_limits 并入）

[execution_limits.path_merge.diagnostics]  # 只读诊断：progress、probe_*、*_shadow、dump 目录/站点、call_census、native_snapshot 等
```
- 先**只读盘点**：`isla-lib/src/config.rs`、`isla-lib/src/config/region_options.rs`、`src/isarch/region_options.rs`、`src/isarch_main.rs` 里全部 execution_limits 与 region_options 字段，逐字段归到上面某一组（全局合并 / 求解 / 局部 / 诊断 / 非合并保持原位），写成映射表放进报告；拿不准的归类在报告里标出，别自行扩大范围。
- **旧字段一律删除**：旧 `path_merging`、`region_step_budget`、整张 `region_options` 表等，配置里出现就报错并给出新位置（解析处 `deny_unknown_fields` + 明确错误信息，不写兼容别名、不写 fallback）。
- **CLI flag 名保持不变**（`--path-merging`、`--region-lazy-z3-scope`、`--no-smt` 等），只是落到新结构的字段；CLI 优先级与现状一致。
- 当前其他五个 Codex 任务会在 `[execution_limits]` 顶层新增开关（merge_strategy、嵌套深度、ordered_events、solver_mode 等）；**这些分支不在本树里**，不要预先加这些字段；只迁移本树已有字段。

## 需要同步修改
- 仓库内**现用**的 TOML（config/、scheduler/ 与测试夹具、Makefile/脚本里内联或引用的配置、README 与文档中的示例）；`agents/**` 下历史实验的冻结配置与 raw 数据属于历史归档，**不改**，在报告里列出"因此失效的归档配置路径类别"即可。
- 测试：TDD，先写失败测试（新结构解析、旧字段报错及错误信息、CLI 覆盖、默认值不变），再实现；`cargo fmt`；区域 120/5 忽略、去重/义务 18、共享历史 4、config/isarch 既有测试在新结构下通过；默认行为与输出不变（默认小样本 ITYPE/0x00000013 两侧逐字节相同，沿用 raw/nosmt-2h-20261118/default-comparison.json 的写法）。
- 文档：`TRANSLATOR.md` 术语、`README.md`、isla 子模块文档中提到旧字段的地方；`agents/` 历史记录不改。

## 规则
- 只改本工作树；git 写操作由 Claude 做；不动 Sail 模型、其它工作树；防御性编程不写 fallback；Isla 保持模型通用；中文注释/文档；不用环境变量。
- 只做配置结构迁移，不改合并/求解行为；若发现某字段语义需要改才能归类，停下报告。
- 报告追加到 iter/result.md 新章节「配置统一迁移」（写前重读、局部编辑，其他任务也在追加），原始数据放 raw/config-layout-20261118/；先结论后证据，写清未验证项与失效配置清单。
- 实验：只需构建与回归测试，不跑长实验；如需跑 isarch 小样本对照走 scheduler 或本机直接跑小样本均可，不过度测试。
