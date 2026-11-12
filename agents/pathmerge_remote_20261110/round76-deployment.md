# 第76轮：round7与atomic库采用记录

第75轮68项正常收尾：仅F_MADD_TYPE_D完整finished/24，preston T32为831.200916秒，确认280/347；67项纯外限超时，66项含has_back_edge拒绝，无新错误或panic。按2026-11-12 Claude授权采用已经独审的round7，不改Isla源码、IR或配置。

- 二进制：`.worktree/integration-bin-loopregion-20261111/isarch-integration-round7`，来源及独审见[循环专题第七轮](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round7/status.md)。
- Z3：`.worktree/integration-run-20261110/z3-atomic-20261111/lib`，继续采用本实验冻结副本，不改共享安装。
- IR：`.worktree/pathmerge-ir-20261110-round2/rv64d.ir`；配置沿用实测configs中的vstart域修正副本；原生default、T32、path-merging，无execution limit或workaround。
- 仅重跑67未确认项，排除F_MADD_TYPE_D；[互斥分类清单](../../.worktree/integration-run-20261110/round76-unconfirmed-status.json)为53原超时待修＋14原已知慢。

## 开跑前语义确认

独立回归`round76-round7-seven-regression`完整结束，scheduler和controller均退出0；与第74轮冻结版在同IR、配置、atomic库下相比，7项用例数和状态一致，53旧具体行为全部接纳且后态一致。CSR仅代表8旧行为，F32检查全部24旧行为。未改写主确认状态。

| clause | 用例数 | 旧行为检查数 | 节点 | 完整秒数（含检查） |
| --- | ---: | ---: | --- | ---: |
| JALR | 1 | 1 | public-Super-Server | 5.480 |
| FLI_S | 16 | 8 | preston | 3.665 |
| C_LD | 8 | 8 | preston | 3.009 |
| ADDIW | 1 | 1 | public-Super-Server | 12.158 |
| VSETVLI | 3 | 3 | preston | 3.211 |
| CSRReg | 847 | 8 | public-Super-Server | 63.772 |
| F_BIN_RM_TYPE_S | 24 | 24 | public-4090server | 145.738 |

[语义证书](../../.worktree/integration-run-20261110/round76-round7-semantic-certificate.json)保留退出、统计与样本报告；大产物仍留节点。现有源码完整测试和独审由循环专题交付，本轮未修改Rust，未重复编译／执行完整Rust测试。

## 外限、派发与运行

外限按既有derive规则：同节点T32、同IR、已确认完整执行，剔除取消、超时、排队传输及额外样本检查。本机旧最长VCTZ_V在round7下完整finished/34、399.115445秒；用例数／状态与旧版一致。按既有规则逐clause保留已确认历史最长，旧762.883646秒仍为本机最长，×1.5向上取整，外限仍为1145秒。额外样本检查任务不入统计；本轮不改derive算法。依据为实测wall-timeout.json和round76-wall-calibration-results.jsonl，旧依据保留wall-timeout-before-round76.json。

节点顺序本机→4090→preston，静态扣除56／12／10核，preston只补位。普通合并拒绝只记录、纯外限超时记待修继续；新真错误按规则全停。正式启动已验收，见下文。


## 启动与重启

第76轮`round76-loopregion-bulk-20261112-002707`已于00:27:07启动67项，当前确认280/347（实时以progress.json为准）。第75轮新增F_MADD_TYPE_D，剩余队列为53原超时待修＋14原已知慢，均有第75轮纯超时记录；不重跑已确认项。

已采用独审二进制`.worktree/integration-bin-loopregion-20261111/isarch-integration-round7`，继续使用冻结atomic库、原round2 IR和现有vstart修正配置。七项用例数／状态一致，53旧具体行为全部接纳且后态一致；CSR仅代表8，F32全24。额外计时的本机T32 VCTZ_V仍finished/34、399.115445秒；现有derive保留已确认历史逐clause最长，旧762.883646秒仍为本机最长，外限重算仍1145秒（≤2h），不改统计规则。

本机→4090→preston实际RUNNING为2＋1＋1，预约64／32／32，priority100／50／10、external56／12／10。三节点maps均加载atomic候选。driver PID/SID4128601、PPID1，run_remote4128605和controller4128606各独立SID，stdin=/dev/null、文件日志；已脱离会话，无problem／STOP。产物仍留节点，普通合并拒绝只记录，纯超时继续，新真错误全停；本轮中途不换库／二进制。

仓库根重启：`python3 .worktree/integration-run-20261110/restart_atomic_bulk.py`。脚本核对round7语义证书、官方与候选驱动启动身份及STOP，活动时拒绝重复；新轮次跳过已确认项。第75轮旧启动脚本已备份，现行入口只采用round7与67项队列。启动验收完成后本会话退出，Claude安排terra只读监控，不等待整批。

[67项分类清单](../../.worktree/integration-run-20261110/round76-unconfirmed-status.json)；[启动验收](../../.worktree/integration-run-20261110/round76-launch-verification.json)。

