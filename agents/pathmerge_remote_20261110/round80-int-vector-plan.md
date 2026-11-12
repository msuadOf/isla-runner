# 第80轮：整数向量算术和比较

目标：只重跑用户指定18项，每项外部墙钟7200秒，确认完成、超时或真实错误；取消与未派发单列。

范围：仅实测目录新队列、新启动与监控脚本、rounds追加、结果报告和T1状态。保留冻结round9二进制、atomic库、IR、配置和全部第79轮目录及其监控。不改scheduler或Isla源码。

热点入口：remote_driver.py、restart_atomic_bulk.py、scheduler/scripts/run_remote.py、monitor_round78.py。新队列queue-round80-int-vector.json，核对证据round80-preflight.json。

步骤：先核对18项都未确认；等待第79轮保护主文件的coordinator退出；归档旧浮点STOP；只选4090与preston启动；5秒采样任务RSS及本机可用内存，每5分钟terra只读复核；纯外限继续，真实错误及资源问题全停；结束核对ended、预约归零、节点进程退出后写结论。

验证：批次argv逐项核对round9／原IR配置／default／T32／path-merging／7200外限、无新增单次SMT设置；实际运行库maps核对缓存真实目标；结果必须有监督退出与完整summary才能确认。峰值RSS为采样峰值；成功SMT调用没有逐次计时字段，不能把超时operation最大值说成全部调用最大值。

实施结果：已等待第79轮coordinator正常退出，再归档旧STOP并启动第80轮，未修改探针。WMVVTYPE内部60秒SMT超时后按规则全停，守护完成两次terra后自行退出；[逐项结果](round80-int-vector-results.md)。

未决项：WMVVTYPE在vext_arith_insts.sail1912行的内部SMT超时须先处理；新STOP保留，后续方案由Claude／用户决定。本轮没有完成任何7200秒预算验收。
