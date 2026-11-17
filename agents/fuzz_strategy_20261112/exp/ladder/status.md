# 状态

2026-11-14：本回合四项已全部收齐最终结果，原scheduler入口已退出；全符号≤2h写DAG目标仍未达成。

| 项目 | 耗时 | 正常／模型异常路径 | 内存 | 最终状态 |
| --- | --- | --- | --- | --- |
| 全符号LOAD v11 | 外层120m；监督7200.474s | 37788／1434，部分 | 采样最大23.899GiB，峰值下界 | timeout／124，无完整DAG |
| 全符号STORE v11 | 外层120m；监督7205.886s（含收尾） | 41555／1723，部分 | 采样最大26.543GiB，峰值下界 | timeout／124，无完整DAG |
| v13指令字段一级 | 整项448.794s | 1312／0，完整 | GNU time峰值1.358GiB | finished／0，双编码complete |
| v13 mstatus一级 | 整项425.956s | 1330／0，完整 | GNU time峰值1.383GiB | finished／0，双编码complete |

- 直接使用主工作区 `scheduler/scripts/run_remote.py`，主控 `runs/direct-scheduler-20261114`；三台节点均允许，由scheduler实际在本机并行派发。未改scheduler，未用自制等待脚本，类枚举均后置且未执行。
- 通知的空间门槛为5GiB，实际提交时最新主入口为10GiB；按原代码执行且通过空间检查。旧80GiB取消只作历史。本轮无资源或求解错误全停。
- 四项job／attempt全部终态，三节点预约0、无未解决attempt；入口及controller退出0。最后progress快照active=1滞后于收尾，以原生state.sqlite／results／summary／ended为准，无本批在途任务。
- 当前源码为v13候选；两级限定通过不能外推到全符号。v13全符号性能尚未验证；STORE五项单测及原表、v5的32GiB回退保留。

具体输入、命令、双编码DAG位置、正常／异常计数、内存口径和监督器收尾证据见[result.md](result.md)末节；处理后结果见[本轮数据](inputs/direct-scheduler-20261114-results.json)。
