# 状态

2026-11-13，已按用户纠正直接批量提交原scheduler。四项因原生磁盘保护在求解启动前取消，最终验收未完成。

## 当前调度与结果

- 本机、preston、4090三台均允许。使用scheduler/nodes.conf原有max_jobs和资源策略，不设全局串行，不自行判断节点空闲，不添加自制重试。全部节点状态只读取scheduler原生入口。
- 四项一次提交：全符号LOAD v11、STORE v11、v13指令字段一级、v13 SUM／MXR及三种特权级一级。原生progress已记录4请求同时在途；各项可由scheduler并行派发。
- 本批主控：runs/direct-scheduler。原生storage.json报告本机55.47GiB可用空间，低于80GiB；problem.json据此停止本批。四项均interrupted／130，未启动payload；不是模型失败、2h超时或PASS。
- 最终CANCELLED=4，预约归零，当前没有本批在途请求。逐项结果见results.jsonl，汇总见inputs/direct-scheduler-results.json；没有绕过磁盘保护或重建等待器。
- 自制排队脚本已退役，保存在inputs/retired-orchestration作历史。现行命令、状态及约束见[result.md](result.md)末节。

## 已完成实现与限定验证

- schema3保存Normal／SailException，双编码及旧schema拒绝、judge／corpus终态认证已实现。未知Poison／执行错误仍失败；TDD红绿证据保留。
- 完整约束查询复用v11已实现；E-cfg default20.019秒、148正常／0异常、0.509GiB，68条旧excluded错误，partial。全符号性能未验收。
- 静态常量候选v13已修复函数假设覆盖边界，4项摘要回归／fmt／release通过。E-cfg default18.019秒、146正常／0异常、0.539GiB；不据此宣称全符号性能通过。
- STORE新增5项单测通过，构建26.09秒／执行57.36秒，fmt通过；只改cfg(test)模块，覆盖普通／异常／未知Poison、双编码及写后内存正反例和corpus认证。补丁inputs/store-tests-v13.patch，实际日志inputs/store-unit-tests-lib.log。
- 当前生产源码为v13准备候选，完整测试任务仍使用冻结v11，梯度任务使用冻结v13；来源见inputs/current-artifacts.json。旧v7交付和v5资源回退保留，未Git写操作。

## 未完成

四项真实求解与全符号LOAD／STORE各≤2h写出DAG。当前阻塞来自原scheduler的磁盘保护，后续提交继续使用原入口及新run-dir；不以取消、未知或准备记录代替实测。
