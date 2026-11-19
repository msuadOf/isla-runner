# 合并历史共享：按OOM停止收尾

指定caa1b084工作树中完成通用共享候选，11文件／661行增删，无新开关、事务语义未改，不提交／合并／push。4项新TDD、区域118／去重义务14／转储7／配置59／CLI3／path-cache7通过；执行入口76通过、同基线7缺IR失败，fmt／release／补丁反向核对通过。

最终100秒LOAD同配置T32／64GiB：91–93秒RSS11.082→7.852GiB，记录clone采样2.319GiB／22.03%→未观察到，64轮提交两侧均32，正常终态0、无完整DAG。

关键PMP=2两输入judge在恢复3683条路径后、判定阶段触96GiB scope OOM，0行输出／无完成报告；语义未验收，无可比较后态或语义反例。按brief不再扩大运行。8请求全退出、进程组空，无本路遗留。下一步推荐单独处理resident按路径／有界批次恢复判完释放，再复验两输入；本轮未实施。

详见[报告](../../result.md#合并历史共享)、[实施前设计](plan.md)、[补丁](shared-merge-history.patch)、[语义门状态](semantic-comparison.json)、[退出审计](exit-audit.json)。
