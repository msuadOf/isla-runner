# 无 SMT 生成 DAG 实施计划

目标：依次试验两个独立默认关闭开关与全局无 SMT 模式；所有候选保留守卫，未认证结果不签完整 DAG。

范围：仅 `.worktree/isla-no-smt-20261117` 的通用 SMT、执行器、isarch CLI／缓存与必要文档；不改模型、基础配置、其它工作树，不提交／合并／push。基线 `96549e16`，分支 `fix/fullsym-no-smt-20261117`。

1. TDD 添加开关隔离、未证 SAT、原始表达式与合成 IR 守卫测试；实现阶段一，跑区域与去重义务套件、fmt、release。
2. scheduler 本机单项串行，LOAD／STORE 基线、仅 a、仅 b、a+b，T32／30s 程序路径预算与墙钟、包装35s／scheduler45s，64GiB scope。数据不足才120s、300s。
3. 阶段一出数据后实现全局无 SMT：必需检查先结构推理，否则显式假定安全；宿主具体化障碍分类终止；断言义务不认证；候选缓存标记 uncertified，维持原完整性判据。
4. 同配置基线与无 SMT 逐级30s／120s／300s／600s，数据够或内存保护触发即停；有终态且仍有收敛希望才30–60分钟。记录检查数、64轮提交、根区域结果、终态、假定安全与阻塞源码、RSS、缓存与表达式规模。
5. review 本次改动，追加 result.md「无 SMT 生成 DAG」，同步摘要。报告区分实现、有限验证、完整DAG未验收与未做的离线认证。

选择：CLI 开关，不新增环境变量；Config／Context携带选项，测试可独立配置，实际启动在加载IR之前一次设置。仍使用 Z3 AST 后端，零check不能等同于零Z3成本。沿用既有 deferred assertion 与缓存接口。原步数预算不改。

用户追加：第三种采用 --no-smt --no-smt-keep-bool-proofs，只恢复现有BooleanProof入口（含range_subset），不恢复General／RangeProof、分支、臂/出口、断言与终态认证；同为uncertified。阶段二每条clause比较基线／全关／仅保留恒值证明，30秒起步，按相同预算阶梯。

## 收尾

2026-11-18按内存停止条件结束：26请求／22实际执行／4未启动取消；LOAD全关零check仍115.489s触64GiB scope OOM。最终实现与有限回归完成，全部默认关闭、未提交；完整DAG目标未达，第三种长档／STORE长档／离线不可行比例未验证。报告与证据已追加到iter/result.md，状态已同步，无在途进程。
