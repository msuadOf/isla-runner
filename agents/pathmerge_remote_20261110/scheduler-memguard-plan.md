# scheduler 单任务内存保护（2026-11-12）

目标：取消节点20GiB底线／全机OOM计数导致的全局内存停止；RSS及scope OOM只结束该job。真实执行错误、磁盘／缓存和其他既有保护不放宽。节点可热更 memory_guard（none／systemd-run）与 rss_limit_bytes；scope模式在新attempt启动时固定，正的RSS上限可传给已有scope。

实施清单：
- [x] 4090、preston无害探针：64MiB scope运行短Python，读memory.max、memory.swap.max和memory.events，两节点均成功；不实际触发OOM。
- [x] 必要单测先行：配置及热更、命令包裹位置、scope OOM证据、纯RSS不全停但真实错误优先、低可用内存仅诊断。
- [x] scope只包裹timeout内的isarch／loader，原监督器留在scope外取得退出证据；根据本scope的memory.events或Result=oom-kill判断，不以全机OOM计数或任意137退出冒充RSS。
- [x] 本地及远端共用worker内实现，scope OOM后清理本scope剩余进程，纯RSS不生成全局stop，最终结果为rss_resource_terminated；scope不可用不静默降级为无保护执行。
- [x] README说明新规则、热更生效边界和earlyoom可选安装／会影响他人；不自动安装。
- [x] 一次全量pytest，报告；只提交本轮scheduler文件到master，不提交其他已有dirty内容，不改Isla／Sail或历史实测工作区。

注意：两个节点的systemd版本不识别MemoryOOMGroup属性，因此只使用用户要求的MemoryMax／MemorySwapMax；通过scope专属OOM证据及定向kill清理剩余进程，不引入该不兼容属性。测试依据、限制及提交SHA写入scheduler-memguard-report.md。

完成：master fdfbf6ca，仅16个scheduler文件；全量193项通过，收尾核心5项通过，报告见scheduler-memguard-report.md。
