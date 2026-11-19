# 当前状态（2026-11-13，第84轮合并验收已接纳）

**新版33项复跑（2026-11-14起，被其他会话取消／验收未完成）**：4c3557c4／各线原IR；0通过、17失败、0超时、0未知；7中断、9未运行，0待终态。默认32GiB、内外120m；fflags仅移除新版拒绝的旧lazy_region_conditions，以r2补排。[逐项结果与证据](newbin-4c3557c4-report.md)；剩余16项于22:31被其他会话reload CLI取消，是否恢复须澄清。

已在原语3779c1b2／模型bc5aa9a2上合入整数向量、DFS／诊断与一份WMVV通用乘法降宽，模型自有12ce9bba。30/30目标均≤7200秒完整，7组888旧输入全部接纳且后态一致；37任务正常结束，无执行错误／超时／未完成／遗漏。最长1473.662秒，最大采样RSS21.386GiB。已接纳本地CURRENT，主确认313→314/347，仅新增WMVVTYPE；原语资产／旧证据保留，未push、未改gitlink或提交继承dirty。本线全部退出、预约0、残留0。[最终追加报告](round84-int-vector-results.md)。

## 第84轮独立候选（历史）

第84轮15/15均在7200秒内完整完成，原16项含第83轮VVCMPTYPE已齐；最终错误／超时／未完成／遗漏均0。进位数据转换等价改写使6项以29.103–339.955秒／采样RSS1.443–3.621GiB完成，32GiB上限未提高；复用通用乘法降宽后最后4项完整。最长VVTYPE5754.406秒，最大采样RSS21.957GiB。累计313/347（本线新增15、并行线新增12），候选未并入、未全347复测。本线全部退出、预约0、远端无残留；没有本机新isarch或scheduler源码修改。[报告](round84-int-vector-results.md)。

## seg／整寄存器修复（2026-11-14，R24单代表在本机原次运行）

R20两代表均自然2h未完成；R21 VSRE在4623.301秒实际SMT错误、error1。R21 load／R22 load／R23两项被共享control取消，均未满2h，不作性能判断、不重放。R24整寄存器直接坐标模型3825组关系、严格IR78.642秒、MRET8.165秒通过；仅新的VSRE已由daemon派到本机原次运行，旧4 VSRE后态仍待检查。预算不变，无新九项PASS。[报告](seg-fix-results.md)。

## 原语A/B/C（2026-11-13，已接纳本地基线）

KF1以模型Rcon精确查表解除循环内控制流／重放化简膨胀，完整29.849秒／6条／采样0.627GiB；MVVCOMPRESS的通用stable_pack完整9.363秒／18条／0.876GiB。合并后指定11条全过，25任务按预期退出、888旧输入全部接纳且后态一致；新增12，主确认286→298/347。Isla本地3779c1b2、模型bc5aa9a2，该轮基线isarch-current／ir-current／model-current曾指向原语候选及严格R5；原语内容现已保留在上述整数向量合并版中，primitive-baseline.json保存来源和旧确认的语义继承范围。未重跑全347、不push或改gitlink；本线controller退出、预约0，主STOP／他人队列不改。[逐项结果、证明范围与瓶颈](primitive-impl-results.md)。

以下步骤0–4段落保留交付时历史；其中“KF1未完成／MVVCOMPRESS不做／未合入”已由本次A/B/C结果更新。

## 原语步骤3–4独立候选（2026-11-12，已收尾／待局部接纳）

保留lookup／prefix、Pure及慢SMT日志，模型da73b441／严格R3／isarch-primop34。七目标完整，KF1仍32GiB未完成；919库／241顶层及附带测试、15项旧回归与888旧样本通过，可局部接纳，未合入。额外引擎实验撤回；旧VSM4K1808.491秒日志停写保护取消，未完成而非2h超时。全部本任务运行结束，常驻关闭；MVVCOMPRESS不做。[逐项结论与证据](primitive-impl-results.md)。

## 第82轮记录（历史，适用当轮）

独立seg／整寄存器诊断已完成：旧九项最后均为第75轮1145秒；四代表round9＋atomic各1800秒均未完整结束。VLX有9条实际路径SMT错误及1次最终收集超时，另定位PMA合并障碍；无内存触线，未验证2h，其他五项未独立测。27次terra调用26完成，1次模型刷新超时，最终复核成功，后台退出。不改生产或主队列。[报告](seg-diagnosis-report.md)。


## scheduler 网络恢复候选（2026-11-12，待合入）

独立副本实现节点预检重试／隔离／恢复、远端断连宽限及 LOST attempt 重排，基础设施事件与 clause 结果分开记录；148项全部通过（126.613秒），根仓补丁 --check 通过。根 scheduler 与第82轮保持原状，待 Claude 在第82轮结束后合入；未进行生产节点实测。[交付报告](scheduler-resilience-report.md)；[设计清单](scheduler-resilience-plan.md)。

确认仍285/347。第82轮VVMTYPE运行3470.241秒、采样RSS32.023502GiB触发32GiB资源保护，VVTYPE运行3472.923秒后取消、峰值13.499413GiB，14未派发；0完成、0外限超时。两个已运行项执行error_count0，VVTYPE的636行60.087945秒为合并拒绝、非停止原因。预检实际失败／重试0，机制及默认保持已由10项测试验证，另2项慢位置汇总测试通过。13次terra完成，driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。下一步由Claude／用户决定资源预算及16项接续，不自动放宽门槛。[方案](round82-int-vector-plan.md)；[逐项结果](round82-int-vector-results.md)。

## 第81轮记录（历史，适用当轮）

确认285/347。VXTYPE完整finished／680条、1495.547秒、采样峰值13.857GiB；后续VVMTYPE在preston的owner预检20秒超时，controller125、requests/jobs0证明未启动isarch。按基础设施故障全停，VVTYPE运行1526.021秒后取消、峰值11.802GiB，14未派发；0外限超时。两个已运行项无SMT超时位置，不能外推未执行项。7次terra完成，driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。原始unknown保留并补充未启动审计。下一步先处理节点预检故障，再安排剩余16项，VXTYPE不重复。[方案](round81-int-vector-plan.md)；[逐项结果及证据](round81-int-vector-results.md)。

## 原语步骤0–2独立候选（2026-11-12，限定验收完成）

模型e1e4f089＋d91d5ca3；最终修订IR四目标完整完成：VCPOP_M7.938秒／4条、VBREV_V127.394秒／34条、VGMUL_VV1377.116秒／6条、VGHSH_VV1475.690秒／7条。888旧样本全部接纳且后态一致，库914／顶层241及MRET4通过。主22项按预期结束；额外VAESKF1在新候选与旧round9＋旧IR上均触32GiB取消，仍未确认。可接纳本次原语范围，不声明全量无退化；未合入、推送或更新gitlink。会话收尾退出。详见[结果与等价范围](primitive-impl-results.md)。

# 当前状态（2026-11-12，第79探针收尾）

第79轮独立单次SMT10m探针已结束，两项均未完成：RFWVVTYPE本机纯2h外限124（监督总耗时7216.554秒），峰值RSS107.07GiB，未记录600秒operation超时；VFUNARY1在4090运行1909.141秒后600秒CheckSatAssuming错误、位置仍fdext_regs.sail523，峰值15.52GiB。其6条600秒记录最长601.806589秒，均在同一行，无其他已记录超时位置；成功调用未逐次计时，不能给出最长成功query。

冻结round9＋atomic／同IR配置／default／T32，21周期terra只读监控与shell sleep300已完成。最低可用内存108.73／32.75GiB，OOM计数0，未因资源提前停止。末次监控跨外限退出交接曾判进程消失，最终原生证据确认RFW为timeout124／cancelled=false；监控stop-probe标记晚于两个入口结束，未截断运行。

主文件保护至探针10:11:54结束时内容未变；另一会话10:11:57才启动round80，后续主文件变化不回滚、不干预。主确认仍284/347，未导入探针结果或推广SMT默认值。其后轮次以各自最新记录为准。[第79完整报告](round79-smt-timeout-probe.md)；[处理后数据](../../.worktree/integration-run-20261110/round79-smt-timeout-probe/final-summary.json)；[逐周期监控](../../.worktree/integration-run-20261110/monitor-20261112.log)。

## 第74—75轮记录（历史）

第73轮45/45正常结束（exit 0），当前确认279/347。剩余68项全部待修：53项新增超时待修＋15项原已知慢（14浮点＋MVVCOMPRESS），真正未跑的普通项为0；分类名单见[本轮清单](../../.worktree/integration-run-20261110/round75-unconfirmed-status.json)。旧记录中的13项interrupted和1项error属于原单列项历史状态，不能当作第73轮新错误。

第74轮已用候选Z3完成7项语义回归：ADDIW、C_LD、JALR、FLI_S、VSETVLI、F_BIN_RM_TYPE_S、CSRReg，用例数／状态与官方库一致，53个旧具体行为全部接纳且后态一致；CSRReg检查代表8项，未宣称全847项复验。证书round74-atomic-semantic-certificate.json。只替换独立运行库，不改共享安装：候选来源为已独审的z3-lock-20261111/runtime/libz3.so.5.4.0.0，本轮冻结副本z3-atomic-20261111/lib；来源source.json，部署依据为该专题DEPLOY.md。

第75轮18:45:36启动全部68待修项，仍用冻结isarch-vstart-domain（single-query-fp来源）、原round2 IR与vstart域修正配置，不包含另一会话的跨循环合并候选。原生default／T32，外部墙钟由derive重算为1145秒：本机T32已确认最长VCTZ_V为762.883646秒，×1.5向上取整；三节点分别统计，不混用耗时。53普通待修先跑，MVVCOMPRESS和14浮点后跑。超时／普通合并拒绝继续，真执行／资源错误全停。

三节点实际RUNNING为本机2＋4090为1＋preston1，优先级100／50／10、静态扣除56／12／10核。三节点实际maps均证实加载候选（远端_runtime链接对应候选缓存对象），无problem／STOP；大产物留节点。driver PID/SID2092201、PPID1，run_remote2092234和controller2092248各自独立会话，stdin=/dev/null、文件日志，已脱离交互会话。证据[启动验收](../../.worktree/integration-run-20261110/round75-launch-verification.json)。实时数字以progress.json为准。

仓库根重启：`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_atomic_bulk.py`。脚本核对语义证书、官方与候选驱动PID及启动身份、STOP；活动时拒绝重复启动，新轮次跳过已确认项，显式重跑所选待修项。旧官方入口也加了活动候选保护。驱动TDD真实red后14项green；仅改实验Python，无Rust／scheduler生产逻辑变更。本会话完成启动验收后退出，Claude安排terra只读监控；本轮中途不换库／二进制。

第71轮VMTYPE配置溢出已修复，完整finished/645及8项53旧行为验收的适用版本不变，见[取证](vmtype-overflow.md)。

## 历史阶段结论（第41—66轮，保留当时记录）

原生default明显解除锁争用：官方库不变，内核CPU从约79%降至低于1%；三节点实际maps、loader依赖、IR／配置均正确，没有落回系统Z3。三节点新二进制C_ADD均finished/1，本机4.410秒、preston2.258秒、4090为7.190秒。远端较慢未见缺库或错库，CPU／既有负载差异有实测记录。原生构造器、默认化简及不注入普通种子一起对照，尚未单独归因每个选项。

FWVVTYPE的mask分支主要拒绝来自4096步合并推演预算；默认增至8192，4200步有限调用实际合成一条并保持状态语义，9000步仍拒绝。该预算不截断普通执行。第48轮修复预算后的FWVVTYPE仍439.03秒外限超时，未确认。

CSRReg859→847引出旧样本缺陷，旧二进制同11项也失败。TDD修复未写臂初值缺元数据及嵌套外臂没有共享初值；沿用AssumeReg与initial_registers，不增加架构读取。858个完整前态旧样本严格检查全通过；随机项422在新旧真实缓存均证明完整结果集合一致、旧见证可达及其余后态相等。以858严格成员＋1关系证明签收859旧行为，原始报告不伪造为859；当前847条。详见[CSR语义证据](csr-old-samples.md)。

外部墙钟为 **438秒（7分18秒）**：按每节点同T32正常求解分别统计，公共参考4090的F_BIN_RM_TYPE_S为291.856158秒，×1.5向上取整；上限2h。排除取消／超时／排队／传输及额外check-samples工作量，完整分组实测wall-timeout.json。

## 验证与下一步

最新NaN候选：cargo fmt通过；库867单元／7忽略、全部集成及3文档通过；顶层234通过、仅原7缺IR失败，无新增失败；release成功。正式shared-initial此前库865单元通过。第39轮CSR全旧行为验证与第40轮其余6项（21个旧行为）回归通过，第41轮三节点短项验收通过。scheduler101项通过，驱动／依赖／外限10项测试通过。

isNaN(fp.div)候选已完成7项语义回归：6项21旧行为，以及F32全24旧行为严格检查（第47轮235.37秒、finished/24）。但F64仍超时，正式current尚未切换。先诊断真正长查询，随后决定下一步；不能用局部优化收益宣告整条解决。发现错误、未完成路径或可诊断主要瓶颈时全停、修复、测试和重编后续跑。每5分钟检查，每5小时或重要节点同步。

[逐轮证据](../../.worktree/integration-run-20261110/rounds.md)；[历史摘要](status-history.md)；[工具惰性解析](tool-paths.md)；[方案](plan.md)；[remote-run skill](../../.claude/skills/remote-run/SKILL.md)。

第44轮已启用真实软中断，仅作诊断：长查询定位到softfloat_symbolic_f64.sail:12的NaN(div)及fdext_regs.sail:523的flags变化。原生默认同一首个dump，分类等价替换1.33秒→0.024秒；原始生产策略／参数未改。候选不改Sail模型，不改数值除法，避免同名未解释函数误识别。f64五RM全位型独立证明均UNSAT；完整测试／release及上述代表回归已完成。详见实测nan-div-*证据。

第49轮同库原生default、T32的F64单项CPU采样：用户27.90 CPU秒／内核0.03秒，内核占比0.107%；perf热点为bcp与assign_core。原计数锁争用已缓解，完整求解仍慢，两者分别记录。第50轮复用已验证watchdog，以60秒单查询门槛捕获真正长查询，取证结果不计完整确认。atomic分支路线澄清尚未收到答复，不把等待视为采用批准。

第50轮已结束并释放预约：76.15秒捕获首个60秒查询后自动取消，未计整项。真实慢点为RMM F64乘法的异常标志。官方库同一公式离线首次普通check为SAT/6.064秒，check_assumptions为SAT/57.296秒，push为SAT/54.477秒；后两者触发增量调用形态，不能将冷启动重放视为原执行等价耗时。所有离线进程已退出。下一候选方案见[查询调用方案](query-call-proposal.md)，尚未实施；当前三节点全部停止。

Claude已定路线：先验证Isla单次查询；失败后直接走atomic Z3独立审查＋qffp对照，不再询问。单次查询TDD真实red 2失败／1通过，修后5项定向（含真实中断）通过。完整cargo fmt／库871单元与全部集成及文档通过；顶层234通过／原缺IR七项失败，无新增失败；独立release=isarch-single-query。新增query.rs／query_tests.rs，修改smt.rs／smt/transaction.rs／smt/z3_timeout.rs；配置／有效种子、事务断言／臂条件与中断转储保留，计数DFS显式绕过单次模式。第51—53轮当前做7项旧行为回归和preston同节点T32总耗时A/B，尚未签整条F64／FWVV。

09:33观察到本机其他用户约40核新任务，nodes.conf本机external_cores改48；preston2／4090为12。继续派发前复查。

第51—57轮：同preston T32全量重建候选CSRReg24.73→92.13秒，F32104.42→88.66秒，C_ADD2.41→2.81秒；MASKTYPEV明显退化后停止。旧基线MASK19→18已由全部19旧具体行为严格检查签收（原值转换，无向量归一化，证书mask-semantic-certificate.json），216保持。全量重建候选7项旧行为回归通过。当前实施通用SMT浮点类型分流（纯BV／计数DFS保留原调用），6项定向含真实中断通过，完整验证中；尚未验收整条F64／FWVV。

第58—59轮分流候选验收：7项45旧行为全部接纳且后态一致；preston同T32／同IR／无额外样本检查完整耗时，C_ADD2.409→2.765秒，CSRReg24.734→26.338秒，F32104.424→57.840秒，MASKTYPEV130.137→126.120秒（18条，旧19已全量严格签收）。纯BV退化解除，候选不含clause特例。第60轮F64在preston、第61轮FWVV在本机，官方库／原生default／T32／外限7200秒整条验收已启动；普通批量STOP仍保留，正式current不切换。

第62—63轮约260秒按问题规则全停（非超时）：FWVV的68.62%perf采样为内核自旋，调用栈主要memory::get_allocation_size，合并278停滞；F64／FWVV均无执行错误、RSS约20GiB。新查询路径放大原全局计数锁。开始已授权atomic＋qffp后续路线，gpt-6.1-sol high独审进行中，现用Z3不动。取消不计完整结果，216仍保留；query阶段协调证据文件历史误名round62-61-query-phase.json，实际两run是round62和round63。

Claude最新要求官方default批量优先，atomic不阻塞：已将已知／关联14浮点慢项单独标注，117普通项于第64轮三节点3＋1＋1 T32实际派发（本机外部负载扣48核）。MOVETYPEV完整finished/25，新增1确认至217。随后MVVCOMPRESS新主要拒绝incompatible_state92/94触发全停，不能按已知锁慢豁免。TDD已复现并修候选：帧内普通128位Sail整数计数0／1经已有ITE合流，动态向量索引保持语义，旧2路径→新1路径；机器整数／寄存器／复合载荷仍严格。完整测试／release中，尚未做该候选真实验收，普通队列当前停止。

第66轮原主要incompatible_state已消失，但80.53秒时尾部恢复循环has_back_edge56/56触发全停；没有实际执行错误／panic。普通整数候选库873／完整测试同基线、七项903旧行为回归通过，尚未获得MVVCOMPRESS完整结果，未切正式入口。已备[接续选择](mvvcompress-loop-proposal.md)：是否也单列该项先恢复115普通项，或先做较大的跨循环区域候选。该范围按AGENTS须Claude定，当前所有预约0；官方Z3及217确认保留。


第67—68轮接续修订：Claude已批准单列MVVCOMPRESS；原第66轮“等待选择”已结束。第67轮实际启动三节点3＋1＋1并新增3确认；第68轮仅按新增完整耗时更新650秒外限接续112普通项，MASKTYPEX仍保留超时并重新派发，不扩展单列范围。


第68轮启动验收通过：driver PID/SID3938156、PPID1，stdin=/dev/null，stdout/stderr文件日志；run_remote与controller均PID=SID的独立会话。三节点实际RUNNING本机3＋preston1＋4090为1，预约96／32／32，等待请求持续补位，无problem／STOP。公共外限650秒，当前223/347（第68轮MOVETYPEX与MOVETYPEI已各finished/25）。证据round68-launch-verification.json。

重启从仓库根执行`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_official_bulk.py`；活动驱动身份或STOP存在时拒绝重复启动，正常结束后新建轮次并跳过已确认项。新问题先处理并确认全停，保留STOP后接续。


第69轮启动验收通过：round69-official-bulk-20261111-115417，driver PID/SID4060986、PPID1，stdin=/dev/null，stdout/stderr写独立日志；run_remote/controller各自独立会话，实际命令已核对--continue-on-timeout。三节点实际RUNNING本机2＋preston1＋4090为1，预约64／32／32，等待请求自动补位，无problem／STOP。当前223/347，官方Z3／default／T32／650秒；证据round69-launch-verification.json。

仓库根重启：`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_official_bulk.py`。活动驱动／STOP保护保留，正常结束后新轮次跳过确认项及known-slow中deferred项；错误须先修复并保留STOP证据再接续。


第70轮三节点启动验收通过：round70-official-bulk-20261111-122257，driver PID/SID1932027、PPID1，stdin=/dev/null，stdout/stderr文件日志；run_remote／controller各自独立会话。实际RUNNING本机3＋preston1＋4090为1，预约96／32／32，等待任务补位；各节点已有完整资源报告，resource_paused=false，查询checks失败数0，无problem／STOP。当前225/347，外限909秒、官方Z3／default／T32；证据round70-launch-verification.json。

从仓库根重启：`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_official_bulk.py`。脚本检查旧驱动启动身份，活动时拒绝重复；新轮次跳过确认及known-slow中deferred项。只有实际problem才按全停修复流程保留STOP后接续；普通资源查询异常查看storage.checks／resource-warnings并等待自动退避恢复。


第71轮启动验收通过：round71-official-bulk-20261111-130812，driver PID/SID2499227、PPID1，stdin=/dev/null，stdout/stderr文件日志；run_remote/controller均独立会话。三节点实际RUNNING本机2＋4090为1＋preston1，预约64／32／32，优先级100／50／10已核对。新运行期running_seconds／log_idle_seconds字段已实际回传，无problem／STOP，当前228/347；官方Z3／default／T32／910秒。证据round71-launch-verification.json。

仓库根重启：`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_official_bulk.py`。活动身份／STOP保护不变，新轮次自动跳过确认项和known-slow中deferred项。资源查询异常按节点退避，合并拒绝只观察、外限超时记待修继续，实际执行／资源问题仍全停。


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](scheduler-hotreload-report.md)。


## WMVVTYPE 专线（2026-11-12，完成，未并入）

第80轮1912行是有符号32位乘积的128→64范围证明；通用乘法降宽后，独立 `.worktree/wmvv-20261112` 候选在4090完整117.351秒、60条（54正常退役／6非法），错误／超时／未完成／遗漏均0。新增4项及整库906项通过，集成补丁只读check通过。原模型／IR／配置／SMT60秒不变，未并入冻结R9，不改主批次286/347。owner释放，本次进程与预约归零。[报告](wmvv-results.md)。


## scheduler 单任务内存保护（2026-11-13，已提交）

master fdfbf6ca 取消节点可用内存／全机OOM计数导致的全局内存停止，纯RSS／scope OOM只结束该job；4090／preston用户scope实测并启用，Linger=no限制已记录。全量193项通过，收尾核心5项通过；只提交scheduler。[报告](scheduler-memguard-report.md)。


## 未确认33项及VISG候选（2026-11-14，新daemon排队）

主基线314/347；float18已追加master6adba182的常驻共享daemon，明确id为float18-CLAUSE-r1，18项当前queued、实际结果0。保持原R84二进制／IR／FD配置／T32／default／path-merging／120m，显式携带glibc与atomic Z3；实际完整summary再签T1。原R7五目标0/5完整，VISG未测；旧共享与手工证据保留，不碰fflags／seg手工任务。详见[本线报告及结果位置](unconfirmed-list.md)。


## 2026-11-13 未确认项只读核对：33项清单完成，VISG候选待远端

主progress314/347与final-status逐项对齐，未确认33项、无遗漏或重复；24 timeout／7 interrupted／2 error是基线状态。初始认领seg9／fflags5／无人19，本线接手VISG后无人18项浮点。33项均有历史实跑；取消不当未跑，R75约1145秒不冒充满2h，末次RSS不冒充峰值。21:09补充seg三项最新已结束结果。

VISG模型17fa16e8复用32项lookup_bits，四份SMT证明及普通／SYMBOLIC严格检查通过；复用原基线二进制。38任务（31目标＋888旧输入）热队列已建立，但两远端连续被seg批次持有，本线实际执行0，不记性能PASS或新增确认。driver不重启；文件事件观察、全过才接纳的自动收尾已独立后台运行，结束将追加实测。未push、未改gitlink或生产主工作区源码。[逐项清单及证据](unconfirmed-list.md)。
