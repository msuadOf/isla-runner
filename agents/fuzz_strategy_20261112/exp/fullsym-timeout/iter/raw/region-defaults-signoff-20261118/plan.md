# 区域默认值语义签收计划

只跑 d9491ef9 的 release 二进制，不改源码、现用配置、IR 或模型，不提交 Git。

两项实验均本机 T32、PMP=2、两份完整 r4 输入；逐路径30秒、程序900秒、scheduler外限1000秒、96GiB scope/禁止swap。先新默认（不写两项预算），后显式旧默认16/8192。defer/lazy/witness开启，两个defer证明候选关闭，不开no_smt。

本机节点已有正式watch-queue主控，使用append_queue追加任务，不另争owner锁。它沿用scheduler/nodes.conf且本机memory_guard未开，所以仅本轮任务argv显式创建96GiB user scope，不改共享配置或他路任务。scheduler.conf为提交时配置快照；实际派发仍由既有主控完成。

复用owed-verify的launch.sh与analyse.py（只补owed本机和4090参照），比较接纳、唯一性、完整Sample和按序守卫赋值，另提取最大区域/事务深度。窗口内partial只作有限两输入签收，不证明完整DAG或全域等价。

单步30分钟无进展或RSS撑爆即停止。本回合轮询到退出并审计scope与进程，不启动自写排队器、不使用nohup/setsid/&。

启动修订：第一次队列解析拒绝相对可执行名，修为/usr/bin/systemd-run。随后r1两项因本机路径不自动stage inputs而各0.26秒返回127，尚未进入模型；r2在新cwd逐项链接声明输入后重提，旧失败不覆盖。
