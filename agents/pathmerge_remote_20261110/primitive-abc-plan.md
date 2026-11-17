# 原语A/B/C接续

目标：修复KF1重复重建完整SMT终态的内存峰值；评估并实现资源可控的stable_pack；在自己的本地分支上接入当前round9并复验11目标，最后仅将真实通过项计入进度。

当前基线：progress.json为286/347、round83已停止；实际round83使用冻结isarch-integration-round9，而isarch-current仍指向旧shared-initial程序。模型来源为冻结round2的cbb4766f加dirty快照；原语模型da73b441已经固定该快照。本次已逐文件核对集成树与原语树：现有tracked差异仅primop.rs、effects.rs、z3_timeout.rs，集成其他tracked源码一致。

工作树继续使用`.worktree/primop-20261112/`，Isla分支primitive/abc-20261112、模型分支primitive/abc-model-20261112；新证据在`.worktree/primop-run-20261112/abc/`，旧产物不覆盖。只提交自己的增量；父仓及gitlink不提交、不推送。

A：先以测试约束辅助上下文依赖完整性与最终取值语义，再去除辅助编码／纯SAT中不可访问的终态定义；保留正常化简，不恢复上一轮已失败的“重放不化简”实验。最终取值优先复用当前执行Context，避免再次建立同一整套AST。记录裁剪前后定义数量和阶段内存证据。新版本远端完整KF1验证，≤7200秒，默认SMT、T32、32GiB/20GiB/OOM保护不放宽。

B：采用递归稳定打包：左右半块分别给出低位连续有效数据和数量，将右块左移left_count*W后与左块拼合；零填充保证无重叠。尾部按总数量保留old。该构造避免N²个动态vector_update；先小N全mask穷举和符号等价，检查实际N≤128、总位宽≤1024的项规模，再决定完整MVVCOMPRESS验收。非法检查、vl/vstart和寄存器写回仍由模型承担；普通构建保留标准算法，SYMBOLIC仅声明通用数学原语。

C：普通／SYMBOLIC严格检查及新IR后，构建新的本地集成候选，11目标为VCPOP_M、VBREV_V、VGMUL_VV、VGHSH_VV、VAESDF、VAESDM、VAESEF、VAESEM、VSM4K_VI、ZVKSM4RTYPE、VIOTA_M。不加载workaround、ordered_symbolic_retries，不固定x1或放宽模型行为。批量通过scheduler/run_remote.py --watch-queue，仅远端4090优先，保持同版本同实验不跨机器重复。用结束事件等待结果，不另建高频轮询。必要的限定旧输入验证及仅致命问题检查后，本地提交并登记经过复验的基线进度；保留原STOP及历史记录。

按最新“长任务不轮询”规则，使用进程／文件结束事件接续；不重启上一轮每5分钟terra轮询守护。资源保护由scheduler持续维护，结束后做只读复核并追加monitor.log。报告追加primitive-impl-results.md，并局部同步STATUS/TODOs/RESULTS。

接续：V1／R4的KF1仍在32GiB scope下失败，但日志确认辅助域裁剪至约114事件。已做同节点有界栈诊断，并将模型自身Rcon常量选择接入既有lookup_bits（十个有效值及原断言完全保留，普通match不变），R5严格生成通过。新模型候选将在preston运行独立版本实验，4090仅用于V1有界诊断；11条基线复验保持门禁，未通过KF1前不派发、不记数。
