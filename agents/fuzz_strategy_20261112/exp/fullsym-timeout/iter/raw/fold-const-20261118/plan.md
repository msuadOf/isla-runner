# 条件恒值折叠计划

只在指定 `.worktree/isla-fold-const-20261118`、`perf/fold-const-cond-20261118`（fc7cc763）实现，不提交、不合入。原工作区已有改动保留；按简报在本目录及 iter/result.md 写报告。

复用 Jump 已求值的 Sym 和 structural_bool；Some 转 Bool，None 保留原路径，不查询 SMT。不设置环境变量，默认关闭，新 TOML 位置为 execution_limits.path_merge。以独立进程合成 IR 验证 defer、普通无 SMT、普通 SMT、skip_branch_checks、关闭及未知条件；先失败再修复。热点为 executor.rs、config/path_merge.rs、config/region_options.rs、src/isarch/region_options.rs 和既有统计/测试。统计总折叠次数及真/假次数，包含尝试后回滚的工作量。

测试完成后构建同一二进制；无 SMT 本机 T32 LOAD/STORE，程序30/120/300秒依次升级，外限分别45/135/315秒。有 SMT defer+lazy 4090 T32 两输入程序120秒、外限135秒。实验通过 scheduler，continue-on-timeout/error；不重启共享daemon、不改其它任务。节点RSS到危险值立即停止；短档已足够判断时不盲目延长。数据好才做 PMP=2 两输入 judge，预计程序900秒/外限1000秒，逐路径30秒；逐字段比较已签收结果。无进展单步30分钟即停。

追加原则已核对：结构折叠在共用 Jump 入口，无新增 no_smt/skip_* 模式判断；Some 复用既有 Bool 单臂执行，None 交回原符号判定入口及统一执行流程。无 SMT 全局认证标记沿用未认证，不因局部恒值证明改成已认证。已同步指定工作树 agents/guides.md 的用户新增原则，不改主工作区源码。
