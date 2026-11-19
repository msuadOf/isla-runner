# PMA 范围查询重放计划

基线为指定工作树 `fix/fullsym-pma-query-20261117@96549e16`，开始时干净。不提交、不合并、不 push。只修改该树诊断及本议题证据。

1. 复用 `smt/dump.rs` 的完整快照和唯一命名，新增返回后阈值取样；CLI flag 配置目录、阈值和上限，无新环境变量。
2. TDD 核对完整断言/临时条件、导出限制、前后统计及展开 AST 大小；区域和去重义务有限回归、fmt/release。
3. LOAD 然后 STORE 各仅一项，T32/4090，原配置/IR/环境不变；程序逐路径预算180秒，墙钟包装190秒，scheduler外限4分钟。3–5份足够就取消本项，不扩大内存。简报取样明确要求首档3分钟；通用30秒起步规则由既有整clause实验已证明需要等待47–117秒的真实返回支持。
4. 离线仅解析导出SMT，各check先限时2秒、不够10秒再30秒，单批不超过30分钟；完整/变量分量/PMP断言删除/同solver第二次/两种参数，保留结果与统计。只读诊断，不实施在线策略。
5. 追加结果并同步摘要，确认两任务退出。不能从离线新solver时间直接推断在线内部化占比；未知分账明确记录。

提交前 LOAD：程序逐路径180秒，包装190秒，scheduler240秒；T32/4090，阈值20秒、上限5，参数和环境见任务JSON。

追加要求：沿用pmp-small-count的n0原配置，defer开启，同二进制/全部环境（含lazy）不变，仅配置count=0；LOAD/STORE分别单次取样。程序逐路径180s/包装190s/scheduler240s。另列PMP=0前缀来源、内部化与搜索证据。
提交前 STORE：同上述180/190/240秒、T32/4090，阈值20秒上限5。LOAD够3份已发取消请求。

STORE已收集5份，其中3份为range_subset:22，够样取消；LOAD最终落盘5份，其中4份目标位置。新增用户要求所需的定义/声明依赖与读事件仅扩充导出元数据，n0使用v2程序；求解路径和开关相同。

提交前 n0 LOAD：逐路径180s/包装190s/scheduler240s，T32/4090，原pmp0.toml/base-frozen.toml、defer=1，20s阈值上限5。v2只补导出来源字段，6项转储测试和release通过。

n0 LOAD首5份全部为页表/内存检查，导出名额已满，已取消；不重跑本项。提交前n0 STORE：原n0配置/defer开，逐路径180s/包装190s/scheduler240s、T32/4090。为避免其它查询先耗完名额，通用阈值10s、上限32，事后选目标位置，不按源码筛选执行。

提交前离线pilot：4份代表（含PMP开LOAD/STORE、PMP=0目标及页表），每check2秒、同solver两次，程序整批120s/包装130s/scheduler150s，单进程串行、请求2核/4090。全量原文/变量分量及其余分量/PMP循环断言删除/两参数，no isarch。n0 STORE导出上限已满32份，其中2份目标已足够，取消本项。

离线pilot r1全部子进程在加载Z3库前失败：子Python没有继承父进程显式loader的库搜索路径，不记为查询失败或性能结果。修正为每个子进程也显式使用同loader与--library-path；无fallback。r2仅传4份选中查询，预算仍每check2s/整批120s/包装130s/scheduler150s，4090/2核。

r2实际仍收到r1旧脚本：scheduler本地entries指向旧快照，逐行内容核对确认没有新loader。未重算哈希、不改scheduler。修正为独立冻结输入路径inputs/replay-r3.py；r3同2s/120/130/150秒预算。该两次均为准备失败，不作solver或参数结论。

有效pilot r3已可求解：PMP=0目标34.05s的完整公式fresh约0.49s、分量约0.20s；bv.solver=2在2s内未返回，不能称收益。全符号PMP开两目标各模式2s尚Unknown，分量外均SAT。
提交前离线all：47份导出，各check2s、同solver再check，总程序预算600s/包装610s/scheduler660s、4090请求2核，串行子求解器。
提交前离线CPU采样：4份目标，各5个独立进程，同solver两check，每check2s；程序120s/包装130s/scheduler150s、4090请求2核。通过ProfilerStart/Stop API，仅check期间采样，无新环境变量，额外采样不与原性能数据混算。

提交前离线target10s：上述4份代表，同2参数/分量/PMP删断言与两次check，每check10s；程序300s/包装310s/scheduler360s，4090/2核。只在2s不足的目标上升级，不重跑isarch。

提交前长采样：PMP开LOAD001/STORE002两份原公式，各独立进程/同solver两次check，每次上限30s；程序130s/包装140s/scheduler180s，4090/2核。2s采样仅覆盖开头，不能代替完整成本占比；n0两份原公式已完整，不重测。

提交前RC核对：生产Context使用mk_context_rc，普通离线runner用mk_context；为排除该差异，4份目标原公式用同mk_context_rc再各两check，并采样。每check30s/程序130s/包装140s/scheduler180s、4090/2核；只变Context的引用计数模式，不更改公式/策略。

全量短重放在第22份前停止：4份无条件check的SMT-LIB没有额外true断言，但诊断metadata多记虚拟query_true。这是诊断索引错误，完整公式未丢断言。原始数据保留，离线对该明确旧格式显式追加恒真虚拟目标，并保持无条件check全部断言，不静默删前提；新TDD覆盖并修复导出器。21份已完成的对照不重复，r2只重放剩余26份，预算仍每check2s/600s/包装610s/scheduler660s，4090/2核。

提交前前缀补测：两个PMP开启目标，仅变量分量及删除64轮断言两种对照，各两check，上限30s。10s对STORE分量和LOAD删前缀仍删失，补至30s以量清贡献，不再试新参数。程序250s/包装260s/scheduler300s、4090/2核。

共享daemon因他路缺失command_task退出125：本路all-r2远端已143退出/cleanup=false/OOM0；前缀-r1仍停staging，未有attempt启动证据。已只取消这两项自身队列条目。改用现有run_remote的独立run，仅两项本路缺口，节点仍4090；不重启共享daemon、不改scheduler源码/基础配置/他路队列。短重放补最后两份，每check2s/程序120s/包装130s/外限150s；前缀补测沿用每check30s/250s/260s/300s。

提交前最终PMP诊断：循环64条删掉后仍留一条123行最终匹配条件，故不能据此前缀对照量全部PMP贡献。只离线比较删全部65条与仅删最终1条，两个代表、每check2s/同solver两次，程序30s/包装35s/scheduler60s、4090/2核。不作在线修复，也不新增参数候选。
