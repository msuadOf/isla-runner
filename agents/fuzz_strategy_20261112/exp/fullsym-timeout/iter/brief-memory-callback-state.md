# 简报：修复有状态内存回调在合并时丢失状态（低优先级项）

工作树：从 Isla `isarch` 新建 `.worktree/isla-memcb-20261124`，分支 `fix/memory-callback-state-20261124`。

依据（先读）：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-capability.md`：第 47 行（“设备与带内部状态的读回调”）、第 104 行（“内存回调状态”：串行和远程分支对纯读的准入不一致；有状态 client 即使只有 Symbolic 区域也可改变读后的回调状态；普通帧分叉会分别复制它，双臂合并没有这个状态的选择器；`isla-lib/src/memory.rs:318`、`isla-lib/src/executor/frame.rs:1051`）、第 115 行（建议的复现：复用 `CountingReader`，仅安装为 client 并添加 Symbolic 区域，菱形一侧多读一次，然后两臂在同一指令再读并返回，比较合并关／开两组输入）。

要做：
1. 先写红测试：按第 115 行的复现，构造 `CountingReader` 作为 client 的夹具；无合并时后一次读随前一侧是否读过而不同；合并开启时，当前实现丢掉“读过一侧”的状态，给出同样的值（错误）。红测断言：合并结果必须与普通分叉逐项一致，或在推演读之前明确拒绝（新增拒绝原因，归入 `ReasonCategory` 的合适类别，见近期的 `category()` 实现）。
2. 统一串行与远程分支对“纯读”的准入判据：读回调的 `is_pure_reader`（`memory.rs`）必须在两处都检查；非纯读且存在两臂内存状态不同的情形，要么为该状态加入合并选择器（以臂条件选择两臂各自的回调状态，若回调状态可克隆可比较），要么在准入处拒绝。优先走“拒绝”（保守、不改语义），除非选择器实现简单且有测试证明等价；两条路径都不要静默丢状态。
3. 不改变纯读（`is_pure_reader` 为真）的现有行为与性能；LOAD／STORE 实际模型里 RAM 读是纯读，实测只需确认不退步：LOAD 600 秒（4090 钉点）完成根数与改前相同量级。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-memory-callback-state.md`。

## 公共规则
中文；遵循 `isla/AGENTS.md`；TDD（先红后绿）；`cargo fmt`；不 git 提交；不编辑 `STATUS.md`；不派子代理；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告。同时还有其他 Codex 任务在本机编译、测试，所以**计时类实测不要在本机做**：功能验证（整库测试、Sail I1–I5）在本机，需要 LOAD／STORE 对照的实测通过 scheduler 钉 `public-4090server` 顺序提交（节点忙就让它排队，本回合内等到结果），对照两边必须同一节点、交替顺序。整库验收：isla-lib 与 isla 全绿（已知失败 `primop i128_to_i64` 除外），Sail I1–I5 常规配置全过。缺省值：新增能力的开关先缺省关，完成实测、由 Claude 复核后再改缺省。报告先结论后例子，给出前后数字。
