# 限定审查

结论：未发现本次合并引入的致命问题，限定回归和默认样本对照通过，可以提交任务分支。

- 相对 6ff879d5 核对 isarch 配置迁移，自动合并的执行限制与策略测试保持新结构；唯一冲突的 CLI 采用新版先克隆、校验、整体发布写法，四字段只更新 solver。
- 检查 SolverConfig → RegionOptions::from_config → isarch 主入口的 SolverOptions。默认四字段 false，第三种依赖约束保留，未改求解或共享历史算法。
- 四字段在旧 region_options、execution_limits 顶层、path_merge、diagnostics 中一律拒绝；不存在兼容别名。已有预算、局部规则、枚举和诊断位置沿用 ae8db4b3。
- README 和 CLI 文档使用新位置；现用 TOML 无旧表。历史 agents/config_layout 和 segdedup 记录按旧版本保留；未把历史快照作为现用配置迁移。
- 真实 check 观察器由动态加载器 --preload 注入，不用环境变量，不改返回结果；默认两侧各实际捕获28次check，LOAD同观察器捕获0次。真实入口覆盖 Z3_solver_check 与 Z3_solver_check_assumptions。
- 原始 verbose 日志的无关逐查询行有 stdout/stderr 交错，后处理改为仅解析所需诊断行；相关诊断均完整。首次路径后处理报错亦未触发重跑实验。
- 一次 resident 测试误筛选得到0项，已核对列表并改用 isarch::resident::tests 实际运行3项；0项筛选不算PASS。
- LOAD 30秒包装结束124，三个scheduler任务均取得退出证据，无残留。保存72个候选均为sail_exception且uncertified；无normal候选、未发布manifest，没有完整DAG或本版本PMP=2 judge签收。

实现与验证边界：历史6ff879d5已通过的PMP=2签收不改署本次合并版本；本轮按简报不重做长测。主线 isarch、父仓库gitlink、Sail/IR和其它工作树未改，不push。
