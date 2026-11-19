# 臂内执行错误叶子对照：准备与预算

基线/候选使用同一份本任务最终 isarch-final，仅切 execution_limits.path_merge.arm_error_leaf。基线IR与平台配置沿用ctor-unpack；移除旧defer_ctor_unpacks与ctor_unpack_dir，不修改任何基础配置。T32；本机no_smt=true，4090 no_smt=false且defer/lazy开启。不新增环境变量。

默认daemon已退出125；复用现存两个controller，不新起/关闭/重启任何controller。本机队列为ctor-unpack树output/ctor-unpack-20261118/scheduler/queue.json；4090队列为根raw/ast-simplify-20261118/scheduler/queue.json。二者均watch-queue并开启continue-on-timeout与continue-on-error。仅通过既有append_queue追加本任务唯一ID，取消也仅限这些ID。

先本机四项30秒对照；程序/采样器总限30秒、包装35秒、scheduler外限60秒。确认没有OOM/致命错误，再提交120秒四项（包装125秒、外限145秒），最后300秒四项（包装305秒、外限325秒）。4090有SMT四项120秒（包装125秒、外限145秒）。程序的--timeout与采样器预算均设置相同秒数；RSS采样24GiB提前结束，scheduler保留既有scope保护。阶段结果不足不提前升级；不跨节点比较加速比。

输出检查退出证据、scope OOM/RSS、MERGE_STATS最后快照的incompatible_state与成功率、总/正常终态每分钟、execution_error失败叶子与来源（映射IR文件表至Sail位置）。总终态单列正常/Sail异常/执行错误，保留与旧ctor报告可比的正常+Sail异常口径。

待主agent通知isarch-final就绪后才提交。两输入judge只在数据好且主agent明确性能门通过后运行。原PMP2输入为raw/lazy-pmp2-judge-20261117/inputs/judge-input-complete-r4.jsonl；配置pmp2.toml/base-frozen.toml；参照raw/owed-verify-20261118/local-work与4090-work的judged.jsonl及local-summary.json。不会因为哈希变化判断输入无效。

用户后续要求确定性优先：能由structural_bool判死的臂直接丢弃；只有不能确定的才保留no_smt失败叶子/SMT延迟义务。分析单列arm_error_leaf的action=structural_dead/retained/deferred计数及位置，不把结构判死当成保留叶子。

## 实际执行与阶段门

首轮 r1 共八项，两个开启侧触发 Fork 元数据不变量。保存退出凭据后重新构建 v2，并重复首档。正式 r2 共 16 项，本机逐级 30/120/300 秒，4090 120 秒。五分钟程序限时 300 秒、包装限时 305 秒、scheduler 外限 325 秒。脚本保留原始子进程退出码，预算点结束用包装退出 0 表示。

PMP=2 语义门要求五分钟窗口不能出现任一指令正常终态吞吐明显下降。STORE 正常终态每分钟 281.21→212.31，未达到该条件。保留已有两份输入和参照，这轮未调度 judge。

正式对照使用合并前 v2。完成全部调度后按用户追加要求提交 WIP、合并 isarch，再做合并后定向复验。
