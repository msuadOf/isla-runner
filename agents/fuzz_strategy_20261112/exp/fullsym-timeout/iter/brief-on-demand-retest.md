# 简报：按需求解（on-demand solve）在最新 isarch 上重测并重新评估

## 背景
isla 分支 `exp/on-demand-solve-20261118` 有 1 个原型提交 `b4c7fc3d`（"按需求解原型：solver_mode = on_demand（默认 incremental），实验用，不合入"），工作树目录见 `git -C isla worktree list`。当时的结论基于旧代码。此后 isarch 已变化很大：平铺与递归共用区域合并、按兼容性分组合并、有限域枚举（无隐式上限）、bv_rewrite 缺省启用、延后查询时剪去恒假分支、保存点增量撤销、Z3 超时判路径死亡等。用户要求：在最新提交上重测并重新评估是否值得合入。历史数据与结论见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（搜索"按需"/"on_demand"）和该分支自带的文档。

## 任务
1. 新工作树 `.worktree/isla-on-demand-retest-20261119`，分支 `exp/on-demand-retest-20261119`：从 isla 当前 `isarch` 头出发，把 `b4c7fc3d` 的实现移植/合入（冲突按新架构重做，保持缺省 `incremental` 不变，`on_demand` 仅作可选）。不得引入环境变量开关；用 TOML 或 CLI flag。
2. 读清实现思路：on_demand 与 incremental 的区别（何时建立求解器上下文、何时断言、何时 check），确认它与新近的保存点增量撤销、延后查询、`bv_rewrite`、有限域枚举、区域事务是否相容；不相容处写明并修复或说明。
3. 红绿测试：区域串行测试在两个模式下都通过；两个模式下语义结果一致（PMP=2 judge，逐路径 450 秒以上）。
4. 对照实验（本机 T32，原 IR，全符号 LOAD，同一二进制同一 `-T`，两个 `solver_mode` 各一次）：120 秒、5 分钟、10 分钟。记录：墙钟、峰值 RSS、区域根成功数、`translateAddr@13` 结束数、在途区域数、SMT 查询次数与总耗时（z3_check）、PMA/PMP 查询中位耗时。再各做一次有 SMT 的 STORE 120 秒对照。
5. 评估：on_demand 相对 incremental 在哪些指标变好/变差；是否与其他性能候选叠加；是否值得缺省打开或合入为可选项，给出建议和依据（通用性、更强的合并能力、更快或更省内存——合入决策以这几项为准，路径数只是参考）。

## 规矩
中文；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑 nosmt-long2 等任务在跑，不要碰其进程与文件；探针对 CPU 竞争敏感，时间指标请写明并行负载情况）；Z3 用官方 5.4（链接到系统 4.13 时对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设；先在修改前的二进制记测试基线，只报新增失败）；git 只在工作树分支提交；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写入 result.md 新章节并给链接。
