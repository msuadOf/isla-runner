# resident judge 分批恢复：实施前设计

基线 caa1b084，指定独立树 perf/resident-batch-restore-20261118，初始干净。不提交、合并或 push；不动其它工作树、模型及基础配置。

ResidentPath 保存 Checkpoint（符号编号和共享 SMT 执行记录）、SamplePath（前后寄存器、返回值、终态、内存事件及守卫）、合并记录、路径签名和纯函数定义。exec 在终态 checkpoint 后保存它们；探索结束才调用 resident。枚举的守卫顺序来自合并记录；judge 通过 bind 固定输入，具体化结果，以反例查询证明 guard_unique 与 post_unique。这些证明只依赖单条路径及具体输入，不需要其它路径的 native solver。

跨路径唯一性由同一个 SampleChecker.counts 的互斥计数维护；第二条路径接纳同输入立即报错。report 从全局计数生成未接纳集合。无需保留跨路径后态或指纹；继续复用 judge_only 和原错误行为即可。所有保存路径及输入继续常驻；只将 native Context／Solver 限制在当前批。所有路径均扫描，不在首次接纳后跳过后续路径。

按签名排序后分批，默认批大小等于 -T，可用 --judge-resident-batch-size 或 [execution_limits].judge_resident_batch_size 正整数覆盖，CLI 优先。每批沿用原 worker/context/solver 恢复和逐输入 barrier；整批判完全部输入，join worker，销毁 solver 和 Context，再开下一批。保留已有 fast 模式独立行为，显式批大小不允许搭配 fast。全局 checker 跨批存活。日志累计恢复及判定时间，逐批记录在驻 solver 数与峰值；原字段含义保留，增加批次信息。输出接受行内容维持原 serde 序列化；多输入多接纳行的跨样本排列原已并行，比较按样本/签名对齐；冻结的唯一一行要求逐字节一致。

先写合成夹具测试：不同路径绑定具体整数输入，单接纳、零接纳与重复接纳；批大小 1/2/全量；输出逐字段/逐字节和完整 report 一致；实际恢复 solver 峰值不超过批大小。区域、去重义务、dump、config、CLI、exec 限定回归及 release/fmt，既有缺 IR 失败单列。

实验逐项走 scheduler：本机 public-Super-Server T32，PMP=2 的已签收两输入与相同 IR/语义配置，逐路径30秒，包装900秒，外限1000秒，MemoryMax/RSS96GiB、swap0。旧68.816GiB作历史参照；当前基线同源码的既有 release 可供单行对照。记录三阶段时间/内存曲线、完整接纳计数与后态。内存低且时间允许后再用4090同二进制、62GiB、同预算补验。30分钟单步无进展、结果不一致、语义变更或>约800行重构停止并报告。
