# 调度交接

本轮独立本机 controller 预检遇 owner 锁（Errno11），8项均未派出；保留现有锁，定向终止本轮 driver，确认取消收尾。当前节点由构造子调查任务的正式 scheduler 持有，带 watch-queue／queue-depth1／continue-on-timeout／continue-on-error。本轮通过 append_queue 追加新ID共享该队列，不修改他路任务或配置，不自行启动第二个排队器。每项T32、120/130/150s，单任务80GiB scope／RSS70GiB停止。
