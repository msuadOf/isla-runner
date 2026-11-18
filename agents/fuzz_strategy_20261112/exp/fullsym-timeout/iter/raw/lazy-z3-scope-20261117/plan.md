# 延迟 Z3 作用域实施计划

指定干净工作树 `.worktree/isla-lazy-z3-scope-20261117`，分支 `fix/fullsym-lazy-z3-scope-20261117`，基线 a286b00c。不提交、合并或 push；不改基础配置、模型及其它工作树。

1. 只读列出 native 作用域、断言、查询和提交边界。
2. TDD：合成 IR 三轮关系、提前返回完整守卫、查询/出口等价、写出拒绝及符号义务、默认关闭；附嵌套回滚/符号改绑/异常清理。
3. 默认关闭独立开关 ISLA_REGION_LAZY_Z3_SCOPE，仅在 defer 内生效。沿用已有缓冲断言查询接口；延迟臂守卫保留创建时 AST 引用，查询时与缓冲断言一起作为 assumptions 建立，不重放定义。每个条件明确记录 native scope 是否创建，结束按记录配对。
4. fmt、区域与查询去重/义务套件、release；pmp2 两份具体输入开/关 judge，记录未完成项。
5. STORE、LOAD 各开/关，同二进制 T32/4090，程序30s/包装35s/scheduler1m；成本探针均开，无 smt-timeout。
6. 仅斜率明显下降且 native 份额大减才升2分钟；出口成本抵消收益或测试失败即停，不加机制。单步30分钟无进展即停。
