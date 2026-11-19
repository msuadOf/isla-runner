# 有限验证

受测基线 fc7cc763，perf/ctor-unpack-20261118 未提交本次增量。官方 Z3 5.4.0；cargo release，独立 target-ctor，-j8，编译器链接官方Z3路径；运行参数与样本配置另见任务清单。

1. TDD诊断红测：新快照方法不存在，E0599；同时测试位向量写法有E0308，后修正为仓库SMT表达式表示。
2. 最小复现＋快照两项通过：符号if只产生A/B，C臂普通分支查询UNSAT；defer执行解包得到原No possible错误。
3. TDD候选红测：提交死臂、无SMT验证方法不存在，E0599。实现后自证反例与矛盾守卫两项通过。
4. 最终 `cargo test --release -p isla-lib --lib constructor_ ... -- --test-threads=1`：17通过，0失败，1061过滤；包括本次6项（配置、区域覆盖/返回差分、最小复现、两项义务、快照）及既有构造子回归。周期计数修补后同命令仍17通过。
5. 最终release isarch构建、cargo fmt --check、git diff --check通过。已有编译警告保留。

未加--lib的一次命令先被继承的path_cache_golden夹具Arc字段类型不匹配阻塞；没有修改夹具、没有把它记为通过。未跑完整make solve、全域等价或PMP judge。原始构建/测试日志及冻结程序留在指定工作树output/ctor-unpack-20261118中；根raw只保留处理结果和Markdown。

## 版本修订

上述17项通过及5分钟实验对应冻结v1。收尾新增符号重定义反例：v1误返回UNSAT，定向测试实测FAIL；v2以新鲜定义固定记录时的守卫。最终18项及release构建正在验证，完成后在最终报告明确记录；不把v1性能或17项记录转署v2。

最终v2结果：18通过、0失败、1061过滤，0.40秒；release isarch、fmt与diff检查通过。按已知v1整体收益未通过的结果，保留默认关闭，不重复扩大实验；v2性能明确待复验。

文档收尾：主报告与raw报告的相对链接、15项退出确认及受测/最终版本说明已核对；根仓原有dirty内容保留。
