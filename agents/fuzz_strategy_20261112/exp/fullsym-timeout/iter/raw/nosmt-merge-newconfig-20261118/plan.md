# 无 SMT 与内存修复并入新配置结构

目标：将 isarch 配置迁移合入 perf/nosmt-memory-20261118；只在该工作树修改代码并提交合并，不推送、不移动其他分支。

起点：6ff879d5；合入目标：ae8db4b3。唯一文本冲突为 src/isarch/region_options.rs；自动合并还需核对运行时快照和主入口。

步骤：先补新 solver 字段、旧位置拒绝及 CLI 覆盖测试；修复 DTO、快照、CLI 与主入口；同步 README 和 CLI 文档；cargo fmt 与限定区域、去重义务、共享历史、配置、isarch 回归；scheduler 本机默认 ITYPE 字节对照和一次无 SMT LOAD 30 秒探针；审查本次差异并提交合并。

验证预算：默认两项逐路径30秒、包装40秒、scheduler外限50秒；LOAD程序30秒、包装40秒、scheduler外限50秒，T32，缓存未认证。实验不设置环境变量，使用动态加载器指定官方 Z3。现用共享 scheduler 仅管理4090；本轮使用只管理本机的独立前台scheduler，带continue-on-timeout与continue-on-error及本机节点白名单，不影响既有任务。

证据：本树 output/nosmt-merge-newconfig-20261118；完成后按简报复制文本证据到 iter/raw/nosmt-merge-newconfig-20261118，并追加根报告及摘要。历史实验配置保持原版本，不改树外源码或现用配置。
