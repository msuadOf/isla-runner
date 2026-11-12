# 第81轮：其余17项整数向量独立执行

目标：排除WMVVTYPE，其余用户指定17项各跑一次。每项外限7200秒；单项SMT超时、panic、Poison、unknown_extern或未完成路径只记录该项，不连带取消其他项。资源、OOM、磁盘及驱动／调度器自身故障仍全停。

范围：仅新增实测专用队列、外层驱动、监控和测试，更新T1文档；不修改scheduler、Isla、Z3、冻结二进制、IR或模型配置。保持round9＋atomic／同IR配置／default／path-merging／T32，不加单次SMT设置。

实现路径：现有run_remote没有continue-on-error。用现有--node和单元素--batch为每个clause建立独立run；每节点同时一个controller，上一项完成且确认退出／预约归零后才派下一项。外层驱动汇总17项并区分单项执行错误与资源／基础设施错误；单项problem.json仅留在该项目录。默认调度器规则完全保留。现有remote_driver.py的结果分类及known-slow记录函数复用，不调用其会全停的main。

资源：第79轮已结束，本机内存充足，但另一原语验收占用本机owner，暂只4090与preston。不竞争owner、不减少其他任务预留。保留RSS32GiB／磁盘80GiB／总缓存150GiB；独立节点配置显式20GiB可用内存与OOM计数保护。本机20GiB底线和OOM计数由外层5秒检查。

验证：先测试单项错误后继续、资源及基础设施仍停止、同节点须释放预约后续跑；再用真实监督器和小夹具做错误→成功接续，核对默认停止行为不变。启动核对17项白名单、参数、节点、运行库maps；每5分钟terra只读复核，追加monitor-20261112b.log。结果写round81-int-vector-results.md，慢SMT按实际日志统计位置和最长operation，成功调用无计时如实注明。

未决项：多个不同clause是否出现同一新内部错误位置，只在报告汇总，不据此全停。

验证记录：快速退出夹具6项／2.902秒通过；补充运行中错误夹具（输出错误后继续存活30秒）覆盖原生problem停本项后接续下一项，6项／36.360秒通过。两份日志分别为实测目录round81-driver-tests.log与round81-driver-streaming-tests.log；不作为正式clause性能结论。

实施收尾：VXTYPE完整确认680条，主确认285/347；后续VVMTYPE在派发前owner预检超时，按保留的基础设施规则全停。另VVTYPE取消、14未派发，17项未跑齐；新STOP保留。逐项隔离会为每项重新做owner预检，这是本轮接续的可用性限制，不据此放宽基础设施保护。详见[最终结果](round81-int-vector-results.md)。
