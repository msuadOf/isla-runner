# 本轮局部自审

范围仅相对指定 `ef1fc4e1` 的五个源码文件及本路离线工具；不评历史功能，不提交。

- 慢查询诊断继续由已有CLI显式启用；未启用时在OnceLock读取后立即返回，不读取/proc、不调用getrusage。CPU复用已有timing::thread_cpu_time（CLOCK_THREAD_CPUTIME_ID）。RUSAGE_THREAD及/proc RSS为Linux诊断路径。新开关不使用环境变量。
- 资源结束采样在导出/统计读取之前，避免把本条SMT文本重建计入check。RSS为全进程值，可被其它线程改变；上下文切换、缺页只取当前线程增量。新增用户/内核分账，避免把内核锁自旋当作公式求解。
- 补main_solver与uses_region_solver只用于识别，不改变solver选择。RegionQuery只扩大一个字段至父SMT模块可见，没有改变生命周期/断言。
- `--smt-check-concurrency N`缺省不设限；正整数参数启动前初始化一次，许可以RAII释放。全部三类原生check入口限流，model_eval不占许可；不改变断言、assumptions、模型读取及结果处理，无模型名/位置特判。许可等待计入路径SMT墙钟统计；operation watchdog拿到许可后才启动。它可能积压/饿住等待者，不能默认接纳为通用性能方案。
- 一项真实线程CPU/RSS测试、并发许可阻塞/唤醒及非法0测试先红后绿。初始区域测试未设置既有RUST_MIN_STACK而栈溢出，保留原日志；64MiB设置补验116通过/5忽略。并发候选后116/14再验通过，最后仅加用户/内核诊断字段并8项dump复验及release。
- 离线API沿用ctypes，CDLL释放GIL；各线程独立RC Context，进程组fork前不创建Context。五轮分开重建，已返回结果逐条保存，Unknown只算删失。共享Context不能并行check；补充组在整个API区间取得同一Context锁，只作真实串行参照。解析一次并持有完整AST，不反复声明相同枚举。
- 逐条push对照在新solver上按导出断言顺序push/assert，再check；不声称恢复了未导出的历史check/lemma。先装入的辅助solver仅用于解析/持有AST，setup单列，check计时不能代表全部组装成本。
- 分配器环境只在离线诊断launcher使用。atomic getter库只读既有候选；生产安装、Z3源码、其它工作树及基础配置未修改。在线候选仍加载同一官方库。
- 压力进程逐4KiB触碰32GiB匿名页并保留，另持续分配触碰64MiB，记录压力进程RSS。4090仅62GiB内存，因此保守选择32GiB、scope56GiB；启动前检查至少52GiB可用。进程由程序finally或scheduler进程组一并收尾。
- scheduler仅本路提交/取消；任务JSON写读竞争造成一次未启动退出，后续冻结文件再用现有append_queue。所有实际运行版本以state里的冻结manifest为准，不能用后写本地文件覆盖原尝试的provenance。

最终补验：最后一次诊断字段变化后的同源116区域（5忽略）及14去重义务再次通过，证据closure-region.log／closure-dedup.log。既有executor/merge_parallel.rs使用Mutex+Condvar+RAII管理枚举线程预算；本候选沿用该模式，但枚举预算至少16且覆盖worker生命周期，不能直接用于可设为1的SMT check许可，混用还会嵌套等待，因此只在z3_timeout调用边界维护独立计数。
