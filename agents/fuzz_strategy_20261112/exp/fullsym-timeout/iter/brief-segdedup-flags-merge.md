# 把分段＋去重＋defer/死臂线的环境变量开关改成 flag/TOML，然后可合入 isarch

## 目标与原因（用户 2026-11-17 决定）
用户要求：**只是因为"开关仍是环境变量"而没合并的、也没有其他异议的分支，把环境变量改成 flag/TOML 后合并。** `fix/fullsym-segment-dedup-20261116`（尖端 a286b00c，相对 isarch 约 20 个提交、34 个文件）符合：分段合并＋出口活跃性修补＋查询去重＋默认关闭的 defer/死臂候选＋诊断；defer＋死臂的语义已在两份 PMP=2 输入上通过（result.md「延迟 Z3 作用域 PMP=2 judge」中 lazy 关闭侧：sample0 未接纳、sample1 接纳且后态与历史模型结果逐字段一致）；区域套件 111/116、查询去重/义务 14 通过。**不含**延迟 Z3 作用域那一层（`fix/fullsym-lazy-z3-scope-20261117`，因开启侧 judge OOM，不在本次范围）。

## 工作树
`.worktree/isla-segdedup-flags-20261117`，分支 `merge/segdedup-flags-20261117`，基于 `fix/fullsym-segment-dedup-20261116@a286b00c`（已建好）。isarch 现在是 `dbfc6e70`（比该分支的基线多了"模型异常终态过滤"那一次快进合入），先 `git merge isarch` 进本分支并解冲突（不改 isarch 本身）。

## 步骤
1. **清点**：`git diff isarch...HEAD` 里**本分支新增**的环境变量读取（`std::env::var`/`env::var_os` 等；isarch 里已存在的老变量如 `ISLA_STATS`、`ISLA_REGIONS_IR`、`ISLA_VERSION` 等不在范围，不动）。列表（变量名｜读取位置｜用途｜默认值｜类别：功能开关/诊断/测试夹具）。大致包括：`ISLA_REGION_DEFER_EXIT_CHECK`、`ISLA_REGION_WITNESS_EVAL`、`ISLA_REGION_WITNESS_SHADOW`、`ISLA_REGION_WITNESS_LOCAL_SHADOW`、`ISLA_REGION_PREFIX_COMPACT`、`ISLA_REGION_BOOL_PROOF_RLIMIT`、`ISLA_REGION_BOOL_PROOF_PROFILE`、`ISLA_REGION_PROGRESS`、`ISLA_REGION_NATIVE_SNAPSHOT`、`ISLA_PROBE_ROUND_COST`、`ISLA_PROBE_QUERY_TIMINGS`、`ISLA_SAME_CONTEXT_SITES`、`ISLA_QUERY_DUMP_SITES` 等（以实际 diff 为准）。
2. **转换**：功能开关与诊断开关一律改成 TOML 字段（放进已有的配置结构，如 `isla-lib/src/config.rs` 的 `[execution_limits]` 或区域合并现有配置表，参考同类字段）＋对应 CLI flag；**默认值、默认行为完全不变**；不得再读环境变量（功能/诊断层面）。测试夹具里用的子进程环境变量（`*_CHILD`、`*_TEST_*`、`*_TEST_OUTPUT` 等）属于测试内部通信，可保留，但要在报告里列出。名称沿用现有风格，语义清楚。
3. 不保留"兼容旧环境变量"的 fallback（防御性编程，禁止 Fallback）；调用这些变量的现有脚本/任务 JSON（`agents/**` 里的 task JSON 不动，它们是历史记录）不需要改；仓库里**现行入口**（Makefile、`scripts/`、`tools/`、README、`specs/isarch-cli.md`）若引用这些变量，同步改成 flag/TOML。
4. TDD：先写配置读取与 CLI 覆盖的失败测试（默认值＝原行为；TOML、CLI 能分别开启；CLI 覆盖 TOML；非法值报错），再改实现。`cargo fmt`；回归：区域套件、查询去重/义务套件、`isarch` 的 exec/samples/path_cache 测试，数目应与改动前一致（改动前基线先记下：区域 111 通过/5 忽略、去重/义务 14 通过；本分支额外已知失败项若有，写明）。不跑大规模验证。
5. 可复现性检查：用冻结 isarch 构建对照，默认配置下输出与改动前一致；defer＋死臂开启时（现在用 TOML/flag 开）跑一次已有的小配置 judge（PMP=2 两份输入，30 秒逐路径预算，整进程观察窗口按上轮结论放宽到约 5 分钟，T32，**本机**节点 `nodes:["public-Super-Server"]`，内存上限 64 GiB scope 写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`）确认：sample0 未接纳，sample1 接纳，后态与 `raw/lazy-pmp2-judge-20261117/off-vs-historical-model.json` 一致。走 scheduler；一台机器只跑一次；提交前写明程序限时与外限；不指定 preston。
6. 文档：`specs/isarch-cli.md` 与 `isla/README` 里新增的开关说明、`agents/` 下该分支状态文件同步。

## 规则
- 只改自己的工作树；git 写操作（commit/merge/push）由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树；不动 `fix/fullsym-lazy-z3-scope-20261117` 及其派生分支（它们将来在集成时再改 `ISLA_REGION_LAZY_Z3_SCOPE`）。
- 通用：Isla 代码不得含 RISC-V/模型名/函数名/位置特判；防御性编程不写 fallback；不加无用下划线变量；中文。
- 长任务走 scheduler，在本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「分段去重线环境变量改配置」（写前重读、局部编辑，有其它任务也在追加），先结论后证据，附环境变量→flag/TOML 对照表；写清未验证项。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。术语：fuzzing 语境写 corpus / corpus entry。
