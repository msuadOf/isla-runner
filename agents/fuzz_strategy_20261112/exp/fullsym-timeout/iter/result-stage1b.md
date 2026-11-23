# 阶段 1b · 区域拒绝后的继续执行与构造子载荷

基于 Isla `e7c88a402514ed731a4664b812a3d61b80c4e2d3`。600 秒 LOAD 基线已经复现 `pt_walk` 五处合计 126 次局部汇合拒绝。同期 38 个根尝试，31 个成功，7 个在途，整根回滚 0 次。候选验证进行中。[基线累计计数](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline/counts.json)

## 实施范围和版本

以 11 月 24 日的任意深度要求为准。当前层把已验证的前沿交给父区域或普通执行，`partial_commit_prefix` 缺省关闭。外层仅有两个不兼容到达项的处理归本轮。分组算法的不动点重试、最少组数 oracle 和 I3/I4 的专门验收归 `perf/min-paths-20261124`。[层级审计](result-outermost-audit.md) · [基线局部化审查](result-nested-localization-review.md)

历史 CLINT 实验中，task 276 和 279 在 `set_X@31` 拒绝，各自从 `set_X@16` 开始的事务只运行了 3.51 和 3.78 毫秒。此前的地址翻译已提交。这个例子不足以支持 carbon 对切点可节省数百秒的估计。[历史根结果](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/historical-within-clint.json)

## 已取得的定向证据

- 未初始化联合、嵌套构造子的正负夹具共六项通过；`pt_walk` 小夹具在启用处理时从两条路径合成一条。固定分支输入后，寄存器、RAM 写入和读回及访存事件次序与普通路径一致；可观察的 Poison 保留原错误路径。[红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/poison/red.log) · [绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/poison/green.log)
- 将用户 Rust 草稿的 5 项用例移植到 `e7c88a40` 后，4 项通过，前缀注入用例失败。返回值对照已通过，但切点前的同一段执行了两次。Sail I1/I2 在基线上分别为 3→2、5→2，属于防回归用例。[Rust 基线](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/any-depth/red.log)
