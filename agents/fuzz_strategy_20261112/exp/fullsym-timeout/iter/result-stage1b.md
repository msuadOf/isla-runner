# 阶段 1b · 区域拒绝后的继续执行与构造子载荷

基于 Isla `e7c88a402514ed731a4664b812a3d61b80c4e2d3`。600 秒 LOAD 基线已经复现 `pt_walk` 五处合计 126 次局部汇合拒绝。同期 38 个根尝试，31 个成功，7 个在途，整根回滚 0 次。候选验证进行中。[基线累计计数](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline/counts.json)

## 排期取舍

保留嵌套区域内有互补守卫的操作数重试。最外层 `commit_verified_prefix` 移出本轮。历史 CLINT 实验中，task 276 和 279 在 `set_X@31` 拒绝，各自从 `set_X@16` 开始的事务只运行了 3.51 和 3.78 毫秒。此前的地址翻译已提交。这个例子不足以支持 carbon 对根切点可节省数百秒的估计。[历史根结果](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/historical-within-clint.json)

LOAD 比较沿用同一份配置。新增的局部分片开关保持默认关闭，以便观察 Poison 处理对拆片次数的影响。[基线配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline/scenario-B-retry.toml) · [候选配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/candidate/scenario-B-retry.toml)
