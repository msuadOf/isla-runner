# 无 SMT 两小时长测计划

只读运行 merge/no-smt-20261118@36c5ae6a；不改源码、模型、基础配置，不做 Git 写操作。

1. 在原独立 target-port-no-smt 新构建 release；限定回归核对区域120、共享4、去重义务18、no_smt 10、CLI5、cache7、summary3、既有缺IR失败7。
2. 默认小编码 ITYPE/0x00000013 对照 isarch@bd10b9de 冻结构建，样本逐字节比较。
3. scheduler 前台有限批次，本机同时 LOAD/STORE 各一次，T32。程序逐路径7200s，包装7260s（TERM后5s），scheduler7500s；每路scope80GiB、swap0，不设置MemoryOOMGroup；轮询RSS80GiB。
4. 观察scope、原始日志及队列。70GiB即用原生逐项cancel；失联或证据足够时提前收尾。除5–10分钟进度分析外，短周期内存采样避免越过停止线；本回合内持续观察，不设定时任务。
5. 如探索结束发布缓存，实现/使用TraceReader只读离线抽64条并普通Z3认证；未完成则报告推进曲线、原因和可外推程度。
6. 核对退出、OOM与遗留，原始数据保留本目录，向result.md追加中文章节。

配置仅新建实验副本：当前基础配置加简报指定7开关；scheduler配置副本仅指定本批RSS轮询80GiB，保留原节点/CPU准入。这样不影响其它会话。
