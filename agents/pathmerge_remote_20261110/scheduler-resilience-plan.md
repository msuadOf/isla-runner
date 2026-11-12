# scheduler 网络恢复设计清单（2026-11-12）

目标：单节点瞬时基础设施故障不停止整批；保持求解参数、clause 结果口径和资源／真实错误停止规则。

开发范围仅 `.worktree/scheduler-resilience-20261112/scheduler/`。完整复制根目录 scheduler 当前未提交状态，另留 baseline-scheduler 与 inherited-scheduler.diff。不修改第82轮工作树，不覆盖根 scheduler；最终交付相对复制基线的补丁。

## 按测试先行实施

- [x] 复制基线全套测试，保留输出。
- [x] 配置：启用开关、预检次数／递增超时／退避、恢复轮询和失联宽限，拒绝非法值。缺省启用，disabled 保留旧网络处理路径；正常结果与接口兼容。
- [x] 预检：超时后成功、单节点失败而健康节点继续、恢复重新准入。各节点后台独立预检，ready 不受最长节点阻塞；整条响应有截止时间。
- [x] owner：controller 随机身份的独占租约；同一身份重连续租，其他 controller 拒绝；旧未知 attempt 不自动解除隔离。
- [x] worker／transport：可恢复模式监督器独立于 SSH 存活；独立控制文件续租、读取进展及最终证据。短断连恢复仅执行一次；显式取消转交监督器，租约超期才清理，旧模式 EOF 取消保留。
- [x] attempt：失联保留预约及 attempt_id；宽限内收原结果；超期把旧 attempt 归档 LOST，换 attempt_id 重排。迟到结果不重复计入 clause；旧节点确认清理前不接新任务，迟到真实错误仍全停。
- [x] 全节点：短期无节点仍排队，连续全不可用超宽限才基础设施全停。单个大任务暂时无健康承接节点时等待恢复。
- [x] 审计：重试、降级／恢复、失联／重排与迟到结果写 infrastructure-events.jsonl；summary 独立计数；job 最多发布一个最终结果，SQLite 留存 attempt。
- [x] 错误回归：panic／Poison／unknown_extern／未完成路径、RSS／磁盘／OOM 与显式停止规则保留；全套测试及本次故障注入通过。

## 热点文件与验证

`native/common.py` 配置，`controller.py` 状态／重排，`transport.py` 有界 RPC，`worker.py` 可续租 owner 与独立 attempt，`scripts/run_remote.py` 摘要／异常退出码，README 及测试。

使用独立临时目录和短监督器模拟故障，不启动真实 isarch，不争用生产节点 owner。主控崩溃续跑不在范围。失联旧 attempt 可能仍在清理，其节点保持隔离，迟到真实错误优先检查。

交付：全套148/148通过（126.613秒）；增量补丁在根仓 --check 通过，尚未应用。详见 [报告](scheduler-resilience-report.md)。
