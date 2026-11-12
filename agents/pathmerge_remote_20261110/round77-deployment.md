# 第77轮：round9＋atomic采用、回归与启动

**后续状态**：本轮已因RFWVVTYPE内部SMT超时全停，当前284/347；下文是启动时的验收与设置，收尾见[监控报告](round77-monitor-results.md)。

第77轮`round77-loopregion-bulk-20261112-032357`于03:23:57启动66项，当前确认281/347，实时以progress.json为准。第76轮新增NITYPE后全停；未确认项按最新结果互斥分为50纯超时、15被取消待续、1已修错误MVXTYPE。取消项中12未启动、3已启动（RIVVTYPE、VAESEF、VBREV_V）但无独立错误。全部66均已入队，NITYPE等已确认项跳过；专题MVXTYPE验收仅作外限校准，主队列仍重跑，不另加确认数。

已采用独审`.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`（第七轮源码＋第九轮三文件通用除法降宽补丁），继续冻结atomic库、原round2 IR和vstart修正配置。七项用例数／状态与round7一致，53旧具体行为全部接纳且后态一致；CSR只代表8、F32全24。按集成专题同IR／配置／atomic／default／本机T32的MVXTYPE完整1132.582268811秒、476条作校准，derive重算×1.5向上取整为1699秒，≤7200；没有凭空放大或用取消／超时耗时校准。

本机→4090→preston实际RUNNING为2＋1＋1，预约64／32／32、priority100／50／10、external56／12／10。MVXTYPE当前在本机。三节点maps均加载候选atomic库；driver PID/SID3824171、PPID1，run_remote3824183、controller3824200各独立SID，stdin=/dev/null、文件日志；已脱离会话，无新problem／STOP。大产物留节点，普通合并拒绝只记录，纯外限超时继续，新真错误／RSS／磁盘触线仍全停。

第八轮General入口候选暂不采用：MVVCOMPRESS曾RSS约208.2GiB被earlyoom终止。round9未带该接线。现有每任务及后代RSS超过32GiB、节点空闲低于80GiB或实测缓存超过150GiB均触发全停；5秒采样与异常证据保留，不把OOM当普通超时放行。本轮未改Isla、IR、配置或scheduler保护逻辑。

仓库根重启：`python3 .worktree/integration-run-20261110/restart_atomic_bulk.py`。现行入口核对round9语义证书、官方与候选驱动启动身份、STOP，活动时拒绝重复；新轮次跳过已确认项，仅重跑66项队列中仍未确认者。原第76轮STOP已在新回归全部通过后归档，见round77-stop-resolution.json，原problem和取消记录未改。本会话完成启动验收后退出，Claude安排terra只读监控，不等待整批，不在运行中换库／二进制。

[66项清单](../../.worktree/integration-run-20261110/round77-unconfirmed-status.json)；[启动验收](../../.worktree/integration-run-20261110/round77-launch-verification.json)。

## 语义回归

round77-round9-seven-regression完整结束，scheduler和controller均exit0。与round7在相同IR／配置／atomic库下的7项用例数／状态一致，53个旧具体行为全部接纳且后态一致；大产物留节点。

| clause | 用例数 | 旧行为检查数 | 节点 | 含检查秒数 |
| --- | ---: | ---: | --- | ---: |
| JALR | 1 | 1 | public-Super-Server | 4.785 |
| ADDIW | 1 | 1 | public-Super-Server | 5.671 |
| C_LD | 8 | 8 | preston | 2.910 |
| FLI_S | 16 | 8 | preston | 3.110 |
| VSETVLI | 3 | 3 | public-Super-Server | 7.069 |
| CSRReg | 847 | 8 | public-Super-Server | 54.187 |
| F_BIN_RM_TYPE_S | 24 | 24 | public-4090server | 168.306 |

[语义证书](../../.worktree/integration-run-20261110/round77-round9-semantic-certificate.json)保存完整退出、统计和样本检查报告。53为本轮实际检查范围，不能等同CSR全量847项复验。源码fmt、库905/0/7忽略、顶层234通过且仅原缺IR七项、888旧样本与独审由[循环专题round9交付](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/status.md)；本轮不改Rust，不重复编译或完整测试。

## 外限与旧故障证据

新外限1699秒来自1132.5822688109474×1.5向上取整；采用用户指定的集成复验数据，不采用原始诊断781秒。机器记录为循环专题round9/runs/MVXTYPE/result.json和command.json：476条、退出0、错误／SMT超时／未完成均0，本机T32、同IR、同vstart配置、同atomic库、default，无额外check-samples。该行以校准记录导入derive，适用确认集合仅为墙钟计算增加MVXTYPE，不写入主results或final-status，不从正式66项中移除MVXTYPE。完整依据wall-timeout.json、round77-mvxtype-calibration.jsonl；旧依据wall-timeout-before-round77.json。其余历史完整记录仍按同节点T32逐clause保留最长，回归样本检查耗时剔除。

第76轮只发现MVXTYPE一项真错误，15项取消无独立错误。旧STOP仅在校验错误位置／类型、旧驱动身份已退出、旧run ended、新回归通过后归档；原problem未删。新入口保留全停保护，不能通过重启绕过新STOP。首批三节点及maps、实际命令和脱离会话证据分别在round77-launch-verification.json、round77-z3-maps.json及round77-runtime-manifests.json；只收元数据，不取回产物。
