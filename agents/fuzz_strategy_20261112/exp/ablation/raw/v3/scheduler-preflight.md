# v3 scheduler预检

2026-11-16 13:12:03启动的run_remote PID625805、冻结controller PID625860。实际运行代码在scheduler/runtime/daemon/run/code/scheduler/native/：queue.py验证nodes，controller.py772—773行向QoS.reserve传入白名单，qos.py20行按白名单筛选。当前源码支持与daemon实际能力均已核对，未重启daemon、未提交计算任务。正式队列必须显式nodes=[public-4090server]。
