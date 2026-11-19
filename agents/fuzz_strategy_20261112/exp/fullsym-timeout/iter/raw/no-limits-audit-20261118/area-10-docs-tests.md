# 区域 10 审计报告 · 文档、规范与测试夹具

**区域步数 8192、区域嵌套 16 层和求解器保存点 64 层，已从当前 Isla 的缺省行为中去除。** 仍需要修订的是入门文档里的预算示例、无配置时的合并策略，以及启用样本枚举后继承的有限上限。Rust 测试中找到的 `8192`、`16`、`64` 都是显式对照、回归深度或其他数据，未发现仍把这三个值断言为当前有限缺省的测试。

本区登记 **25 项探索及结果保留限制**，按下表编号去重。**3 项旧上限已去除，2 项在无额外配置时生效**，分别影响合并策略和旧 `gen` 的编码见证。**4 项在启用对应功能后继承有限缺省**，其中 1 项只存在于未合入的有限域候选。其余 16 项需显式配置、设置相关开关或注入测试条件。另有 **8 项诊断限制、5 项时间或内存硬限制**，建议保留。

**交付状态**：目标目录位于 `/data1` 的只读挂载，写权限检查失败，未能创建 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-10-docs-tests.md`。以下是完整报告。审计只读取了文件和 Git 对象，未运行 `cargo` 或 `isarch`，未修改源码、配置或 `result.md`。

审计基准是当前 Isla checkout `f983744c0ceee3803eb01c956ddb29e408873f22`。父仓 HEAD `6d6bfa4f` 固定的是 Isla `0bc1af75`，后者与本次 checkout 之间只有 `agents/guides.md` 的规则提交。Sail-RISC-V checkout 与父仓 gitlink 均为 `d877550e`。下文的「缺省」指当前源码未收到对应配置值时的行为，`make solve-<clause>` 自动装入的 workaround 单独注明。

## 探索及结果保留限制

| 文件:行号 | 名称或键 | 现值、是否仍在及缺省是否生效 | 影响 | 去除方案 |
| --- | --- | --- | --- | --- |
| `isla/README.md:462`、`isla/specs/isarch-cli.md:101`、`isla/isla-lib/src/executor/region_merge.rs:15` | 01 区域 `step_budget` | 旧缺省 8192 已去除。运行时缺省 `None`，显式 `-1` 同义。正整数仍可配置 | 有限额度耗尽时拒绝合并尝试，普通执行仍可推进。限制 DAG 中可以合并的片段 | 保留可选配置及当前无限缺省。迁移示例移除 `8192` |
| `isla/README.md:802`、`isla/specs/isarch-cli.md:528`、`isla/isla-lib/src/config/region_options.rs:59` | 02 `max_merge_depth` | 旧缺省 16 已去除。省略或 `-1` 表示不限。正整数仍可配置 | 有限额度拒绝更深的嵌套区域合并，普通分叉保留输入域 | 保留可选配置及当前无限缺省。明确 `16` 是显式对照值 |
| `isla/README.md:802`、`isla/isla-lib/src/smt/transaction.rs:131`、`isla/isla-lib/src/smt/transaction_tests.rs:460` | 03 `MAX_TRANSACTION_DEPTH` | 旧硬编码 64 及对应断言已在 `0c985a9f` 删除。当前无独立保存点层数上限 | 旧实现新增第 65 层保存点会 panic，深合并无法完成 | 已删除。保留 96 层提交与回滚回归 |
| `isla/README.md:803`、`isla/specs/isarch-cli.md:529`、`isla/isla-lib/src/config/path_merge.rs:85` | 04 `max_fragments` | 仍在。省略或 `-1` 均不限。显式正整数才生效 | 每个根区域最多额外保留 `N-1` 个因局部汇合失败产生的片段。耗尽会拒绝合并 | 保留可选配置及无限缺省 |
| `isla/README.md:461`、`isla/specs/isarch-cli.md:89`、`:549`、`isla/isla-lib/src/executor/execution_limits.rs:142` | 05 `max_forks_per_branch` | 仍在。库缺省 `None`。文档示例显式写 `7`，当前多份 workaround 显式写 `1` | 重复到达同一分支点时阻止继续 fork，可能缺失 DAG 的另一侧输入域 | 可选配置保留，默认示例省略，停用 workaround 中的限额 |
| `isla/isla-lib/src/config.rs:3173`、`isla/isla-lib/src/executor/execution_limits.rs:143`、`:845` | 06 `max_forks_per_path` | 仍在。缺省 `None`。TOML 测试显式写 `11` | 耗尽后限制该路径继续产生分支或具体值重试，影响其后继节点 | 保留可选配置及无限缺省 |
| `isla/isla-lib/src/config.rs:3211`、`isla/isla-lib/src/executor/execution_limits.rs:144`、`:694` | 07 `max_backjumps_per_loop` | 仍在。缺省 `None`。TOML 测试显式写 `16` | 达到限制后可能截断后续循环迭代或选定一个方向 | 保留可选配置及无限缺省。测试继续显式配置 `16` |
| `isla/isla-lib/src/config.rs:3174`、`isla/isla-lib/src/executor/execution_limits.rs:145`、`:834`、`isla/isla-lib/src/executor/tests/review35_tests.rs:303` | 08 `max_path_depth` | 仍在。缺省 `None`。测试用显式 `1234` 或 `0..8` | 累计控制流事件超限会提前截断，缺少后续节点及终态 | 保留可选配置及无限缺省 |
| `isla/isla-lib/src/config.rs:1916`、`isla/isla-lib/src/executor/execution_limits.rs:146`、`:744` | 09 `max_fork_pct_per_branch`、`max_fork_pct_check_delay` | 均仍在，缺省 `None`。显式设置比例后，省略延迟会按 `0` 处理。比例校验为 `0.0..=1.0` | 按本次 fork 前的占比阻止重复分叉。延迟控制何时开始判断 | 省略比例时保持不检查。文档说明条件性 `0` 和合法比例范围 |
| `isla/specs/isarch-cli.md:537`、`:545`、`isla/agents/findings.md:187`、`:198` | 10 `limit_filter`、`branch_limit`、`fork_limit`、方向偏置及计数上下文 | 仍在。缺省无区域规则，`call_context_depth=None`。偏置须显式配置。当前 workaround 含 129 条 `fork_limit`，其中 7 条是 `0` | `limit_filter` 界定分支和循环预算作用区域。局部规则可缩减可达分支。偏置影响耗尽后选中的方向，`0` 可阻止首次 fork | 默认配置省略规则。把局部规则留作显式实验。修订文档中的旧名称及当前计数语义说明 |
| `isla/agents/guides.md:32`、`isla/isla-lib/src/config.rs:3177`、`isla/isla-lib/src/executor/execution_limits.rs:163`、`:851` | 11 `on_limit_reached` | 仍在。运行时默认 `Truncate`，但无额度触发时不生效。78 份 workaround 显式设为 `concretize` | 截断会停止路径。具体化只保留选中方向或当前求解模型。路径深度等也有直接截断分支 | 默认入口撤去触发额度。若有限额度继续作为公开接口，要求配置者明确选后果，并覆盖各限制类型的实际行为 |
| `isla/specs/isarch-cli.md:543`、`:558`、`isla/isla-lib/src/config.rs:3007`、`isla/isla-lib/src/executor/execution_limits.rs:374`、`isla/isla-lib/src/executor/region_merge.rs:192`、`:344` | 12 `path_merge.enabled` 和 `merge_policy` | **仍生效**。未启用合并时全局 `Off`，启用后无匹配规则时为 `Adaptive`。回放中的 `Adaptive` 降为 `Off`。未见独立的缺省数值阈值 | `Off` 使该点走普通分叉。`Adaptive` 的形状、状态及回放条件会影响哪些信息能合进 DAG。`Force` 的失败可终止执行 | 由策略实施方移除缺省的纯策略跳过。保留语义安全检查及普通分叉，避免把 `Force` 设为替代缺省。同步公开缺省说明和策略测试 |
| `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-finite-domain.md:13`、`:18`、`iter/result.md:5831`；候选 `aac06dcc` 的 `src/isarch_main.rs:688` | 13 `finite_domain_enumeration`、`finite_domain_max` | 当前 `isarch` 无这两个字段。`bb0f4448`、`aac06dcc` 均非当前 HEAD 的祖先。候选开关缺省关闭，开启且省略上限才取 64 | 超过候选额度会把已知域处理成未知。有 SMT 时可转原求解流程，无 SMT 时可能因拿不到所需具体值而缺少后继 | 合入前把启用状态与额度分开，开启且省略额度应不限。保留显式小额对照。原实验的 64 以版本标注保留 |
| `isla/specs/isarch-cli.md:466`、`:508`、`isla/isla-lib/src/config/region_options.rs:144`、`isla/isla-lib/src/smt/proof_budget.rs:4` | 14 `bool_proof_rlimit` | 仍在。缺省 `0` 表示不限。显式正 `u32` 才配置资源额度 | 只约束可选布尔恒值证明。耗尽时保留符号关系，路径、范围及终态必需查询不继承该额度 | 保留可选配置及 `0` 缺省，保留上界和负值校验 |
| `isla/isla-lib/src/smt/query_tests.rs:164`、`:275`、`:495`、`:655`、`isla/isla-lib/src/executor/tests/region_merge_tests.rs:4499` | 15 直接设置 Z3 `rlimit` | 这些命中均显式注入 `1`。未找到当前公开 CLI/TOML 为一般执行查询安装有限 `rlimit` | 夹具故意制造 `Unknown` 或资源耗尽，检验查询及枚举的错误行为 | 保留定向夹具。生产路径保持省略该资源额度 |
| `isla/specs/isarch-cli.md:534`、`isla/agents/findings.md:202`、`isla/isla-lib/src/config.rs:2045`、`isla/src/isarch/exec.rs:2896` | 16 `case_quota` | 仍在。缺省 `None`。`VVTYPE` 和 `VXSG` workaround 显式配置 | 收尾阶段按返回类型裁掉旧 `gen` 的用例，`0` 可清空整个返回类型。路径 DAG 此前已保存 | 停用 workaround 配额。若保留显式导出功能，在文档标明只裁 `gen` 并报告丢弃数 |
| `isla/README.md:5`、`:783`、`isla/specs/isarch-cli.md:397`、`isla/isla-lib/src/config.rs:1640` | 17 `class_cap` | 仍在。通常枚举缺省关闭，启用后每类缺省 1024。初始 corpus 入口显式使用 `1` | 限制单个守卫类的具体组合数，已保存 DAG 中的约束保留 | 通用枚举缺省不限。保留初始 corpus 每类一个代表的显式选择 |
| `isla/specs/isarch-cli.md:397`、`isla/isla-lib/src/config.rs:1641`、`isla/src/isarch/fuzz/classifier.rs:92`、`isla/isla-lib/src/executor/merge_enumeration.rs:618` | 18 `path_cap` | 仍在。启用枚举后继承 `65536`。初始 corpus 入口覆盖 `class_cap` 和 `sample_stride`，仍继承 `path_cap` | 总组合数达到额度会停止当前路径的枚举，后续守卫类可能连第一个代表也没有。已保存 DAG 保留 | 通用枚举和自动初始 corpus 缺省均不限。显式有限值继续标记截断。修正规范中「每个守卫类」的适用条件 |
| `isla/specs/isarch-cli.md:397`、`isla/isla-lib/src/config.rs:1642`、`isla/isla-lib/src/executor/merge_enumeration.rs:690` | 19 `sample_stride` | 仍在。缺省 `1`，输出每类。显式 `N>1` 才跳过部分导出 | 计数继续，具体样本输出仅保留每隔 N 类的代表 | 保留缺省 `1`。文档说明显式采样与枚举截断的区别 |
| `isla/isla-lib/src/config.rs:2031`、`:2877`、`isla/src/isarch/samples.rs:143`、`isla/isla-lib/src/executor/tests/region_merge_tests.rs:4312` | 20 `max_output_bytes` | 通用结构缺省 `None`。**只配置一个 binary 后端时，解析器自动填 `25_000_000_000` 字节**。显式额度须至少 1024 字节，能放协议头尾 | 最多写到预算边界，枚举输出提前停止。二进制具体样本会缺失，路径 DAG 的条件仍在 | 删除单 binary 的自动 25 GB 上限。保留显式预算、协议校验和截断报告 |
| `isla/README.md:140`、`isla/specs/isarch-cli.md:29`、`:49`、`isla/src/isarch/exec.rs:1741`、`:1938` | 21 `filter_model_exceptions` | 仍在。缺省空集合。只有显式配置的构造子才被过滤 | 现场在 DAG 保存前丢掉匹配异常终态。读旧缓存也可再次过滤，源缓存已丢失的终态需重跑探索 | 缺省继续为空。通用探索示例保持省略，显式过滤示例说明 DAG 影响 |
| `isla/README.md:808`、`isla/specs/isarch-cli.md:493`、`isla/isla-lib/src/config/path_merge.rs:13` | 22 `no_smt`、`skip_branch_checks`、`skip_bool_proofs`、`no_smt_keep_bool_proofs` | 都仍在，缺省四项均 `false` | `no_smt` 停真实查询，缺少执行所需的具体值时可少后继，输出只能是未认证候选。跳过分支检查保留两臂守卫，跳过布尔证明保留符号定义 | 保留显式实验入口及现有缺省。保留认证状态和失败原因 |
| `agents/findings.md:280`、`isla/isla-lib/src/config.rs:552`、`:3889`、`isla/src/isarch/exec.rs:2921` | 23 `encoding_slices[].case_limit` | 仍在。缺省 `None`。TOML 和调度夹具显式用 `2` | 每片求解结束后截取旧 `gen`，可省略该片的见证 | 保留无限缺省。配置示例省略，保留显式截断夹具 |
| `isla/README.md:524`、`:531`、`isla/src/isarch/exec.rs:2080`、`:2525`、`:5719` | 24 `ISLA_RISCV_ALLOW_RESERVED_ENCODINGS` | **仍生效**。未设或 `0` 时启用旧 `gen` 的译码回环过滤，显式 `1` 跳过 | 拒绝未通过回环的具体编码见证。DAG 和原路径条件先于该检查保存 | 保留旧 `gen` 的合法编码检查。在 README 明确其作用位置及与缓存、DAG 的关系 |
| `isla/isla-lib/src/executor/tests/review28_tests.rs:473`、`isla/isla-lib/src/executor.rs:1578`、`isla/isla-lib/src/executor/task.rs:134` | 25 `pc_limit` | 仍在。任务缺省 `None`。测试显式设为 `1`。公理化入口显式提供 `--pc-limit` | 同一个架构 PC 访问超额会得到 `PCLimitReached`，其后继不再执行 | 保留可选配置及无限缺省。保留测试中的有限值，用于验证停点语义 |

workaround 快速复核覆盖当前 checkout 的 **78 份** TOML。75 份配置了 `max_forks_per_branch`，78 份配置了 `on_limit_reached="concretize"`，共 129 条 `fork_limit`。`VVTYPE` 的 7 条 `max_forks_per_region=0` 仍存在。`make solve-<clause>` 为绑定的目标传入 `--execution-limits-config`，因此这些目标会带上有限配置，即使库级缺省为 `None`。本区只据此修订文档口径，配置逐文件处理由相应区域负责。`strict=false` 只决定 IR 哈希不匹配时告警并继续执行。 [Make 入口](/data1/baiyifan/workplace/isla-runner/isla/scripts/run.mk:110) · [VVTYPE 配置](/data1/baiyifan/workplace/isla-runner/sail-riscv/configs/isla/workarounds/vvtype.toml:23)

## 诊断与硬限制

| 文件:行号 | 名称或键 | 现值与缺省是否生效 | 影响 | 建议 |
| --- | --- | --- | --- | --- |
| `isla/README.md:463`、`isla/specs/isarch-cli.md:124` | 慢 SMT 查询导出 | 缺省关闭。开启时阈值 20 秒，最多 5 份 | 限制导出文件 | 保留，诊断 |
| `isla/specs/isarch-cli.md:434`、`:438` | 合并拒绝细节和键表 | 缺省关闭。开启后每键 3 条、全进程 1000 条、每行 4096 字节、字段路径 8 层。汇总 4096 键、每键 1024 字节 | 截短诊断字段，压缩统计键。执行区域深度和守卫不受该数字约束 | 保留，诊断 |
| `isla/specs/isarch-cli.md:444`、`isla/isla-lib/src/executor/stats/merge_timing.rs:98` | 合并计时位置表 | 随诊断启用。4096 个位置、每键 1024 字节 | 溢出归入 `other_sites` | 保留，诊断 |
| `isla/specs/isarch-cli.md:467`、`:468`、`isla/isla-lib/src/executor/stats/region_progress.rs:408`、`isla/isla-lib/src/smt/dump.rs:410` | 指定位置查询导出及同 Context 配对 | 缺省位置数组为空。导出选一个调用实例的第 2、4、6、8 轮。同 Context 最多两个位置，同轮同位置至多一次对照 | 限制导出及附加对照查询，执行决策使用原查询 | 保留，诊断 |
| `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/whole-clause-20261117/plan.md:10`、`isla/isla-lib/src/smt/z3_timeout.rs:82` | Probe 逐查询事件 | 缺省关闭。开启后 check 200,000 条、round 8192 条、其他 250,000 条 | 超限写 `truncated` 标记。此处 8192 是事件数 | 保留，诊断 |
| `isla/specs/isarch-cli.md:463`、`isla/isla-lib/src/executor/stats/call_census.rs:10` | 函数调用普查 | 缺省关闭，开启后最多 100,000 条 | 限制观察日志 | 保留，诊断 |
| `isla/specs/isarch-cli.md:461`、`isla/isla-lib/src/executor/stats/region_progress.rs:87`、`:224`、`isla/src/isarch/exec.rs:1925` | 进度及路径成本快照 | 观测启用时，足迹采样门槛 4096，整数显示最多 64，路径成本显示最热 12 处 | 截短诊断快照 | 保留，诊断 |
| `isla/isla-lib/src/config.rs:1646`、`:1994`、`:2866`、`isla/isla-lib/src/executor/tests/region_merge_tests.rs:3282` | `predict_probes`、`predict_domain_cap` | 仅显式 `predict` 模式使用，缺省均 256。探测数至少 200，分量域额度须为正 | 约束显式估算模式的工作量和精度 | 保留，诊断估算。说明输出是估计值 |
| `isla/specs/isarch-cli.md:27`、`isla/scripts/run.mk:208`、`isla/src/isarch/exec.rs:1562` | 单路径 `--timeout` 及每片 `timebox_s` | 直接 CLI 省略时不设时限。`make solve-%` 传 55 分钟。显式分片时间盒与全局路径限时取较小值 | 到时结束路径 | 保留，时间 |
| `isla/scripts/run.mk:198`、`isla/isla-lib/src/smt/z3_timeout.rs:69` | 单次 Z3 operation `--smt-timeout` | 直接 CLI 省略时无。Make 的 `thread_interrupt` 配方默认 1 分钟，`direct` 配方缺省为空 | 到时中断该次操作 | 保留，时间 |
| `isla/README.md:605`、`isla/src/isarch/exec.rs:924`、`:5450` | 终态模型 `ISLA_RISCV_MODEL_TIMEOUT_MS` | 需重新求解终态模型时默认 30,000 ms。能复用最终模型时跳过重解 | 超时见证进入不完整诊断 | 保留，时间 |
| `README.md:68`、`isla/scripts/run.mk:211`、`scheduler/README.md:93` | 程序包装及 scheduler 外限 | Make 默认 60 分钟。scheduler 公共配置缺省 120 分钟，任务可覆盖 | 整个命令到时退出 | 保留，时间 |
| `STATUS.md:41`、`specs/TODOs.md:715`、`scheduler/README.md:387`、`:391` | RSS、scope `MemoryMax` | 取节点和任务配置。32 GiB 是记录中的节点缺省，任务可覆盖 | 到内存上限时结束任务 | 保留，内存 |

另外，`enumeration_threads` 缺省 `min(可用线程数, 16)`，resident judge 缺省按 `-T` 分批，两者控制并发，每个待处理元素仍可被访问。`--check-samples-limit` 是显式的验证输入范围，省略时检查全部。`value_hints` 的固定候选是额外定向批，README 约定保留自由批。架构位宽、显式前态约束、合法性检查和测试线程栈也各有独立语义。

## 建议的改动清单

### 文档

1. **`isla/README.md:458`、`isla/specs/isarch-cli.md:89`**  
   把「重复分叉使用区域预算」改成「通用探索省略分支、路径、回跳、比例和区域额度。仅在显式配置有限额度的实验中使用 `branch_limit` 或 `fork_limit`」。补一句实际启动命令若加载 workaround，其显式字段仍可生效。继续要求报告截断和具体化造成的不完整结果。

2. **`isla/specs/isarch-cli.md:528`、`:534`、`:547` 和 `isla/README.md:462`、`:802`**  
   首个迁移示例保留启用合并所需字段，移去 `max_forks_per_branch=7`、`step_budget=8192` 和显式 `adaptive` 规则。把有限预算移入一个明确标作对照的示例。将区域深度及片段数说明从 resident judge 节移到区域合并配置节。正文明确省略步数、深度、片段数即不限，`-1` 是显式等价写法。`16` 可以继续作为显式对照。

3. **`isla/agents/guides.md:15`、`:19`、`:32`**  
   将「需要限制的是两类路径规模」改为「检查无可证明边界的循环及模型域过宽造成的额外分叉。优先补足已有模型语义或改进执行策略」。把末句「不得引入默认非零的探索上限」改为「不得引入缺省有限探索上限」，覆盖 `0` 本身会阻止首次分叉的情况。

4. **`isla/README.md:5`、`:783`、`isla/specs/isarch-cli.md:397`、`:534`**  
   加一段枚举阶段说明，列出当前启用枚举后继承的 `1024/65536/1`，以及单 binary 后端继承的十进制 25 GB。实施取消缺省上限后同步这些数值说明。初始 corpus 保留 `class_cap=1`，明确「每类一个」以该路径实际枚举完守卫类为前提。另在 `isla/README.md:524` 写清译码回环过滤作用在旧 `gen`。

5. **`README.md:60`、`specs/ir-workflow.md:6`、`:8`、`isla/agents/v_ext_solve_status.md:16`**  
   配置停用后更新 `make solve-<clause>` 的实际加载说明及校验脚本适用范围。原文的 79 份配置、132 个区域，以及 2026-09-13 的 `0 → 1` 属于原轮次。加版本注记并链接当下入口。当前 checkout 的核对值为 78 份、129 条 `fork_limit`，其中 7 条为 `0`。

6. **`isla/agents/findings.md:558`、`agents/findings.md:2480`、`:2847`、`:2988`、`specs/TODOs.md:566`、`:715`**  
   `8192` 保留在各自冻结版本的历史段落。给现行入口指向 `0c985a9f` 经 `220d30c1` 进入当前 checkout 后的无限缺省。给 `agents/pathmerge_remote_20261110/status.md:70` 及 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/{status.md:1,iter/status.md:3,iter/three-blockers.md:151}` 的旧预算结论加同样的版本限定。`agents/read_vmask_ab_iterate/path_explosion_audit.md:59`、`:66` 的 `8/2` 标为该次历史配方。`specs/TODOs.md:715` 的双输入签收记录已经标明旧阈值未在该窗口触发，保留这一边界。

7. **`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-finite-domain.md:18`、`:19`、`iter/result.md:5831`**  
   保留原候选及其 64 的来源。后续候选规范写成「开启功能且省略 `finite_domain_max` 时不限」。把当前主线缺少该字段写入现行说明。将 `exp/ladder/plan-v1-superseded.md:11` 和 `exp/ladder/v1-stopped.md:8` 的 `1024/65536` 保留为冻结实验配置。根 `TRANSLATOR.md` 无需要随本轮调整的执行默认值。

### 测试夹具

| 文件:行号 | 实施时的改动 |
| --- | --- |
| `isla/isla-lib/src/executor/tests/region_merge_tests.rs:5036`、`:5213`、`:5222` | 保留当前缺省对照。长区域测试区分省略、显式 `8192`、`32768` 和 `-1`。40 层测试区分缺省、显式 `16/32/64` 和 `-1`，验证全输入及返回关系。两处已适应无限缺省 |
| `isla/isla-lib/src/executor/tests/region_loop_merge_tests.rs:672`、`region_loop_segment_tests.rs:248`、`flat_region_merge_tests.rs:458` | 保留长单轮缺省与显式 8192 的对照，以及显式 `0`、`12` 等边界。内部测试直接构造预算 `0` 用来触发拒绝，公开 TOML/CLI 继续拒绝 `0` |
| `isla/isla-lib/src/executor/tests/region_engine_tests.rs:90`、`:102`、`:106`，`isla/isla-lib/src/smt/transaction_tests.rs:460` | 保留缺省片段数、显式片段上限 `1` 和 96 层保存点回归。它们分别覆盖不限、显式拒绝及深层回滚 |
| `isla/isla-lib/src/config.rs:2514`、`:3007`，`isla/src/isarch/exec.rs:4830`、`:4974`，`isla/isla-lib/src/executor/tests/region_merge_tests.rs:1081`、`:2398` | 合并策略变更时重写缺省 `Off/Adaptive` 断言及入口连带行为。显式 `Off/Adaptive/Force` 继续用独立配置验证规则优先级、继承和错误。保留无 TOML 时 fork、回跳和路径深度均为 `None` 的断言 |
| `isla/isla-lib/src/config.rs:2807`、`:2821`、`:3169`–`:3364`，`isla/isla-lib/src/executor/execution_limits.rs:1045`、`:1464`，`isla/src/isarch/exec.rs:4936`、`:5463`、`:5478` | 有限字段 `16`、`8192`、`7`、`11` 和配额 `0/3` 均由夹具主动设置，保留解析及显式行为。若实现把 `on_limit_reached` 改为必填，更新含额度而省略动作的成功夹具，另核对缺少动作的预期行为 |
| `isla/isla-lib/src/executor/tests/review27_tests.rs:89`、`review28_tests.rs:209`、`:473`、`review29_tests.rs:193`、`review30_tests.rs:274`、`review31_tests.rs:313`、`review32_tests.rs:167`、`review35_tests.rs:303` | 保留显式 fork 数、PC 上限和路径深度。它们针对重试、路径计数和线程对照，不依赖缺省有限额度 |
| `isla/isla-lib/src/config.rs:2839`、`:2877`、`:2885`、`:2925`，`isla/isla-lib/src/executor/tests/merge_enumeration_reference.rs:75`、`:112`，`region_merge_tests.rs:2730`、`:2820`、`:4312`、`:4417` | 改通用 `class_cap`、`path_cap` 时，同步生产枚举及参考枚举对「省略即不限」的解释。保留显式小额度、精确边界和截断对照。单 binary 省略预算应断言 `None`，显式 `25000000000` 仍断言生效。初始 corpus 应覆盖后续守卫类仍能产生首个代表 |
| `isla/isla-lib/src/config/region_options.rs:141`、`isla/src/isarch/region_options.rs:190`、`:231`、`isla/isla-lib/src/smt/query.rs:367`、`:400` | 保留 `bool_proof_rlimit=0`、显式 17、非法 `u32` 及局部 `Unknown` 回归。深度 CLI 中的 32、64、`-1` 是显式覆盖值 |
| 候选 `aac06dcc` 的 `isla-lib/src/config.rs:2648`、`isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs:82`、`:91`、`:121`、`:148`、`:218`、`:240`、`:280`、`:326` | 候选合入前改夹具接口，使「功能关闭」与「启用且无额度」能分别表达。保留 `Some(2)` 的超额对照和 Z3 路径。覆盖启用且未设额度时，超过旧 64 的已知集合仍能完整处理 |
| `isla/isla-lib/src/config.rs:2768`、`:3889`，`isla/src/isarch/encoding_slices.rs:683`，`isla/src/isarch/exec.rs:5719` | 保留异常过滤空集合、显式分片配额及旧 `gen` 译码回环的独立回归。若后续移动输出过滤位置，核对 DAG 收集发生在过滤前 |

## 检索与复核方法

- 先读 `specs/GOAL.md`、`specs/project-structure.md`、`STATUS.md`、`specs/TODOs.md`、`specs/ir-workflow.md`、`agents/overview.md`、`agents/findings.md` 和 Isla 局部规则。再以 `rg` 搜仓库 README、规范、议题文档及测试目录，包含未跟踪的当轮 Markdown。
- 主检索词包括 `max_forks`、`max_backjumps`、`max_path_depth`、`max_fork_pct`、`region_step_budget`、`step_budget`、`max_merge_depth`、`max_fragments`、`finite_domain`、`merge_policy`、`on_limit_reached`、`case_quota`、`rlimit`、`class_cap`、`path_cap`、`sample_stride`、`max_output_bytes`、`case_limit`、`truncate`、`take`，以及 `8192`、`8_192`、`16`、`64` 和诊断条数。对命中项用源码上下文复核，区分 `Default`、显式 builder/TOML、夹具数据及日志采样。内联测试一并检查，避免只搜 `tests/` 漏掉配置和 CLI 回归。
- 用 `git rev-parse`、`git ls-tree` 和 `git status` 固定审计版本，用 `git log -G`、`git show 0c985a9f` 核对三项历史上限的去除，用 `git merge-base --is-ancestor` 和 `git grep <commit>` 核对有限域候选。Workaround 只读取相关生效行及 Make 加载入口。全部结论来自静态核对。
