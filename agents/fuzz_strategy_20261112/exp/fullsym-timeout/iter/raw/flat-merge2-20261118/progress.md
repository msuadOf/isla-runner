# 本轮恢复入口（收尾时由结果报告替代）

源码已在指定工作树 `exp/flat-merge-20261118@76235a36` 合并提交；两父为 4ef44861 与固定 isarch@fc7cc763。没有合入 isarch，没有 push，工作树仅原有未跟踪 artifacts。固定二进制在任务树 artifacts/isarch-flat2-final，源码提交与二进制构建增量一致。代码已停止修改。

最终限定测试：区域137通过/5外部IR专项忽略（flat2-regions-signoff.log）；config55、region_options1、dedup18、共享历史5、limits31、isla库CLI1，fmt/diff/release通过。初次无--lib误编译继承的path_cache_golden，10个Arc接口编译错误如实保留；有效库测试随后完成。初期红测未初始化RETURN错误不计功能红测；独立四出口实际红测4路径而非1，修正退出前沿死局部值后PASS；额外父分支域与无界预算回滚测试PASS。

scheduler复用现有 `raw/ast-simplify-20261118/scheduler/queue.json` 的前台controller，continue两项已开。不得关闭共享controller或他路任务。已追加本轮14请求：六个30s、六个120s、两个judge。各批完整JSON和提交前预算在本目录；全部T32、4090、既有32GiB scope；不设置任务环境变量。程序30/120秒的外限50/140秒；judge程序900、外限920。程序包装5秒收尾。

收尾流程：运行 collect.py 读取各自state并rsync实际任务日志（可能>10秒，用工具session等到完成）；analyse.py刷新tables.json；analyse-judge.py对judge输出与owed-verify本机逐字段比较。judge语义门不要求记录编号/guard向量/路径签名相同，只要求两输入接纳和完整Sample状态及唯一后态。等待本轮全部execution_confirmed退出，取远端scope inactive和PID/进程组不存在证据，不留下在途。完整任务cwd均在任务树artifacts/experiments。

目前30秒六项全部124/OOM0。LOAD120秒三项也124；正常85/350/375，checks4239/12377/11093，线程秒154.01/3341.86/3275.95，峰3.03/2.24/2.25GiB，PMP64提交均0，has_back_edge计数0；flat未观察真实flat_loop_iteration_fold，flat_dead_arm拒绝仍多。全部终态都既有合并记录又继承过根拒绝，不能把终态数归因为纯平铺收益。120秒有逐路径30秒Timeout，不能写无执行错误。STORE120秒及judge尚待收齐；按数据够停在2分钟，不需要5分钟，除非新数据推翻结论。

尚须：完成两项judge并处理结果；退出审计；报告追加iter/result.md「平铺合并第二轮」（先结论后证据、支持/拒绝、风险推荐、未验证）；同步iter/status.md、topic status、specs/TODOs.md、STATUS.md、docs/RESULTS.md、agents/findings.md。根仓原本大量dirty，不提交/覆盖他路内容。版本与测试摘录在provenance.json；源补丁与准备失败都已保留。不要把有限PASS说成完整clause/DAG/全域等价。

14:02：12性能任务均124且退出确认；有序STORE120秒normal322/总327/check11811/3306.164线程秒/峰2.560GiB。两judge排队中：无序从约13:48开始，14:02仍探索6661路径、RSS6.05GiB；按900秒限时等待。collect.py已加-L拷贝实际输入、judged.jsonl；analyse-judge.py、audit.py、render-report.py和待追加report-section.md就绪。最终有效区域137/5，config55+RegionOptions1（不要写66），其余统计见provenance。

14:15：无序judge已900秒退出124，scope峰6.3217GiB、无OOM/panic；末快照7167路径、42活动任务，无保存完成/判定报告/输出/完整DAG。有序judge约14:03开始，14:15仍探索5365路径、RSS5.46GiB，约3分钟后应限时退出。已退出13请求scope inactive、无PID/进程组，最后1请求待终审。完整性能12行在comparison.json；report-section.md性能表与根结果分布已填，PMP@76精确死臂计数已追加。还须等有序完成，collect、analyse-judge、audit，再把报告追加iter/result.md并同步各状态。源代码不要再改，主分支/根gitlink不要动。

14:20最终：两judge均900秒124且未进入判定；峰6.322/6.321GiB，末快照7167/6867路径，0输出，不签语义。audit已14/14确认、无PID/组、scope全inactive；报告已追加result.md并同步STATUS/TODOs/iter/topic/overview/RESULTS/findings。还须最后检查链接、占位、文件状态和原始数据无二进制，随后简短最终回复源码commit及报告。
