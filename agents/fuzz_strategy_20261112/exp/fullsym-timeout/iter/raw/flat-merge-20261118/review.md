# 本次增量审查与修正

仅审 fe2c9e08 之后本任务增量，不扩大到历史实现。

1. 首批5项新行为回归通过；新增配置位置按用户追加改成 execution_limits 顶层，原 region_options 文件恢复到基线字节。
2. 活跃性最初只复用 future_reads，漏掉未来仍需赋值的局部槽位。新增 flat_preserves_slot_assigned_after_join 红测复现 register.rs 的未知寄存器 panic；现仅 flat 调用 continuation_locals，以 recreated_slot_liveness=true 的独立缓存复用同一分析，保留赋值槽位与地址逃逸值。默认分析未改。
3. 临时调用 push/pop 可使两臂 stack_vars 的 CoW 地址不同而内容相同；不能用 Arc 地址认定不同语义。现比较内容一致性，最终直接继承原帧的 caller Arc；返回闭包仍要求同一实例。臂内调用/调用内分叉测试覆盖。
4. 虚拟函数出口可能对应不同 PC 的 End。原型规定只合并同 PC，原断言应改为合法形状拒绝。新增 flat_distinct_return_pcs_reject_without_panic 红测复现 PC=4/2 的 panic；修正为 region_escaped 拒绝，不改默认路径。提交前取消原六项，均未执行，无性能结论。
5. Z3Unknown 错误映射到 solver_unknown 拒绝；没有把 Unknown 视为 UNSAT。义务和根出口仍复用原 wrapper，单根保存点统一回滚；没有发布活动事务 Checkpoint，没有修改 transaction.rs。
6. unordered 只规范排序 AccessLog 足迹，不重排 SMT 定义/断言或实际臂内事件；ordered 沿用原偏序检查。内存写、设备副作用和死臂足迹跨片段清理仍明确不支持。两种模式均做关系/覆盖/最终寄存器差分。

首次默认并行区域套件有一项 merge_diagnostics_execution_is_observational 失败：全局查询计数34/28；串行整组126/5忽略通过。该测试使用全进程查询计数，不能与其他用例并发记账；未改它，原失败留存，不将并行模式写PASS。最终修正后按同样串行口径复验。

仍有风险：只有结构化同分叉配对汇合，没有任意不相关片段全局配对；一次根尝试仍是原子发布，内部成果不独立脱离根回滚；调用栈/lets 保守共享保留；事件模式属于状态/足迹语义，不能据此声称精确并发事件轨迹。完整clause、实际cache恢复/两输入judge结论待实验，未借用基线PASS。

最终修正后：区域127通过/5忽略，新增9项四模式；去重义务14/共享历史4/配置1复验通过，CLI1及release/help/fmt/diff通过。实际六项T32/30秒无panic、执行错误或OOM；各scope均inactive，未再次扩大代码review范围。
