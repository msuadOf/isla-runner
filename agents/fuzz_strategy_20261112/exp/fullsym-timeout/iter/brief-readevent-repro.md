# 简报：复现并确认"寄存器读事件在分组后缺失"

## 背景
astra 审查 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/groupmerge-review.md`（"路径、守卫和状态实际保留到哪里"一节）按源码推导出一处可能的缺陷，未运行验证：
- 区域合并里，同一寄存器 R 的读事件做了去重：`isla/isla-lib/src/executor/region_merge.rs` 的 `AccessLog::record_read`（约 97 行）、`promote_initials`（约 1243 行把 `published_reads` 提升给后续兄弟）；`executor.rs` 约 196 行发布读取。
- 场景：四个叶子，每个叶子在写字符串前读取同一个受跟踪寄存器 R（入口和公共前缀都不读 R，R 在臂内也不写）。首个叶子发布的 `ReadReg(R)` 归该叶子所有。后续兄弟实际读 R 时，`record_read` 记入自己的读足迹，但因为"已发布"返回 false，不再发布事件。四个字符串两两不同，最终分到四个不同组；后读兄弟的组投影不到首个兄弟的非 SMT 事件，于是该组的完成路径迹缺 `ReadReg(R)`。后果：isarch 前态收集（`isla/src/isarch/samples.rs` 约 289 行）用写入前的 ReadReg/AssumeReg 补齐未初始化寄存器，缺事件可能导致前态缺该寄存器或 judge 结果错误。
- 现有测试 `isla-lib/src/executor/tests/region_merge_tests.rs` 约 375 行有"四个叶子的 I64/字符串变体"夹具，可作起点。

## 任务
1. 工作树 `.worktree/isla-readevent-20261119`，分支 `fix/region-read-event-20261119`，基于 isla 当前 `isarch` 头。
2. 先写红灯测试复现上述场景：断言**每个最终完成路径组**的事件迹各自含有 `ReadReg(R)`（按该组的读足迹），并对比不合并执行的事件迹（语义基线）。flat 与 recursive 两种策略都测。能复现就保留为回归测试；不能复现，写明原因（例如另有机制补发），并给出证明或测试证据。
3. 若复现成立，评估并实现最小的通用修复：让被复用的读事件对所有实际消费它的臂与守卫可见，或按每组的读足迹重建该事件；保持"首次读取先于使用其值"的定义，区分真实重复读（保持既有"合并必须保留重复读取次数"一类测试通过：review23 等）。不得特判 RISC-V 或寄存器名；SMT 与无 SMT 共用同一逻辑。修到绿。
4. 区域串行测试与相关测试通过（Z3 用官方 5.4；若链接到系统 4.13，对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设）。已知环境副作用会让一批旧测试失败，请先在修改前的二进制上记基线，再对比，只报新增失败。
5. 不跑长实验；若要做语义签收，只跑 PMP=2 judge（逐路径 450 秒以上）。

## 规矩
中文；本机，不用 scheduler，不用 flock；git 只在工作树分支提交；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论（是否复现、是否修复、影响面），再例子，写入 result.md 新章节并给链接。
