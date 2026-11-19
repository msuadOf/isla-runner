# 节点选择

本机独立scheduler预检返回worker连接结束125、Resource temporarily unavailable，节点离线；已有owner锁由其它controller持有。未绕过锁，已写stop取消四项本机请求（仅首项入队，均未启动）。改用已服务4090的共享controller，追加四项完整输入映射任务；不改其它队列项/配置，不指定preston。所有对照保持T32。无SMT逐路径120秒、包装30秒、外限50秒；默认逐路径30秒、包装40秒、外限50秒。没有新设环境变量。
