# 简报：阶段 2——令 `consumer_continuation` 穿过纯包装调用，在变长岛之后恢复定长汇合

工作树：从 Isla `isarch` 新建 `.worktree/isla-stage2-20261124`，分支 `perf/stage2-consumer-cont-20261124`。

设计依据（先读）：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-fixedwidth-1.md` 第 3 节（路线 C：变长岛定长汇合，第 137–168 行）与第 4 节“阶段 2”（第 185–195 行）。目标：区域内部出现符号长度的临时值（变长岛）时，现有 `consumer_continuation`（在 `isla-lib/src/executor/region_merge.rs` 及相关文件里搜 `consumer_continuation`）没有穿过“纯包装调用”（只转发参数的调用，如各种 `*_wrapper`、`add_meta`、`bits_of` 一类），导致延续器停在包装调用上，变长值在汇合点被迫整体比较／拒绝。要让延续器穿过这类纯包装，一直走到变长临时值用完、重新回到定长值的位置，在那里恢复定长汇合。

做法：
1. 先读设计文档并在源码里定位 `consumer_continuation` 的现有实现与它的停止条件；列出现状下它在哪些调用形态上停下（用 `result-read-mem-bytes.md` 与 LOAD 日志里 `sail_mem_read@78` 附近的实例）。
2. 定义“纯包装调用”的判据（被调函数体仅有参数转发、无寄存器／内存／事件副作用、返回值只依赖参数），实现判定并让延续器沿它走；判据要保守：拿不准就不穿。
3. 恢复定长汇合：变长临时值在包装调用返回后不再被后续使用（或已收束为定长值）时，把汇合点推到这里；不得改变任何可观察状态（寄存器、内存、事件顺序、延后义务）。
4. 测试：Sail 场景或 `isla-lib/src/executor/tests/` 夹具：一个函数含符号长度临时值，经两层纯包装调用，两臂合并；断言合并后路径数、事件序列与普通分叉等价（`equivalent_paths`）；再加反例：包装调用有副作用时不得穿过。红测先写。
5. 实测：LOAD 600 秒（4090 钉点，开关开／关各一次，交替）：翻译根与 `vmem_read_addr@149` 的逐根耗时、拒绝原因计数；看 `sail_mem_read@78` 前后的合并是否更早完成。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage2-consumer-continuation.md`。

## 公共规则
中文；遵循 `isla/AGENTS.md`；TDD（先红后绿）；`cargo fmt`；不 git 提交；不编辑 `STATUS.md`；不派子代理；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告。同时还有其他 Codex 任务在本机编译、测试，所以**计时类实测不要在本机做**：功能验证（整库测试、Sail I1–I5）在本机，需要 LOAD／STORE 对照的实测通过 scheduler 钉 `public-4090server` 顺序提交（节点忙就让它排队，本回合内等到结果），对照两边必须同一节点、交替顺序。整库验收：isla-lib 与 isla 全绿（已知失败 `primop i128_to_i64` 除外），Sail I1–I5 常规配置全过。缺省值：新增能力的开关先缺省关，完成实测、由 Claude 复核后再改缺省。报告先结论后例子，给出前后数字。
