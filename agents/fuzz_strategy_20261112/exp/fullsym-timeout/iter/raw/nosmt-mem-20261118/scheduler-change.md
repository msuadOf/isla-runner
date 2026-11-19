长测首请求因另一个有限批次持有本机 owner 锁而未启动；通过 reload.py 取消本任务排队项，再由 append_queue.py 将同一任务接入仍在运行的 owed-verify 批次队列。不取消其它任务，不改节点锁／线程／调度策略；本任务包装保留独立 80 GiB scope。实际启动以该批次 RUNNING 和 allocator 时间戳为准。
