# 本次增量审查

只审查 fe2c9e08 之上的本次修改，不审历史提交。未启动子agent。

- 默认 SolverMode 为 incremental；native构造、assert、query和模型路径保留，计时在诊断开关开启时采集。模式在架构初始化前冻结，CLI覆盖TOML，非法值拒绝。
- 新模式主native指针为空；Drop显式检查。三类check入口在defer判断之后路由；defer仍返回Unknown，断言义务仍重建入口域证明。guard强制使用已有延迟AST表示，commit／rollback不接触空指针。
- 已发布断言绑定添加时的AST，缓存完整键包含缓冲断言、活动guard和目标；排序去重同Context AST，不依赖回滚版本号；持有引用防止指针重用。Sat独立持有模型，Unknown／超时不缓存，最多16项。缓存不跨Context，也不跨不同Solver。
- 临时查询无push／pop，查询对象RAII释放native，模型引用独立持有。长持久链析构迭代释放，避免递归栈溢出。定义AST和保存点符号表仍常驻。
- public from_checkpoint 和断言义务内部verifier采用冻结模式；检查点诊断文本在专用native构造中生成，不改变生产模式。主solver文本转储明确panic。显式枚举作用域有按需实现，保留深度／事件不变检查与模型归还。
- 已有 witness_eval／native_snapshot／prefix_compact 是增量后端的优化，新模式不使用它们；完整约束求解语义保持，但不能把相同参数理解为相同优化路径。

有限测试通过，尚无完整DAG、全域等价或真实resident两输入签收。性能以本轮数据为准，不建议仅凭去掉push或check次数减少就默认启用。
