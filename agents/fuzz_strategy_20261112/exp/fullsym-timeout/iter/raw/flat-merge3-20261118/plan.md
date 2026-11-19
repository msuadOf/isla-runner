# 平铺合并第三轮：复用审计与设计

用户追加优先：先审计区域核心复用，再判断是否能机械、局部抽取；若需大幅改递归控制流程，则停止实施并交付设计。

范围：只在指定 exp/flat-merge-20261118 树内并入固定 isarch@220d30c1，保留 artifacts/，不依赖其它四个并行分支；不合回 isarch、不 push。报告与证据按简报写在本目录及 iter/result.md。

步骤：1. 记录原状态并解决三处上游合并冲突（保留 strategy 字段、采用上游预算 Option 默认 None）。2. 对照递归与队列的事务、事件、循环、义务、记录与错误分类，写逐项审计与一页设计。3. 根据追加第5条判断抽取边界。4. 只做必要合并验证；若触发设计停止，不补死臂、不启动依赖新实现的性能及 judge 实验。

若可实施：共享核心先红测，再机械抽取、验证 recursive 不变，然后让 flat 只选队列；按原简报进行同二进制 T32、逐路径至少120秒的性能、查询规模和两模式1800秒 judge。

热点：executor/region_merge.rs、executor/flat_region_merge.rs、smt/transaction.rs、smt/deferred_assertions.rs、executor.rs 的 run_loop 和 try_region 交界。未决点：LIFO 保存点如何支持 FIFO 交错片段；跨片段死臂如何仅删本臂事件并恢复 cycles；循环切段与记录/义务如何保留原先顺序。
