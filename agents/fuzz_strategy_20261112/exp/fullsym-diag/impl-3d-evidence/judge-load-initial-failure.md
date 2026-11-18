# LOAD三份抽样的首次准备失败

共享daemon的fullsym3d-load-3c-judge在4.598秒／134退出，执行结束已确认。尚未进入样本判定：虽然选bin读入，path_cache::load会先检查manifest列出的所有文件；声明遗漏paths.json和segments.json，命中“缓存manifest声明的数据文件缺失”。

仅补齐文件声明，以新id fullsym3d-load-3c-judge-r1和新cwd重提同三份输入；不改缓存、样本、配置或程序。不把此失败计为模型性能／语义反例。
