
## 有/无 Z3 逻辑统一

2026-11-18 收尾：**完成审计、20处主流程判定下沉和有限行为对照；保留1处D，未扩大结构剪枝范围，未签全量准则达成，不合入。** 指定分支 `refactor/smt-nosmt-unify-20261118`，实际起点 `6faf20b7`（相对 `fc7cc763` 只有指南文档）；全部源码改动留在 `.worktree/isla-unify-20261118`，未提交/合并/push。其它工作树和原有未提交改动保留。

### 审计和整改

改代码前用brief原式检索 `no_smt\(|branch_checks_skipped|skip_branch_checks|skip_bool_proofs|no_smt_keep_bool_proofs`：79行，生产60、测试19。后续查漏把 `.no_smt`、`keep_bool_proofs` 字段访问及模块声明一并列入：**105行，生产79、测试26；A判定16、B认证/诊断4、C配置37、D主流程21、E模块声明1**。逐处包含原文件行号、函数、判断和整改方案；计数按匹配行而非单行词数。

- [改前逐处审计](raw/unify-20261118/audit-before.md)、[扩展清单及剩余项](raw/unify-20261118/audit-complete.md)；整改后原式61行，不能仅按模式词减少声称所有流程已统一。
- 复用 `SmtResult`、`dedup`、`deferred_assertions` 与完整查询；没有新建合并器或化简器。可选判定返回 `Option<SmtResult>`：`None`表示未知、未查询、未认证；`Some(Unknown)`表示实际查询不确定，继续报错/拒绝。去掉臂关闭处伪装的Sat，分支/出口/构造子/初态/编码/终态统一消费可选结果。断言在一个入口决定立即检查或登记义务；必需查询拒绝及布尔证明开关仍走原实现。
- **剩余D一处**：`region_merge.rs`原541行的候选帧复制，改为能力谓词但依然按是否验证选择复制帧/使用原帧。若彻底统一帧所有权，会改变复制成本和回滚策略，本轮不扩成内存/所有权改造；没有把改名记作消除。
- **普遍结构优先剪枝未实施**：改前特征证明，skip/defer连符号形式的false也保留为完整守卫候选。把 `structural_bool` 插到所有分支前会改变无SMT行为，与本轮“固定现有行为再机械整改”冲突。继续复用既有结构安全检查/具体化，不扩大剪枝范围；严格指南的全量达成仍待单独处理。
- 诊断变化明确记录：无SMT根出口现在通过统一接口，新增 `obligation/exit_check` 阶段，结果为null；本次444条阶段结束事件均未作查询，不能当成认证。未发现已测默认样本变化。

实现补丁及范围见 [implementation.patch](raw/unify-20261118/implementation.patch)、[自查](raw/unify-20261118/review.md)。

### 验证和预算

先新增3项改前特征测试并实际通过，再重构；最终加1项区分未查询候选与真实Unknown并保留义务的回归。`cargo fmt`/`cargo fmt --check`/`git diff --check`及release isarch构建通过。

| 验证 | 结果 |
| --- | --- |
| 区域 | 122通过、5忽略（基线121加本轮1；本树没有平铺分支新增至137的测试） |
| 去重/义务 | 原18及本轮3，共21通过 |
| 共享历史 / 配置 | 5 / 66通过 |
| 原语 / 查询资源边界 | 10 / 13通过 |
| isarch配置CLI / 主入口 | 5 / 27通过 |
| 新增特征及可选Unknown | 改前3、最终4通过；与上述测试有重叠，不能相加 |

误用 `executor::tests::region_loop_merge_tests` 与 `--bin isarch region_options::` 各筛出0项，**不计PASS**；真实循环测试已嵌在region_merge_tests内，CLI改在 `--lib` 下运行。首次从根目录cargo调用未加载工作树构建配置，在测试运行前取消，随后从指定树构建；不冒充失败测试或性能数据。[测试清单](raw/unify-20261118/lib-checks.json)、[最终去重](raw/unify-20261118/dedup-final.log)、[最终特征](raw/unify-20261118/tdd-final.log)。

所有实验通过scheduler，T32、原冻结 `rv64d.ir`，不新设环境变量，不使用preston。本机另一主控持有owner锁，首项未启动即取消、其余3项未入队；改用4090共享主控，未绕过锁或改他路配置。默认逐路径30s/包装40s/外限50s；无SMT逐路径120s/程序30s/外限50s；有SMT逐路径120s/包装130s/外限150s。均带continue-on-timeout/error。详见 [任务与版本](raw/unify-20261118/provenance.json)、[节点决策](raw/unify-20261118/scheduling-decision.md)。

| 对照 | 整改前 | 候选 | 结论 |
| --- | --- | --- | --- |
| 默认ITYPE / 0x00000013 | 48,945字节；真实check28 | 48,945字节；真实check28 | samples.jsonl逐字节一致，双方退出0 |
| 无SMT LOAD，30s | check0；69异常候选，全部uncertified | check0；77异常候选，全部uncertified | 双方观察器ready，无正常终态；零真实查询及认证边界保持 |
| 无SMT区域分布，最终累计快照 | success24811 / region_escaped617 / state_effect74 | success25113 / region_escaped630 / state_effect76 / exit10 | 成功占比97.2904% / 97.2279%，差0.0625个百分点；短窗口接近，不能据此证明逐路径相同 |
| 有SMT defer/lazy LOAD | 历史fc7cc763：PMP64成功提交32、最远64 | 成功进度32、提交事件32、最远64 | 与整改前数量一致；scope峰8.727GiB，历史8.059GiB，OOM均0 |

无SMT RSS采样峰1.920/1.938GiB；只作短窗数据，不签内存收益。候选有SMT共12终态（2正常、10异常），包装限时124；历史SMT对照有RUST_MIN_STACK等基础设施环境，本轮按brief不设置，因此不签精确耗时/内存等价。两项无SMT均按30秒包装退出124；这些是预算窗口结束，不是complete/PASS整条clause。数据见 [comparison.json](raw/unify-20261118/comparison.json)，历史参照仍归 [基线回归核对](#基线回归核对)。

### 收尾及未验证

5项实际执行全部取得退出凭据；五个scope均inactive/dead、监督进程和进程组不存在，OOM0。本机入队的1项确认取消且未执行，无本任务在途；共享4090主控继续服务其它会话，不停止共享主控。[退出凭据](raw/unify-20261118/exit-audit.json)、[远端复查](raw/unify-20261118/remote-exit-check.json)。

未运行完整DAG、STORE、PMP=2新版本judge或全域等价验证；没有修改IR、模型或现用配置。20处下沉及本轮有限行为门可供review；剩余帧所有权差异和结构优先范围需要另行设计/行为签收。本轮依brief不合入。
