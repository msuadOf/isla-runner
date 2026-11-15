# 实施与验证状态

## 2026-11-15：默认分派跳过不可达节点

受测版本：根仓 `b68ca2ce` 加本轮未提交修改。默认网络恢复路径在预检或尚未启动监督器的 staging 失败时记录 `node_unreachable_skipped`，暂停该节点新派发，复用现有预检重试恢复。没有在途／待确认旧 attempt 时，全节点不可达使队列保持等待；有在途、LOST／UNKNOWN 时仍保留原全节点失联保护。旧 `resilience.enabled=false` 兼容路径保持原行为。

TDD：先运行新增 `test_skip_unreachable.py`，**3失败、1通过，63.69秒**。复现超过宽限后产生 stop，以及预检／staging 缺少跳过事件；首次 launch 响应丢失后的同 attempt 恢复原本已通过。实现后在数据盘隔离副本执行：

```bash
LD_PRELOAD=libeatmydata.so.1 TMPDIR="$TEST_ROOT" PYTHONDONTWRITEBYTECODE=1 \
ISLA_SCHEDULER_SOURCE_ROOT="$SOURCE_ROOT" PYTHONPATH=scheduler/tests \
python3 -m pytest -q scheduler/tests/test_skip_unreachable.py \
  scheduler/tests/test_resilience.py scheduler/tests/test_resilience_cli.py \
  scheduler/tests/test_resilience_process.py scheduler/tests/test_resilience_dispatch.py
```

`TEST_ROOT` 是数据盘新建的临时测试副本根目录，`SOURCE_ROOT` 是只读提供 `isla/scripts/solve_process.py` 的已有仓库根目录。复制 scheduler 时排除 runtime、__pycache__ 和 .pytest_cache，仅在测试副本创建 runtime。**30项测试、3个子测试 PASS，退出0，19.57秒**；日志为该副本的 `red.log`、`validation.log`。eatmydata 仅用于行为验证，不验证断电持久性。

覆盖单节点预检／staging 失败后健康节点继续派发、全节点不可达超过宽限仍 WAITING 且可显式停止、节点恢复、运行中失联保持同 attempt／超宽限 LOST 重排／取消 UNKNOWN／迟到结果隔离。真实短进程夹具在 fork 后延迟 launch 确认并使 RPC 超时，后台任务仍完成、只执行一次；未新建或修改 worker／transport 的后台机制。默认预检3次20／40／60秒、RPC15秒、宽限180秒及既有退避未改。

本轮源码审阅和 `git diff --check` 通过，按测试专用 TMPDIR 扫描存活进程为0。未运行全套、真实远端断网、真实业务长任务或真实 daemon 服务；未提交／部署／重启生产 daemon，未操作当前工作树或生产的 scheduler/runtime。原全节点超宽限停止的历史结论仅适用于旧实现及仍有在途／待确认证据的情况。详见[议题状态](../agents/sched_skip_unreachable/status.md)。

## 2026-11-14：派发简化版最终验证

候选 `be23ccae` 加当前未提交修改，按队列文件重读选择 WAITING，增加逐项 timeout 和最小 queue-status.json；保留原冷却／轮询／共享追加，撤掉取消会话留下的额外顺序字段和外限热改扩展。**214/214 PASS，退出 0，187.211 秒**。命令：`LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" python3 -m unittest discover -s scheduler/tests -v > scheduler/runtime/dispatch4-final.log 2>&1`。

首次全套 214 项中 1 项仍检查已移除的监控字段而报错，已改为核对实际命令时长和结果，失败日志保留；最终完整重跑通过。`git diff --check` 通过。测试使用本机夹具和临时 eatmydata，不验证断电持久性或真实远端负载；未改旧 controller、driver.py 或 Git 索引，无残留测试进程。完整实施、历史日志及边界见[派发报告](../agents/pathmerge_remote_20261110/scheduler-dispatch-report.md)。

## 2026-11-14：派发冷却、队首与共享追加

候选 `.worktree/sched-dispatch-20261114`，基线 `be23ccae` 加本轮未提交修改。**205/205 行为单测 PASS，退出 0，173.198 秒；测试进程临时使用 `libeatmydata.so.1` 跳过同步落盘。** 普通环境全套曾因慢盘超时而失败，不能用本结果宣称普通环境全量通过或断电持久性通过。完整命令、失败历史、测试环境和限制见 [派发报告](../agents/pathmerge_remote_20261110/scheduler-dispatch-report.md)；最终日志为 `scheduler/runtime/dispatch-final-verified.log`。

保留半数核准入和完整核数预约，增加默认 5 秒节点冷却、10 秒失败准入重试、严格队首及可选跳过开关；新字段均可热改。多个提交方以锁内合并和原子替换追加同一个队列，由单一 controller 派发。新增 12 项覆盖模拟时钟与两个真实提交进程；原有容量／兼容夹具显式沿用旧 0／50ms 时序，原断言和超时不放宽。未连接真实远端、未运行真实 isarch、未更新在途 controller；没有本轮残留测试进程。

## 2026-11-10：scheduler 全面评审与当轮修复

**发现真实问题并已修复，全套 86/86 PASS，退出 0，33.013 秒。** 执行命令：`python3 -m unittest discover -s scheduler/tests -v`；完整证据见 [review-tests-final.log](evidence/review-tests-final.log)。`git diff --check -- scheduler` 通过。本轮新增 26 项回归，连同原 60 项全部通过；其中原有 Condor 22 项用于旧入口兼容检查。受测对象为交付基线 a4cbabf6 上的本轮 scheduler 工作区修复，主控 Python 3.13.9。本轮所有写入仅在 scheduler/。

评审发现、影响、修复位置与适用范围集中记录在 [REVIEW.md](REVIEW.md)。主要修复：主控退出后的 Make/proxy 等待、本地 proxy 死亡后的监督器接管、输入冻结占调度锁、日志/控制管道阻塞、取消 staging 的错误记账、已完成任务取尾部失败导致资源继续占用、输入角色与配置链接映射、输出/缓存边界及取数/启动互斥。

| 验证 | 结果 | 证据范围 |
| --- | --- | --- |
| 主控和 proxy 异常退出 | PASS，真实子进程 | 两种故障均结束本地监督器；主控故障返回 125；proxy 故障使 Make 非零，controller 取得清理证据、释放预约 |
| 启动期取消、传输等待取消 | PASS | Make 尚未启动时 TERM 返回 143，未提交 recipe；stage single-flight 等待可取消；启动前取消记 CANCELLED、释放预约且不隔离健康节点 |
| 堵塞与短租约 | PASS | 大 stderr 不填满 pipe；控制 IO 无阻塞心跳线程；短租约保持到明确取消；日志小管道停读后 worker 仍处理 EOF 并落退出证据 |
| 后代清理 | PASS，真实进程 | 取消任务时，对忽略 TERM 的子孙进程由原监督器及 timeout 的 kill-after 完成回收，结果有匹配退出证据 |
| 资源释放与异常状态 | PASS | 冻结 IO 不占调度锁；本地线程异常、单节点启动失败、坏请求均有明确结果；尾部存储失败标记 retrieval=pending，确认结束的任务释放 CPU；未知状态继续保留预约 |
| 输入与输出角色 | PASS | 普通 flag 值不被文件误写，文件参数值不二次解析为线程声明；保留链接的逻辑配置路径；忽略未使用 TOML 输出；拒绝缺失未知输入、输出/缓存冲突及越界 |
| 双模、QoS 与远端数据 | PASS | 本地原地产物和完整日志、动态半数门槛/权重/等待/幂等释放、模拟 SSH 缓存、重复 START、list/summary/fetch/delete 与缓存 ELF 回归通过 |

修复过程中实测到 Conda Python 没有 pidfd_open；本地接管取消改用系统 Python 的 pidfd 身份核验助手后，故障用例和完整测试通过。此前失败保留在评审详细记录与回归初始日志中。

本轮未运行真实三节点 Isla 求解，未对原网络沙箱阻断结论作成功迁移，也未修改模型、IR 或在途实验。历史 PASS 仍只适用于下文各自版本，现行结果以本节和 REVIEW 为准。

## 2026-11-10：按任务声明线程数使用动态半数阈值

**实现完成，全套测试 PASS，60/60，退出 0，14.378 秒。** 命令：`python3 -m unittest discover -s scheduler/tests -v`。证据：[dynamic-half-qos-tests.log](evidence/dynamic-half-qos-tests.log)。受测对象为本轮 `scheduler/` 工作区源码与已移除 stop_free_cores 的 nodes.conf，Python 3.13.9；38 项原生测试与 22 项旧后端测试全部通过。所有修改均限于 scheduler/，未改动 Isla、模型仓、根目录状态文件或其他工作树。

任务通过 Make 的 `THREADS=32` 声明预计线程数，Make 传为 isarch `-T 32`，`native/inputs.py` 提取为 cores=32；同样支持 `--threads 32`、`--threads=32`。本地和远端都据此预约，调度器不修改真实执行参数。该声明是资源估计，并非线程硬上限；Make 的 -j 不参与线程门槛计算。

现行接单逻辑：`free_cores = cpus - external - reserved`，`threshold = max(1, cores // 2)`；节点须在线、cores 不超过节点总容量，且 free_cores 至少达到 threshold。派单后扣除完整 cores。T16、T32、T64 的门槛分别为 8、16、32；低于对应门槛时溢出，全部无法接单时 reserve 返回 None，任务 WAITING，完成事件释放预约后继续派发。stop_free_cores 不再必填，也不参与判定；旧配置残留字段不影响接单。

| 验证 | 结果 | 实测范围 |
| --- | --- | --- |
| T16/T32/T64 门槛边界 | PASS | free 恰为 8/16/32 时接单，少 1 核则拒绝；高优先级用满后溢出低优先级，全满返回 None，释放后恢复 |
| 单线程和奇数线程 | PASS | T1/T3 门槛 1，T5 门槛 2；验证下限和向下取整 |
| 同一空闲容量适应轻重任务 | PASS | 同一 128 核节点剩余 16 核时，T64 被拒绝，T32/T16 可接单，完整预约后新任务等待 |
| 旧字段兼容与配置加载 | PASS | legacy stop_free_cores=1/16/128 均不改变 T16/T64 判断；无该字段的原生配置成功加载并预约 |
| 线程声明提取 | PASS | T16/T32/T64 分别使用 -T、--threads、--threads= 三种形式，提取 cores 与声明一致 |
| 既有调度及双模回归 | PASS | 优先级、4:1 平滑轮询、T32 超售、外部占用、失败试探不消耗轮询额度、幂等释放、WAITING、本地原地执行、模拟 SSH 缓存与取数、取消与退出码通过 |

新增 QoS 测试先在原固定门槛实现上失败（[初始日志](evidence/dynamic-half-qos-before.log)），更新策略与配置校验后通过。历史 55/53 项测试记录保留原版本与固定门槛语境；现行公式以本节和 [README.md](README.md) 为准。未新跑真实集群长任务，真实远端验收仍不在本轮 PASS 范围内。

## 2026-11-10：local 节点直接在原 cwd 执行

**实现完成，全套测试 PASS，55/55，退出 0，14.152 秒。** 命令为 `python3 -m unittest discover -s scheduler/tests -v`，完整日志见 [local-in-place-tests.log](evidence/local-in-place-tests.log)。适用版本为本轮 `scheduler/` 工作区源码；33 项原生/本地执行测试与 22 项旧后端测试全部通过。本轮未修改 `isla/`、模型仓、其他工作树或根目录代码和状态文档。

local=true 由 proxy 使用 `sys.executable` 和原 argv，在请求的绝对 cwd 直接启动原监督器，完整继承原环境、TMPDIR 及 recipe 的 stdout/stderr 重定向。不调用 stage，不冻结或复制输入，不创建缓存对象、硬链接、符号链接或 attempt/work/root，不注入缓存 loader。本地只新增 scheduler 内的启动、完成及调度元数据。远端继续使用 SSH、增量缓存、运行库重定位和 attempt 隔离；输入冻结推迟到实际选中远端节点后。

| 验证 | 结果 | 实测内容 |
| --- | --- | --- |
| 本地不建立缓存 | PASS | 新增单元测试把 Cache/runtime_files/stage/worker execute 替换为遇调用即失败；本地准备和派发仍通过。Make 集成测试确认主控该 workspace 与本机节点均无新增 cache 对象目录 |
| 本地不使用 SSH 或隔离树 | PASS | 集成测试在 PATH 放置一调用就写标记并失败的 ssh，本地任务成功且无标记；不出现 attempt/work/root |
| 原 cwd、argv 与运行环境 | PASS | 两个本地任务的结果 cwd 等于原 isla 目录；Python 入口为 sys.executable，无 --library-path；自定义环境变量及 TMPDIR 保留原值 |
| 全部产物原地生成 | PASS | output/result-OK.json、output/trace/native-OK.txt、outputs/native-OK.txt、output/process 的本次 PID 证据及 output/status.intime.log 均出现在原 cwd |
| 本地日志完整、实时、不重复 | PASS | stdout 的 70000 个字符完整出现，stdout/stderr 首行各出现一次，无 scheduler 日志首部、截断或尾部重放；长任务结束前已能读取其日志首行 |
| QoS、等待与取消 | PASS | 128 核/T32 的派发单元测试确认完成后释放预约；既有两核四任务峰值预约为 2、结束 reserved=0；运行中 SIGTERM 返回 143、原监督器完成清理并释放预约 |
| 退出码与 locale | PASS | 任务退出 7 仍交还 Make，Make 返回 2；断言改为 `(Error|错误) 7`，接受中英文 Make 错误文本 |
| 远端路径回归 | PASS，模拟 SSH | 原完整 Make 模拟 SSH 流程仍通过，远端 attempt/work/root 存在，原 cwd 无该远端任务 JSON；第二轮仅修改小 TOML，仅传该文件字节数 |
| 原生 Make 及其他回归 | PASS | 原生直接 Make、缓存并发/变更检测、远端 worker 租约/取消、取数和 ELF 运行库等既有测试通过 |

新增的 `test_local_execution.py` 两项测试先在旧实现上失败，再随实现修复通过。原双模测试更新为检查本地原地产物；新增同一进程环境、完整日志和原地目录断言。原 53 项结果保留在下节，适用于初版“local 同样缓存并隔离”的历史版本，其本地行为描述已由本节取代。现行说明见 [README.md](README.md) 和 [NATIVE_STATUS.md](NATIVE_STATUS.md)。

本轮实际执行使用 scheduler/runtime 下的 Makefile/监督器副本与短任务，不启动真实 Isla 长任务或修改原目录产物。远端验证仍为模拟 SSH，不把既有网络沙箱阻断改记为真实三节点 PASS。

## 2026-11-10：纯 Python + SSH 双模调度

**实现已落地，单元与模拟测试 PASS，53/53；真实三节点 Isla 求解 BLOCKED／未验收。** 全部本轮写入位于 `scheduler/`。实现与边界见 [NATIVE_STATUS.md](NATIVE_STATUS.md)，现行使用入口见 [README.md](README.md)。以下旧 Condor 结果保留各自适用范围，不作为原生后端验收。

受测版本为本轮未提交的 scheduler 工作区源码和当前 nodes.conf；主控 Python 3.13.9。双模测试复制当前 Isla HEAD `a38c5e0232d721da46bc80b230e9eeff274c57ee` 的工作区 `scripts/run.mk`、`run_ctrl_c.mk`、`solve_process.py` 到 `scheduler/runtime/`，使用真实 GNU Make 与短小 isarch 替代程序，不修改 Isla 源码。当前模型仓 HEAD 为 `cbb4766f95370c405bf9070e459045ce5aaa281e`；本轮未生成 IR、未重新运行模型或改变导出数据有效性结论。

| 验证 | 结果 | 命令/证据与适用范围 |
| --- | --- | --- |
| 全套测试 | PASS，53/53，退出 0，17.941 秒 | `python3 -m unittest discover -s scheduler/tests -v`；[最终日志](evidence/native-tests-final.log)。31 项原生测试＋22 项旧后端测试，旧取数测试显式指定 backend=condor |
| 原生本机 Make | PASS，短任务 | 不加载 scheduler 时结果在原 cwd；无 scheduler run 生成，原日志无调度包装，进度 `[1/1]` 保留 |
| 当前真实 run.mk dry-run | PASS，退出 0 | `make -C isla -f scripts/run.mk -n -o build-isarch solve-MRET SOLVE_TOTAL=1 THREADS=32`；[日志](evidence/native-original-make-dry-run.log)。未编译、未求解，不作为真实求解 PASS |
| 包装入口与任务退出码 | PASS，短任务 | 两任务保留 `[n/2]`；输入自动定位；结果留在 attempt；任务退出 7 原样交还 Make，Make 返回 2 |
| 模拟 SSH 完整流程 | PASS，模拟传输 | 替代 ssh 执行远端命令，使用独立 Python 进程、不同 HOME、含空格 work_dir 与真实二进制协议；第二轮只改 TOML，传输字节数恰好等于该文件大小 |
| 文件版本与 single-flight | PASS | 40 并发冻结共享一个对象；12 并发 stage 总计只上传一次 IR；同大小改写保留 mtime 仍检测到变化；源修改不污染旧版本 |
| QoS 与等待队列 | PASS | 同级 50 次选择为本机 40/preston 10；高优先级满后溢出 4090；48 核节点接两个 T32；全满 WAITING；两核四个 T1 任务峰值预约为 2，完成后 reserved=0 |
| 生命周期 | PASS，真实子进程 | SIGTERM、EOF、租约到期均定向清理；重复 START 返回原结果；缺退出证据记 UNKNOWN，下一主控拒绝接管 |
| 缓存运行库 | PASS，本机普通 ELF | 缓存 getconf、loader、依赖，通过 worker 启动并输出 glibc 版本；不代替真实远端 isarch 兼容性验证 |
| 延后取数 | PASS，本地 worker | list/summary/fetch/delete、完整归档、节点副本保留、活动任务/路径越界删除拒绝 |
| 三节点真实预检 | 本机 PASS，远端 BLOCKED | [预检 JSON](evidence/native-preflight-20261110.json)：本机 x86_64、affinity 128 CPU、Python/Bash/timeout 可用；两个 SSH 均为 socket Operation not permitted |
| 真实 isarch / 三节点求解 | 未测 | 默认 `isla/rv64d.ir` 缺失，且当前会话不能建立远端 SSH；未借用其他在途实验输入，未启动真实长任务 |

预检的复现入口是 `Controller.preflight`，分别以 nodes.conf 三节点建立 owner worker；本轮未提交求解任务，结束后关闭全部 owner。主控会把不可达节点记为离线；它们不参与本轮资源选择，预检错误会显示在入口终端和 run/preflight.json。

本轮调查中的失败已修复：最初快速任务退出前没有实时首块，导致日志开头遗漏；现补发有界首块。新增生命周期测试发现 stdin 守护线程引发 Python 退出锁错误，以及过早取消使监督器来不及落证据；现改为单事件循环并等待监督器启动 timeout。最终 53 项测试在这些修复后执行；此前 41/45/50 项 PASS 仅属于当时版本。

原方案中的第三方 AST 库已按用户零依赖要求改为有限语法检查；主控自动续跑、跨 controller 共享节点、动态外部 CPU 估计、大文件内部差量与全 run 日志整形尚未提供。完整边界列于 [NATIVE_STATUS.md](NATIVE_STATUS.md)。实际远端验收需在可用 SSH 的宿主机终端完成，不能将上述模拟测试改记为真实集群 PASS。

## 2026-11-10：preston 与每节点 work_dir

**实现完成，本地单元测试 PASS，22/22。三节点实际部署与端到端调度未测。** 受测对象是本轮 `scheduler/` 工作区源码及 [nodes.conf](nodes.conf)：主控 128 CPU、public-4090server 48 CPU、preston 32 CPU，共 208 CPU，所有节点关闭 GPU 调度。本轮没有修改 `scheduler/` 以外的文件。

| 项目 | 结果 | 证据与适用范围 |
| --- | --- | --- |
| 单元测试 | PASS，22/22 | `python3 -m unittest discover -s scheduler/tests -v`，退出 0；[完整日志](evidence/work-dir-tests-20261110.log) |
| 配置与路径解析 | PASS，单元测试 | local/remote 自定义绝对、`~/...`、相对路径，缺省配置、旧字段别名及新字段优先；拒绝危险路径与指向系统目录的符号链接 |
| 目录初始化与命令生成 | PASS，单元测试 | 实际运行初始化 Python 片段，检查目录和用户所有权；模拟 Docker 调用，核对每节点挂载源和 preston hosts 条目，未运行真实 Docker 挂载 |
| 提交、取数、离线渲染 | PASS，单元测试 | 自定义主控目录内实际打包与离线渲染；取数命令和归档落地使用配置目录，SSH/Docker 与下载内容使用替代调用 |
| 当前三节点配置离线渲染 | PASS | `python3 scheduler/scripts/deploy_cluster.py --render-only`，退出 0；生成三份 `scheduler/runtime/rendered/*.conf`，未经过 Condor 自身解析 |
| 已有节点目录检查 | PASS，单元测试 | 旧字段切换到等价 `work_dir` 可接受；实际更换 local/remote 目录要求单独迁移已有数据 |
| preston 主机与网络 | 用户已实测，本轮未重测 | Ubuntu 22.04、32 CPU、无独立 GPU、Docker active、免密 sudo；下发约 800 Mbps、回传约 780–800 Mbps、延迟约 0.55 ms，详见 [RESEARCH.md](RESEARCH.md) |
| 三节点服务及九任务验收 | 未测 | 主机与网络实测、命令生成及本地任务包装器测试均不能替代此项 |

新增实现同时保留固定在 `scheduler/runtime/` 的管理和退役节点记录，以比较已有节点的数据位置；节点数据、提交包、渲染输出及取回归档则使用对应 `work_dir`。初始化会为提交、渲染和取回目录设置任务用户所有权，使 sudo 创建的自定义目录也可供主控脚本写入。可复用的实现说明和配置方式见 [PLAN.md](PLAN.md)。

下一步：在具备宿主机权限的环境按方案执行预检、部署和三节点九任务验收。以下旧记录只适用于当时的两节点配置和旧源码，保留历史 PASS 与失败原因，不作为当前配置的部署或语法验收。

## 此前两节点验证记录（原文保留）

**2026-11-10：脚本与文档已完成本地验证，真实两机部署阻塞。** 没有安装 HTCondor，没有确认两节点在线，也没有完成实际任务调度或数据跨机回传。不能把本页的本地 PASS 理解为集群 PASS。

本次仓库写入限制在 `scheduler/`。既有其他目录的未提交内容保留。按用户指定范围，本议题没有登记到根目录状态表。

## 当前结果

| 项目 | 结果 | 证据或边界 |
| --- | --- | --- |
| 方案、调研、节点配置和模板 | 已提供 | [PLAN.md](PLAN.md)、[RESEARCH.md](RESEARCH.md)、[nodes.conf](nodes.conf) |
| Python 源码与嵌入式远端脚本语法 | PASS | [verification.json](evidence/verification.json)；runner 和远端片段按 Python 3.10 语法检查 |
| Shell 语法 | PASS | `bash -n scheduler/scripts/test_cluster.sh` |
| 两节点配置离线渲染 | PASS | `deploy_cluster.py --render-only`；未经过 Condor 自身解析 |
| 本地行为测试 | PASS，9/9 | [offline-tests.log](evidence/offline-tests.log) |
| 本机系统探针 | 已核实 | Ubuntu 26.04.1、x86_64、128 CPU、存在 Docker 客户端 |
| 预检 | BLOCKED，退出 1 | [preflight.json](evidence/preflight.json)：sudo 无法提权，远端 SSH socket 被禁止 |
| 实际部署命令 | BLOCKED，退出 1 | [deploy.log](evidence/deploy.log)：在本机 sudo 预检阶段停止，未安装或修改服务 |
| 端到端测试命令 | BLOCKED，退出 1 | [e2e.log](evidence/e2e.log)：读取节点状态前被 sudo 限制，执行任务数 0 |
| 官方文档和包源在线核实 | BLOCKED | 代理连接被拒绝；直连不能解析官网域名 |
| NVIDIA/GPU 发现与任务 | 未测 | 当前 `enable_gpus = false`；硬件信息由用户提供 |

执行命令、退出码和时间汇总在 [verification.json](evidence/verification.json)。`e2e-*.json` 是验收脚本生成的逐次报告：预条件不满足时，报告中的运行结果是 FAIL；本页按根因归类为环境 BLOCKED，不将其改写为成功。

## 本地行为测试覆盖

```bash
python3 -m unittest discover -s scheduler/tests -v
```

这 9 项测试实际启动本地子进程、构建任务包并运行任务包装器，检查：

1. 完整回传归档包含 2 MiB 结果，节点副本仍保留。
2. 摘要策略只复制限量摘要与日志，记录超限摘要名称。
3. 不回传策略不生成任务回传文件，节点结果与退出摘要仍在。
4. 程序非零退出保留退出码和 stderr。
5. 同一任务再次执行创建独立 attempt，不覆盖旧结果。
6. 输入符号链接被拒绝。
7. 包内越界路径及链接被拒绝。
8. 模板替换与节点定向提交描述符合本次约定。
9. 本机普通 ELF `getconf` 的 loader 和依赖打包后，实际执行得到预期 glibc 版本。

测试没有启动 HTCondor，不覆盖其提交语法解析、认证握手、排空行为、Docker 挂载、真实文件传输或远端运行。Python 3.10 的语法检查也不能替代在该解释器下的运行验证。

### 调查中的失败

最初用 Ubuntu 26.04 的 `printf` 测试 ELF 打包，程序退出 1，报告 `coreutils: unknown program 'ld-linux-x86-64.so'`。该机器的 `printf` 指向 Rust coreutils；直接通过 loader 启动会改变它用于识别自身的执行路径。即使设置 `--argv0` 也未解决。

因此没有把该失败写成已修复。当前测试改用普通 ELF `getconf`，并在调研中明确限制：`--bundle-libs` 不保证支持多调用程序及依赖 `/proc/self/exe` 的程序。真实 Isla 二进制还需单独验收。

## 阻塞与下一步

阻塞来自当前 agent 会话的安全限制，而非已证明宿主机缺少免密授权。主要错误为：

```text
sudo: The "no new privileges" flag is set, which prevents sudo from running as root.
socket: Operation not permitted
ssh: connect to host 192.168.221.161 port 22: failure
```

在具有正常宿主机权限的终端，先核实候选 25.x jammy 包源、签名密钥与支持状态，然后执行：

```bash
python3 scheduler/scripts/deploy_cluster.py --check
python3 scheduler/scripts/deploy_cluster.py
bash scheduler/scripts/test_cluster.sh
```

只有部署成功、两节点资源广告正确、六个策略任务全部通过后，才能记录该版本的集群 PASS。之后仍须单独验证安全负例、实际 Isla 二进制、节点退役和异常恢复。新增验证记录保留命令、实际版本与结果；实现或配置改变后，不沿用旧结果冒充新版本通过。


## 2026-11-10：直接 isarch、无工具链节点与三节点实际求解

版本：Isla 独立集成树31a36d2f加既有修复及工具惰性解析；新二进制isarch-lazy-tools，官方Z3 5.4.0 d6c9b4fbb；IR使用pathmerge-ir-20261110-round2（Sail0.20.1／cbb4766f加模型快照）。本轮没有修改主子模块、提交或移动gitlink。

| 验证 | 结果 | 证据 |
| --- | --- | --- |
| 原86项加11项新测试 | 97/97通过，38.91秒 | [日志](evidence/direct-final-tests.log) |
| 本机 C_ADD | 退出0，finished/1 | real-nodes数据中remote-local-smoke |
| preston C_ADD | 退出0，finished/1；同文件版本再运行传输0字节 | remote-preston-2-smoke／remote-preston-cache2-smoke |
| 4090 无汇编器 C_ADD | 新二进制退出0，finished/1，PATH缺riscv64-linux-gnu-as，manifest无工具链 | remote-4090-lazy-smoke |
| 三节点7项样本回归 | ADDIW1／C_LD8／CSRReg859／JALR1／C_FLW不适用0／FLI_S16／VSETVLI3；29旧样本全接纳且后态一致 | remote-round13-lazy-tools-regression |
| AMO旧合法行为 | 18旧样本全部接纳、无不一致，新IR再次finished/1336 | 实测remote-amo-semantic-check/result.json |
| 清理 | prune-cache真实命令通过；撤销方案残留工具文件在两远端各清理8,442,976字节 | 实测remove_abandoned_tool_cache.py输出 |

处理后的逐项数据见 [real-nodes-20261110.json](evidence/real-nodes-20261110.json)。完整JSON、样本、路径缓存均保留在节点；没有调用fetch。

真实故障没有改写成PASS：首次preston因预建path-cache-write目录panic，修复为只建父目录并通过真实worker回归；首次4090因旧isarch读配置时无条件找汇编器而退出1。曾尝试工具链缓存，随后按用户纠正全部撤销，最终在isla-lib实际调用点惰性解析工具。临时方案通过的4090测试不算无工具链验收，表中仅列新二进制的重验。

libz3与glibc采用随二进制缓存同套loader／共享库的路线，远端无需重新编译。实际preston／4090的glibc2.35均能执行本机产出的ELF。短C_ADD可能没有周期快照，保留空集合；长AMO已持续收取MERGE／FORK／ARM_UNSUPPORTED快照。全347项与长时间多机吞吐仍未验收，共享队列由另一会话持续推进数量变化的语义复验；不能把本节短测试扩展为全量PASS。


2026-11-11第69轮停止规则验证：普通合并拒绝仅观察；通用入口新增--continue-on-timeout，纯外部124继续而执行／资源错误全停。全scheduler107项通过（87.846秒）；补全局problem保护后最终定向16项通过，驱动／外限／旧行为20项通过。真实串行批次首项高拒绝＋timeout，第二项finished；global problem不会被143取消掩盖。待修清单known-slow.json记录最后原因／源位置，重启跳过deferred；无Rust／IR／Z3改动。详细日志位于实测stop-policy-*.log。


2026-11-11第70轮资源查询续修：单节点查询失败改为resource_paused＋5/10/20/40/60秒退避，保留已有任务，其他节点独立采样；连续5次失败只告警，成功恢复准入，不解除执行身份隔离。实际磁盘／缓存触线仍全停。查询60秒、du45秒有界，带阶段和timings诊断。113项全套112通过／旧模拟SSH项35秒超时，该项原命令复测16.770秒通过；最终资源／storage／QoS定向及驱动20项通过，未放宽测试门槛。实测证据resource-retry-*.log／resource-retry-node-samples.json；第70轮225确认、105普通待跑、17单列，derive外限909秒。


2026-11-11第71轮停写误报修复：VAESKF2_VI空日志创建于排队前，实际Popen后0.486秒误触发旧mtime>30分钟。新判据仅已启动且曾有字节输出后1800秒无增长，全程单调时钟；监控运行龄不再包含排队。TDD red2失败3错误，定向18、全scheduler118（45.108秒）、驱动20项全部通过。恢复前228/347，119未确认按8超时＋15原已知慢＋5启动取消＋91无启动记录互斥分组，恢复96项，910秒外限，新优先级本机→4090→preston。证据实测round70-log-stall-timeline.json、round71-unconfirmed-status.json与log-liveness-*.log。

## 2026-11-12 网络恢复独立候选

相对复制时完整 dirty scheduler 基线新增节点预检退避／隔离／恢复、远端独立监督器及续租、失联宽限、LOST attempt 重排、迟到结果隔离与基础设施审计。基线123项99.799秒通过；最终 `python3 -m unittest discover -s scheduler/tests -v` 148项126.613秒全部通过，其中新增25项，包括真实短监督器与完整双节点故障注入。源码编译检查通过。日志为根仓 `.worktree/scheduler-resilience-20261112/final-validation.log`，受测版本为该副本及相对 baseline-scheduler 的交付补丁；未替换根 scheduler、未做生产节点／真实 isarch 验证。具体边界、初期失败和合并步骤见[报告](../agents/pathmerge_remote_20261110/scheduler-resilience-report.md)。


## 2026-11-12 热重载及动态 CPU 独立候选

隔离复制基线148项152.083秒通过；候选全套178项230.603秒通过（final-validation-2.log）。随后仅做致命问题收尾：增加CPU非有限采样拒绝；核心26项25.084秒通过（core-final.log），不再全量重跑。核对到根仓5个文件新增通用命令接口，在副本保留并作定向兼容验证，适用版本与结果见[报告](../agents/pathmerge_remote_20261110/scheduler-hotreload-report.md)。未改根 scheduler 或第83轮工作区，未运行真实 isarch 大任务或生产节点故障注入。


## 2026-11-13 单任务内存保护

两节点64MiB无害scope探针均退出0，实际memory.max=67108864、memory.swap.max=0，memory.events计数全0；未制造OOM。两节点user session active、Linger=no；不支持MemoryOOMGroup属性，本实现不使用它。新增5项必要单测，更新旧内存底线／RSS预期；根仓 `python3 -m pytest -q scheduler/tests` 193 passed、138 subtests passed，128.01秒，日志runtime/memguard-pytest.log。收尾将同一保护接至启用scope的Make入口后，核心5项再次通过（runtime/memguard-final-unit.log），编译和diff检查通过，未重复全量。范围、节点限制和提交见[报告](../agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。


## 2026-11-14 常驻 daemon 与启停入口

基于 `sched-daemon-20261114@8aa51af8` 的独立工作树新增 `sched_ctl.py` 和追加入口的默认 home。TDD 首次 red 为缺少新模块（215项、唯一导入错误）；初版226项通过后补持久服务等边界，最终230项187.922秒全部通过，其中既有214项、新增16项。受测版本为该工作树本轮未提交修改，未应用根 scheduler 或提交 Git。

在该工作树根目录执行：

```bash
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" python3 -m unittest discover -s scheduler/tests -v > scheduler/runtime/daemon-final.log 2>&1
```

实际日志重定向位于 `/data1` 下本工作树的 `scheduler/runtime/daemon-final.log`。新增进程测试全为本机 Python 替身，systemd-run／systemctl 用 mock；未连远端、未起真实 isarch／真实服务。结束后按本任务脚本完整路径扫描进程，包装与替身残留为0；diff空白检查通过。覆盖进程身份、重复 start、两种 stop、status、125返回、重启沿用队列、unit拼接及持久服务自身启动等。Linger=no、机器重启／无人登录常驻、真实节点长期运行未验证；详见[交付报告](../agents/pathmerge_remote_20261110/scheduler-daemon-report.md)。

## 2026-11-15 queue-status 终态标注修复

受测版本：`codex/sched-status-fix`，基于 `cef87a61` 加本轮 scheduler 未提交修改。只改变 `queue-status.json` 的观察视图，保留四种 state；新增顶层 `outcome`、`return_code`。原始 result、内部 job 状态、调度／停止策略及 timeout 语义不变。未提交、未部署、未重启常驻 daemon，也未写入生产或指定工作树的 `scheduler/runtime/`。

只读核对主工作区 `scheduler/runtime/daemon/run/results.jsonl` 与 `queue-status.json` 的现有记录：

| 条目／情况 | 原 queue state | results.jsonl 结果 | 本轮映射 |
| --- | --- | --- | --- |
| `n4c-F_BIN_RM_TYPE_D-r1`，SMT 超时后保护终止，143／cancelled=true | cancelled | error | finished／error／143 |
| `float18-FVVMTYPE-r1`，正常退出 0 | finished | finished | finished／success／0 |
| `float18-VFNUNARY0-r1`，外层超时 124 | finished | timeout | finished／timeout／124 |
| `fullsym3e-load-3c-judge-r1`，逐项取消 130／queue_cancelled=true | cancelled | interrupted | cancelled／cancelled／130 |
| 非零自然退出 1／127／134 的现有条目 | finished | error | finished／error／原退出码 |
| RSS 保护终止，143／cancelled=true 的现有条目 | cancelled | rss_resource_terminated | finished／error／143 |

读取时未找到任务举例的 `float18-F_BIN_RM_TYPE_D-r1`；上述 n4c 条目复现相同问题。根因是 local／worker 的 `cancelled` 实际记录是否主动终止监督器，保护发现求解错误后也会置位；`Controller.finish` 将其写成内部 CANCELLED，旧视图直接沿用。现由 `queue_outcome` 优先识别错误和外层超时，再判断取消。143 本身不能证明超时；仅明确 `timed_out` 或退出码 124 归 timeout，SMT 超时归 error。UNKNOWN 仍兼容映射为 finished，但 outcome=error，并保留 execution_confirmed=false；不表示已确认进程结束。

TDD：先运行新增 `test_queue_status.py`，8 项出现 1 个断言失败、18 个子测试错误。核心失败为预期 finished、实际 cancelled；其他错误为缺少新增字段。修复后同 8 项全部通过，0.037 秒。

相关测试使用 scheduler 的独立临时副本，复制时排除 runtime 和 __pycache__，只在副本内建立测试 runtime。`SOURCE_ROOT` 指向提供 `isla/scripts/solve_process.py` 的原仓库根目录；在副本根目录执行：

```bash
LD_PRELOAD=libeatmydata.so.1 PYTHONDONTWRITEBYTECODE=1 \
ISLA_SCHEDULER_SOURCE_ROOT="$SOURCE_ROOT" PYTHONPATH=scheduler/tests \
python3 -m unittest test_queue_status test_hotqueue test_queue_extensions \
  test_continue_error test_stop_policy test_direct test_shared_queue_process \
  test_dispatch_policy -v
```

初轮 62 项为 6 失败／4 错误：新增模块级依赖导入使 queue.py 在 controller 启动阶段被当作同名模块加载时找不到 scheduler 包。将依赖移至分类函数内部后，同一命令最终 **62 项全部通过，61.597 秒**；日志名 `validation-final.log`，保存在临时测试副本。覆盖真实本机替身进程的错误隔离／默认全停、超时 124、新状态字段、队列取消／删除、共享队列与现有派发规则；另覆盖 143 有无超时记录、UNKNOWN、RSS、未完成路径、样本检查失败和完成后整批停止。未运行真实 isarch、远端或无关长测试。最终源码审阅及 `git diff --check` 通过。
