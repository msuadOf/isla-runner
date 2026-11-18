# 实现任务：defer 推演里延迟 Z3 作用域（push/assert/pop）到真有查询或出口时再建立

## 背景（已测，证据见 result.md "每轮耗时归因"，行 2052 起）
- defer+死臂候选下，64 轮 pmpCheck 区域内零 Z3 查询，但单轮耗时仍随轮号线性增长（约 0.04+0.085×轮号 秒，STORE）。
- 归因（STORE 30 秒，第 2–25 轮拟合）：增长的约 65% 来自 `Z3_solver_push`/`pop`/临时守卫断言（`native_scope`），CPU 采样显示 `Z3_solver_push → smt::context::push → internalize_assertions → theory_bv::internalize_atom → bit_blaster`：没有 check 也会做内部化和位爆破。每轮约 97 次作用域操作、约 48 条守卫断言基本恒定，增长来自单次代价随前缀变大。
- 其余：Frame 克隆/读集合并/COW/事件缓冲约 23%；保存点整表克隆约 3%；构造守卫约 0.3%。

## 目标
在 defer 推演（区域内禁止真实查询）里，不再为每个事务/臂建立临时 Z3 作用域；只维护 Isla 侧状态（保存点、transaction_conditions、完整到达守卫、缓冲事件、读取足迹），等到确有查询或最外层出口时再把需要的断言一次性建立到 Z3。通用实现，Isla 代码不得含 RISC-V/模型名/函数名/位置特判。只改默认关闭的 defer 候选路径，不改默认行为。

## 热点（工作树内）
- isla-lib/src/smt/transaction.rs：`start_transaction_with_guard`（约 154，整表克隆约 193，`Z3_solver_push` 约 243，guard 登记约 249）；`with_transaction_condition`（约 329，push 约 349，pop 约 380）；rollback 的 pop（约 283）、commit 的 pop（约 421）；`guard_transaction_events`（约 495，包装约 524）。
- isla-lib/src/executor/region_merge.rs：死臂 `commit_dead_transaction` 调用点与 defer 路径。
- 沿用现有默认关闭开关（ISLA_REGION_DEFER_EXIT_CHECK 等）；新行为也用默认关闭的独立开关。

## 必须弄清并写进测试的设计点
1. 每个事务/条件是否真的建立过 native scope，必须在创建时记录，不能在关闭时只看当前 defer 标志。
2. rollback/commit 与 push/pop 配对；符号重定义、AST/模型引用寿命。
3. dead transaction 仍写入完整到达守卫的否定（不是无条件 A≠NA4）。
4. 事件访问足迹、读取守卫完整保留；一旦需要 General/RangeProof/模型查询，必须先把延迟的断言物化，语义与现行一致，或沿用现行拒绝。
5. 出口检查前一次性物化；物化顺序与嵌套必须与现行语义等价。
6. 普通非 defer 模式、已有区域套件行为不变。

## 步骤（严格按序）
1. 只读定位：列出 defer 路径中所有 push/pop/assert 站点，哪些可延迟、哪些依赖 Z3 内状态（给文件:行号）。写进 result.md 新章节"延迟 Z3 作用域"。
2. TDD：先写失败测试，放在已有 region 测试模块，沿用合成 IR 夹具：
   - T1：循环多轮、每轮 match，延迟开/关两种合并结果与逐路径枚举前态条件逻辑等价。
   - T2：第 0 轮已匹配并提前返回、第 1 轮才含常量 false 断言的臂，前态保留（死臂带完整守卫）。
   - T3：区域内需要查询/出口物化时，物化后的断言集合与不延迟时等价（UNSAT 差异检查）。
   - T4：断言之后有写出的臂仍被拒绝；符号断言义务行为不变。
   - T5：默认关闭时与改动前行为一致（回归）。
3. 最小实现，让测试通过；`cargo fmt`；区域套件、查询去重/义务套件全过。
4. 小配置 judge：沿用已有 pmp2 小配置（PMP count=2，其余冻结），开/关结果一致（两份具体输入：第 0 项 A=NA4 应被过滤；第 0 项匹配且第 1 项 A=NA4 应被接受且后态一致）。
5. STORE 30 秒对照（同二进制开关对照）：-T 32，程序限时 30 秒，包装 35 秒，scheduler 外限 1 分钟，`nodes:["public-4090server"]`，不指定 preston，不加 --smt-timeout；同时打开 ISLA_PROBE_ROUND_COST=1 比较每轮墙钟拟合斜率、native_scope 斜率、最远轮号、RSS。LOAD 同。
6. 只有第 5 步斜率明显下降（native_scope 份额大幅减少）才升 2 分钟档，并关注出口物化耗时、64 轮提交次数、下游单次查询耗时；否则停下写数据，不加新机制。

## 停止判据
- 某站点无法在不改语义的前提下延迟 → 停，写清原因。
- 测试 T2/T3 无法通过 → 停，写反例。
- 第 5 步斜率无下降，或出口物化成本抵消收益 → 停，写数据。
- 任意单步 30 分钟无进展、RSS 撑爆 → 停。

## 规则
- 只改自己的独立工作树 `.worktree/isla-lazy-z3-scope-20261117`（分支 fix/fullsym-lazy-z3-scope-20261117，基于 fix/fullsym-segment-dedup-20261116@a286b00c）；git 写操作（commit/merge/push）由 Claude 做，你不提交、不 push；不动基础配置、Sail 模型、默认行为、其他工作树。
- 不许 workaround（不用 ordered_symbolic_retries、不具体化前态、不关 PMP/非对齐、不减条目、不按字段特判过滤前态）。
- 防御性编程，不写 fallback；不加无用下划线变量；`cargo fmt`；中文；术语 corpus / corpus entry。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节，原始数据放同目录 raw/lazy-z3-scope-20261117/；先结论后例子；写清未验证项。
- 长任务（第 5 步）通过 scheduler 提交，在本回合内轮询状态直到出结果、写入报告后才结束回合；不得 nohup/setsid/& 或自写排队脚本；节点调度交给 scheduler；每次提交前写明程序限时与外限。
- 不要过度测试，到停止点就停。
