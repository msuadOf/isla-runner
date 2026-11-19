

## 平铺合并第三轮

**按用户追加第5条停在设计阶段：复用审计与共享核心设计已交付，共享引擎重构、死臂补全、统一口径重测与PMP2签收尚未实施。不建议合入。** 当前FIFO队列与递归的保存点、死臂撤销和循环完成条件不同，统一它们必须改动递归的挂起／恢复及事务协议，已超出“机械、局部抽取”的本轮边界。

### 版本与已经完成的工作

指定 `.worktree/isla-flat-merge-20261118`／`exp/flat-merge-20261118` 内完成合并提交 `f0f916bf`，父提交为 `76235a36` 与固定 `isarch@220d30c1`。三处冲突保留strategy／ordered_events，采用上游 `DEFAULT_REGION_STEP_BUDGET: Option<usize> = None` 与不限区域深度默认值；CLI帮助同步。`step_budget=-1` 时，两实现均不创建预算计数器；**有限预算下flat没有递归的只读逐轮续配及预算切段**，未伪装成已对齐。

没有引入其它四个并行分支，没有新增平铺死臂实现或修改默认递归算法。原artifacts与其它工作区内容保留；未合回isarch、未push，父仓gitlink未移动。

完整[复用审计](raw/flat-merge3-20261118/reuse-audit.md)逐项列出执行、汇合、出口／义务、死臂、循环、预算、见证、记录、事件与分类的共用／重复／缺失情况及行数；[一页设计](raw/flat-merge3-20261118/design.md)说明共享片段状态、核心输出与两个组织者的边界、实施顺序和验收门。计数以合并解决树为准：region_merge.rs 2123行，flat_region_merge.rs 426行，普通execute_region 161行，循环execute_loop_region 425行；功能范围可能重叠，不把全部行数都称作重复。

### 复用审计的关键结论

- **已经共用**：真实run_loop、finish_region／merge_states、fold_exit_frontiers的重编号和折叠、promote_initials、根try_region的义务与出口认证／提交、底层check_sat_for_arm与witness_fast_sat。不能把flat说成完全没有见证快路或根出口检查。死臂判定和处理尚未在两组织者间共用；本轮没有新增这部分代码。
- **仍是两套协议**：recursive逐臂创建有守卫保存点，成功提交、失败回滚；flat只持根保存点，用临时完整守卫在FIFO片段间切换。前者的commit_dead_transaction会恢复声明表、cycles、义务和事件，后者没有相同的可回滚逻辑臂。
- **跨片段死臂需要重新设计所有权**：A写a、B写b、A后继死亡；对A起点删连续后缀会连b一起删除，不删则泄漏a。现有discard_transaction_effects_since只表达连续后缀；直接对flat根调用commit_dead_transaction会撤销整个区域。
- **循环不能只换容器**：递归的single_work、exit_spine、arm_start、exit_prefix、largest_round与return_guard一起决定完整轮、续配、查询前缀压缩及切段；FIFO须将这些DFS脊柱条件改成显式依赖完成条件。主要影响425行循环组织逻辑和事务／run_loop挂起交界，超出搬函数。
- **策略还改变支持域**：flat的prepare_states独自裁剪槽位并在无序模式排序读写足迹，递归merge_states不读ordered_events。把排序推广给recursive会改变其既有行为，不能在要求“递归不变”时静默实施。

推荐后续以统一逻辑事务与循环依赖状态为新的实施边界，共享核心保管判定、死亡撤销、预算、出口和记录；组织者只选下一片段和保存等待关系。仅机械搬已有共用函数不能满足追加要求，继续单独补flat也不能满足要求；本轮未采用这两种方式冒充完成。

### 上游合并的有限验证

命令均在指定树内执行，源码为f0f916bf的同一解决树；无新环境变量开关。完整日志与命令见[validation.json](raw/flat-merge3-20261118/validation.json)。

| 检查 | 实际结果 | 适用边界 |
| --- | --- | --- |
| `cargo fmt --check`、工作树／暂存diff空白检查 | PASS | 合并解决树 |
| `cargo test -p isla-lib --lib smt::dedup::tests -- --test-threads=8` | 19项通过 | 公共去重／义务库内测试 |
| `cargo test -p isla-lib --lib shared_history -- --test-threads=8` | 5项通过 | 共享历史 |
| `cargo test -p isla-lib --lib config::tests -- --test-threads=8` | 56项通过 | 配置解析 |
| 未限定--lib的region_merge筛选 | FAIL，退出101 | path_cache_golden集成测试的Vec／Arc类型不匹配，10处编译错误；夹具文件在两个父提交间无差异；未扩展本轮范围修它 |
| 库内完整region_merge筛选 | FAIL，退出101／SIGABRT | loop_iteration_frontiers_finish_sixty_four_rounds_in_one_region栈溢出，不能签区域137项全过 |
| 排除sixty_four_rounds后的有限复查 | FAIL，退出101／SIGABRT | loop_iteration_frontiers_nested_call_preserves_complete_relation仍栈溢出；保留原失败，停止继续扩大／重复测试 |

栈溢出发生在现有循环测试，未修改这些测试或默认递归循环主体；**未在合并前版本用相同进程栈重新复现，不能确定是既有资源问题还是新默认带来的影响**。不使用环境变量增栈绕过，也不声称递归行为已经验收不变。

### 性能与语义签收状态

设计停止发生在共享核心实施前，不能用旧程序重测来代替目标候选；本轮未提交scheduler任务，未构建新release程序。

| 必需验收项 | 本轮结果 |
| --- | --- |
| 默认小样本逐字节一致、recursive／defer＋lazy／120秒LOAD PMP64保持32次提交 | 未执行，不能移署旧PASS |
| LOAD／STORE、PMP64、同程序同输入T32、三组织配置 | 未执行；逐路径120秒、程序120／包装130／外限150秒为后续预算 |
| PMP64提交次数及首末时间、根结果分布、flat_dead_arm降至接近0 | 未测；旧flat_dead_arm仍存在 |
| 分来源终态与正常／总终态每分钟 | 未测；需保留“成功合并＋曾回退”的混合来源，不能误当互斥两类 |
| 真实查询线程秒、range_subset次数／耗时、RSS斜率 | 未测 |
| 同位置真实查询断言数／AST规模对照 | 未测；共享solver积累导致慢查询的归因尚未确立 |
| PMP2两输入，有序／无序各1800秒程序／1900秒外限，逐字段比对owed参照 | 未执行，未签收 |

用户指出的3342／154约21.70倍为旧数据，存在逐路径30秒、支持域差异与回退普通执行等混杂；不把它记为本版本结果，也不将全部差距归因共享solver积累。

### 停止依据、风险与交付

直接依据追加第5条：“如果重构需要大幅改动递归实现（超出机械抽取），先停下写设计，不要硬改。” 本轮选择停止并交付共享逻辑事务／循环依赖方案；没有要求用户实时答复，没有继续危险改造或耗费长实验资源。区域回归栈溢出另记为未解决风险；未签完整DAG、全域等价、有限样本语义或性能收益。

全部本任务测试进程已退出，新模型实验请求0、在途0；既有共享controller继续服务其它会话，未暂停、重启或清队列。[来源记录](raw/flat-merge3-20261118/provenance.json)／[退出记录](raw/flat-merge3-20261118/exit-audit.json)。下一步选择与推荐见[设计](raw/flat-merge3-20261118/design.md)，本轮至此结束。
