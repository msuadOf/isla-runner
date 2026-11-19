# 第3e块只读抽检

复用3d冻结程序、IR、场景和完整缓存。初始计划为3c STORE全部66份、LOAD全部60份代表各批量judge；同66份STORE在同一次3a judge中检查，外限90分钟。另从3a STORE缓存class_cap=1导出代表，送入3c STORE反向judge。人工逐条核对具体返回、前后态、terminal及mip差异，并审查3b/3c独立补丁。只写本目录及impl-3e-result.md，不改源码或共享配置，不提交。所有任务经append_queue，回合内等退出。总预算约2小时，未完成如实记载。

执行调整：原代表的mip字段完整性限制使有效批次改为STORE62份、LOAD57份，7份不补值。STORE完整judge按原串行入口完成；LOAD并行T8触及RSS保护后，回到串行T8、45分钟。3a导出35分钟保留1380份完整代表，317份含mip；选64份原样做3c反向judge，外限45分钟。详见preparation-notes.md与各tasks／selection文件。
