# 本次差异审查

范围：指定工作树相对 96549e16 的新增差异；未审查或修改历史实现。

- 配置经原有 ExecutionLimitsConfig → ExecutionLimits → TaskState 传递。TOML 与 CLI 共用数值校验；CLI 在 TOML 覆盖完成后写入，非法值不回退。
- 默认 Some(8192) 仍分配原 AtomicUsize，共享与逐轮续配的条件不变；None 不分配计数器、不扣步，不以 usize::MAX 冒充无限。
- 按轮折叠的独立预算也变为 None；接近预算上限才切段的分支在 None 时不会触发。其它合并拒绝、求解义务、路径限时不变。
- region_progress 的实际步数仍由原位置计数；仅真正 StepBudget 错误记录 exhausted。无限预算的逐轮日志明确输出 null 与 step_budget_unlimited=true。
- 既有 TaskState 的显式 usize 测试接口保持零值即时拒绝，也保留调用顺序；用户配置不接受零。
- 新代码无模型名、函数名或位置特判，无预算环境变量，无新增 workaround。
- 定向证据：区域套件最终 118 通过/5 忽略（既有116 + 新增2），查询去重/义务14通过，配置1通过、CLI非法值6项拒绝，fmt/diff与release构建通过。
- 首轮默认栈运行溢出；改用项目既有64MiB线程栈。并行运行的既有诊断统计测试在 started/finished 同步断言失败，串行全套通过；未修改该测试或诊断计时实现。首版新循环夹具未触发目标预算，改用既有可按轮折叠夹具并在每轮增加一万条赋值后验证通过。

未发现本次差异中的致命问题；全域性能与完整clause验收由实验结论单列。
