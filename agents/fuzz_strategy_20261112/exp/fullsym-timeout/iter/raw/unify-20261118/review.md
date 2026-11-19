# 本次差异自查

范围仅为本轮13个文件的diff；没有评审历史提交、没有其它分支的代码重排。

- 检查所有新增可选结果的消费者：None只表示未查询候选；Some(Unknown/Error)沿旧调用点传播，Some(Unsat)才剪死臂；义务检查含义相反，Some(Unsat)证明无失败义务。
- 分支和臂继续复用dedup证明版本；skip/defer不登记knowledge.both/sat或伪造求解模型。必需查询入口继续拒绝no_smt；keep_bool_proofs例外只限原布尔证明。
- 乐观/悲观断言共用defer_symbolic_assertion；完整守卫、前序域、失败义务继续走原deferred_assertions，具体false继续立即停止臂。
- 编码验证重放仍用同样的完整checkpoint；Config::new继承主入口全局SolverOptions。没有弱化输入/退出约束或修改模型、配置默认值。
- 保留D一处：candidate_frame的模式相关复制/恢复；只是改用能力谓词，不能算消除。普遍结构优先剪枝也未实施，以免打破改前特征行为。报告明确不签全量准则。
- no_smt统一出口多了result=null的诊断阶段，实测444条阶段结束事件；不是真实check，也不应称为已验证。
- 有限验证未见致命问题；按brief不合入、不push，不把部分探索推成完整DAG或全域等价。
