# 区域合并利用率第二轮计划

目标：在区域利用率工作树合入固定 isarch@fc7cc763，迁移新增配置字段，保留默认区域深度不限、步数预算关闭；不把任务分支合回 isarch，不 push。

范围：仅 `.worktree/isla-region-util-20261118` 源码；此目录保存任务、分析与日志。根结果／状态只追加本任务摘要，保留他路未提交内容。

验证：配置／CLI、区域利用率与无 SMT 交叉定向回归及 fmt、release；不做广泛或重复测试。原缓存集成测试存在共享历史类型不匹配，初次误跑所见错误单独记录，不扩张本轮范围。

实验：同一冻结二进制、真实 LOAD／STORE、T32、本机 scheduler。七项配置沿用无 SMT 基线（no_smt、defer_exit_check、lazy_z3_scope、witness_eval、progress、probe_round_cost、probe_query_timings），仅位置迁移；两个证明延后候选关闭。深度16／不限 × 步数8192／-1，先120s，再视热点覆盖升300／600s。程序预算逐路径；墙钟包装为程序窗口+10s，scheduler外限+30s。80GiB scope、RSS达到70GiB取消，单步30分钟无进展停止。产物均未认证候选。

报告：根尝试成功率、normal／SailException终态每分钟、RSS、区域／事务深度分布、nesting_limit 与 incompatible_state细类及位置；有数据即可停止升级。源码提交仅在任务分支，Git整合前重看差异。
