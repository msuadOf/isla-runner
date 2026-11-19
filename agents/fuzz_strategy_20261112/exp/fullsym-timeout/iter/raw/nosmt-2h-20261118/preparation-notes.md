# 准备过程与诊断修订

- 首次准备脚本猜错旧task文件名，未提交任何运行；改为匹配实际文件名后通过原生validate。
- 初次定向no_smt过滤使用isla包，仅3项CLI/摘要测试；已补isla-lib no_smt，实际10项通过。
- 补跑命令一度将工作树路径重复拼进CARGO_TARGET_DIR；只中止本次误建cargo，删除该新建错误target后，以正确独立target补跑成功。未改源码。
- 观察器早期checks字段误将21条no_smt_terminated_path累计为check；实际是subrange_internal无法继续。已修复观察器，恢复原观察时间起点并从原始日志重建计数，原始早期行保留。正式统计以原始probe_query_event类型和最终处理表为准，不能用早期checks字段认定SMT查询。

- 默认Python缺少matplotlib；仅向任务专用临时目录安装绘图依赖，未改项目/系统Python依赖或受测环境。图表命令使用该临时目录的PYTHONPATH。
