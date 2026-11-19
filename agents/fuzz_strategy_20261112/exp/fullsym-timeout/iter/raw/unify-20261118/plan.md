# 执行计划

目标：按审计仅整改D类，保留默认与无SMT行为，不合入/不push。只在指定工作树写源码与本地证据；最后按brief将报告追加根iter/result.md，原始文本证据复制raw/unify-20261118并同步摘要。

步骤：完成改前审计；先补特征测试并运行；复用现有查询/义务接口下沉模式选择；cargo fmt和区域/去重义务/共享历史/配置限定回归；构建候选；scheduler默认ITYPE基线字节比较，无SMT LOAD基线/候选各30秒，有SMT defer/lazy LOAD候选120秒4090并和冻结基线32次PMP64提交核对；本次diff自查与报告。

预算：默认逐路径30s/包装40s/外限50s；无SMT LOAD逐路径120s/程序30s/外限50s；SMT LOAD逐路径120s/包装130s/外限150s。全部T32，本机/4090，continue-on-timeout和continue-on-error；不设新环境变量，不碰其它分支与共享主控配置。30分钟单步无进展或默认行为变化立即记录并停止。
