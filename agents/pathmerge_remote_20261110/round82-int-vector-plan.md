# 第82轮：16项整数向量及有限预检重试

目标：只执行用户指定16项；VXTYPE已确认、WMVVTYPE保留旧错误，均不重跑。沿用冻结round9＋atomic／同IR配置／default／path-merging／T32／每项外限7200，无新增单次SMT设置。单项执行错误只记录，不取消其他项。

范围：实测目录专用驱动／队列／监控／测试及T1文档；不改scheduler、Isla、Z3、模型或冻结输入。复用第81轮单元素batch／逐项独立run。

现成机制核对：controller.preflight等待owner报告20秒，无预检重试参数；usage资源查询重试不是这个阶段。因此在实测专用驱动加可选--preflight-retries（默认0，本轮显式2），只重试有ready/preflight/ended证据、单节点确认为预检超时且requests/jobs均空的失败。每次新run／新cwd／新日志，保留全部旧证据。两次重试后仍失败，按原规则全停；真实执行身份未知、资源、OOM、节点失联或其他基础设施问题不借此放行。

步骤：三节点握手、磁盘、内存和isarch数盘点；16项与当前确认集合互斥核对；测试默认不变、未派发超时可重试、已经派发或非超时不重试、重试预算和证据保留；归档旧STOP并启动；常驻每5分钟terra只读复核追加monitor-20261112b.log；全部结束或真实全停后核对退出、预约、逐项结果并收尾。

资源：本机仍被独立验收owner占用，仅4090与preston各一个T32。保持RSS32GiB／节点磁盘80GiB／总缓存150GiB、节点及本机可用内存20GiB与OOM保护，不减少别人预留。

未决项：记录每项慢SMT位置及最长已记录operation；成功查询未逐次计时须注明。多个不同clause同一新内部错误位置只汇总，不全停。

启动验证：10项测试22.906秒通过，默认关闭、预算2次、已有请求／任务不重试、非超时基础设施不重试、超时后新run实际成功并接续下一项、旧单项错误与资源规则均覆盖。12:02:13启动，三节点健康记录及两远端实际maps见实测目录round82-node-health.json、round82-prelaunch-handshake.json、round82-z3-maps.json、round82-launch-verification.json。

运行中发现：VVTYPE的REGION_SMT_REJECT在file88:636发生60.087944758秒超时，三条嵌套拒绝日志携带相同error；原生执行错误数0，继续运行。本轮快照已确认file88为extensions/V/vext_utils_insts.sail，证据round82-smt-observations.json。最终报告须解析JSON source_loc并用同IR快照映射补全慢位置，不能只用.sail格式化路径正则，也不能把3行当3次独立查询。

收尾：VVMTYPE采样RSS32.023502GiB触线，按原资源规则全停，VVTYPE取消、14未派发；0完成、0外限超时，累计285/347。实际预检失败／重试0。13次terra和退出核对完成，新STOP保留，预算和接续由Claude／用户决定。[最终结果](round82-int-vector-results.md)。
