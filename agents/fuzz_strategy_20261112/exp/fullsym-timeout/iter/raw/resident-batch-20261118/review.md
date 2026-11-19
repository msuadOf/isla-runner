# 本轮有限自审

范围仅为本次 resident 分批、参数传递及对应测试。实现沿用原 worker/context/solver 和 judge_only 调用；未改 SamplePath::judge/check、合并枚举或模型语义。跨批保留原同一 SampleChecker；不得按首次接纳跳过路径；第二次接纳仍返回原错误并导致 resident 失败。无跨批后态缓存或判定 fallback。

逐批 scoped thread join 后才进入下一批，所有输入 sender 在批闭包结束时销毁，worker 退出时显式 drop restored，随后 Context 随线程退出销毁。计数器在每个实际 Solver 恢复后加一，释放后扣除；批间断言归零。独立测试文件覆盖实际守卫、前后态、内存和返回，检查默认/1/2/全量的字节与报告一致以及最后一条路径的跨批重复接纳。

参数仅正整数；CLI 覆盖 TOML，默认使用 -T；普通 resident 外或 fast/fuzz 不接受显式批大小。旧 fast 算法保持其独立路径，未宣称其内存改善。原始 native solver 数受批大小限制，ResidentPath／checkpoint／事件及合并记录依然全部保存，不能宣称进程内存与路径数无关。

诊断改为逐批恢复／判定记录，最终汇总累计阶段墙钟和峰值solver数；跨批相加的恢复墙钟含线程与Context创建，判定时间不含批后Context销毁，最终total覆盖二者及销毁开销。输出行结构不变；多输入顺序可能随批完成顺序变化，按sample_id/path_signature对齐。冻结唯一一行另作逐字节核对。

实现规模远低于约800行停止阈值。未发现改变接纳语义或遗漏后续路径的问题；真实两输入语义与内存仍以实验最终结果为准。未审历史提交，未提交/合并/push。

## 实测后的停止

4260条路径、134批全部扫描，8520次bind，实际峰32个solver，批间归零；接纳报告与全部Sample字段相同。但跨次探索的guard_order/guard_assignment记录编号不同，严格整行65888对65906字节不等；源码原有NEXT_RECORD是全进程原子序号，探索线程交错参与分配，且resident在探索完成后才开始。未发现后态/接纳语义反例，也未把动态编号差异静默忽略；按最保守停止口径不投4090、不改编号或判定语义、不签整体严格验收。相同checkpoint夹具的默认/1/2/全量整行字节一致已测；后续应固定真实ResidentPath再做同批路径对照，不能把不同探索的编号差异强行归给批恢复。
