# 实现并试验：汇合点立即合并（自底向上、保留已完成工作）——借鉴 Angr/Veritesting 的"到汇合点就合并"

## 目标与原因（用户 2026-11-17/18 决定）
用户想借鉴 Angr 的做法：把两个跳转之间的指令当作基本块，在汇合点立刻合并，已完成的内层合并成果不要因为外层失败而作废。已有只读评估：[angr-solverfree-eval.md](angr-solverfree-eval.md)（A–E，尤其 B 节"对照 Isla：已有局部汇合，缺少可保留的工作边界"与 B.3/B.4 的最小通用改法方向）、[three-blockers.md](three-blockers.md)（B：`pt_walk`（`sail-riscv/model/sys/vmem.sail:72`）一次外层区域尝试跨多层递归共享 8192 步，外层失败会撤销内层成果；C：`get_X`/`split_misaligned` 的必需查询被拒，整次区域回退）。

注意动机已变：步数预算在 defer 候选的真实运行里没有再耗尽（见 result.md「区域预算可配置（-1 关闭）」），所以本任务**不再只盯预算**，而是针对**"区域因任何原因被拒绝/回滚时，已完成的内层合并成果被一并撤销"**这一浪费：整条 clause 运行里已结束根区域的结果分布是 success 199、solver_unknown 35（必需查询被拒）、region_escaped 81、state_effect 4、未结束 4（见 result.md「STORE 64GiB 整条运行（本机）」）。目标是让内层已完成的合并成果在外层失败时保留，减少重复推演，并让页表遍历这类递归/嵌套结构不依赖"一个区域包住整个递归"。

## 工作树
`.worktree/isla-eager-join-20261118`，分支 `fix/fullsym-eager-join-20261118`，基于 `fix/fullsym-no-budget-20261117@8c2aef57`（已建好；该分支带 `region_step_budget`，-1 关闭预算，本任务的对照里统一把预算设 -1 以排除预算干扰）。祖先链：lazy-z3-scope@96549e16 ← no-budget@8c2aef57 ← 本分支。

## 步骤
1. **只读设计（先写进报告，不超过一页）**：读 `isla-lib/src/executor/region_merge.rs`（区域/事务/嵌套/分段/按轮折叠/非 End 汇合点/汇合点 stash 的现状）与 `isla-lib/src/ir/regions.rs`；回答：①现有"内层先合并"在失败传播时为何撤销内层成果（事务回滚点，行号）；②最小的通用改法：让已成功的内层子区域在提交时变成外层可继承的"已完成前沿/保存点"，外层后续失败只回滚到该保存点而不是区域起点；③递归调用（跨函数帧）怎么处理（调用边界上的合并、返回值与调用前后活跃局部值的携带）；④与已有机制（嵌套区域、分段、非 End 汇合点、segment-dedup 分支的出口活跃性修补）的关系——能复用的复用，缺什么写清；⑤风险（读取足迹/事务状态/断言义务/内存事件的携带，不能丢活跃值、不能提前发布未验证的内存读）。**若发现该改法需要大范围重构（超过约 800 行变动或要改事务语义）：停下，写出方案和理由，不实施，等用户定。**
2. **TDD 实现（默认关闭，flag/TOML 开启，不用环境变量）**：开关例如 `region_eager_join`（名称自拟）。先写失败测试：合成 IR——(a) 嵌套区域，内层可合并、外层后段遇到必需查询被拒（RangeProof/General 在 defer 下返回 Unknown）→ 默认行为整个回退普通分叉；开启后内层成果保留，仅外层后段回退，终态集合与逐路径枚举逻辑等价；(b) 类 `pt_walk` 的递归函数（每层读一个符号值、判有效/非叶、递归 level-1，终止于 level 0），默认下一个区域包整个递归；开启后按层提交，结果与逐路径枚举等价；(c) 默认关闭时行为与改动前完全一致（回归）。`cargo fmt`；区域套件（118 项）与去重/义务套件（14 项）不退化。
3. **真实对照实验**（走 scheduler）：冻结整条 clause 运行配置（`raw/whole-clause-20261117/` 任务 JSON 为模板；程序换成本工作树新构建二进制并说明构建方式；T32、defer、见证快路、lazy scope、`region_step_budget=-1`、诊断全开、`--memory-stats`）。LOAD 与 STORE 各：开关关 vs 开，同二进制同 T32，**30 秒起步**（外限只比程序限时多收尾），数据不够 1–2 分钟，再不够 5 分钟。节点：本机 `public-Super-Server`（64 GiB scope 写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`），一台机器只跑一次，不指定 preston。记录：已结束根区域结果分布（success/solver_unknown/region_escaped/…）、作废线程秒（被拒绝区域的已做推演线程秒）、PMP 64 轮提交次数、终态数/分钟、已返回查询数与耗时、RSS 曲线与斜率。
4. **语义检查**：PMP=2 两份具体输入 judge（`raw/lazy-pmp2-judge-20261117/` 的做法：逐路径 `--timeout=30s`、整进程观察窗口约 5 分钟、本机 64 GiB scope），开关开/关两侧结果必须一致（sample0 未接纳，sample1 接纳且后态一致）；若开启侧 OOM，写明不作签收。

## 规则
- 只改自己的工作树；git 写操作（commit/merge/push）由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 通用：Isla 代码不得含 RISC-V/模型名/函数名/位置特判；防御性编程不写 fallback；不加无用下划线变量；新开关用 flag/TOML，**不用环境变量**。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「汇合点立即合并」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/eager-join-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：设计需要大范围重构（见步骤 1）、RSS 撑爆、开启侧语义不一致（写反例并停）、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
