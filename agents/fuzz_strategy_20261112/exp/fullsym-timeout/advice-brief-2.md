# 全符号 LOAD/STORE 超时：11-15/11-16 实验与结果汇总（第二次请求外部建议，只读）

你是只读顾问，不改任何文件、不跑 cargo/isarch/scheduler。可读源码与下列文件。你的话会被当作"待验证的推断"，所以请明确标出：哪些是读代码得出的事实、哪些是推测；并优先给出**我们没想到的新思路**，而不是复述已做的事。

## 目标与不可动的约束
Isla（Rust，Sail 模型符号执行）对 XiangShan 配置做**前态全符号**的 LOAD、STORE 指令符号执行，生成完整 DAG 缓存：2 小时内无错误、无 panic、无未完成路径。配置 `isla/configs/riscv64_xiangshan_fullsym.toml`（PMP 名义64/可用32/grain 10、非对齐开启、九段 PMA、符号 CSR 等）。**不得**关 PMP/非对齐、减条目、简化语义、改 Sail 模型写法；只能靠 Isla 通用机制（path merging、区域合并、查询成本等）；Isla 代码里不能有 RISC-V/模型专有名字；失败要能回退到不合并，语义保持。

## 已知根因（第一次顾问意见 fable-advice.md 已给出，并已被采纳）
pmpCheck 是 64 轮循环、带提前 return，被拍成一个大合并区域；每轮约626步、60–75 次 SMT 查询；8192 步预算只够~13轮，预算失败一次约985查询，占已结束根成本 87–95%；候选 undo/A–E（缓存复用、缩预算、延迟查询、证明复用）全部没过门。配置二分：符号 PMP 是主因，非对齐放大；关 PMP+非对齐 STORE 588s 完整。LOAD 峰值 RSS 约20GB、STORE 约36GB（耗时是主矛盾，不是内存）。

## 11-15/11-16 做了什么、结果如何（Isla 单线分支 fix/fullsym-segment-dedup-20261116，基于 isarch）
1. 查询去重 53a83324（已合入 isarch）：985→800 查询；匹配形状 900→732；16项回归、6/6 judge。
2. 轮次边界分段合并 7ca5be28 + 出口活跃性修补 6c22584f（裁掉函数出口已死的局部槽）：STORE 2分钟短测热点成功分段21次，预算失败占比 87.2%→0–5%；LOAD 基线 2m 没有已结束热点根，无法对比。**但**"已提交合并/终态"：STORE 10.706→9.576（纯分段）→9.056（叠加去重），RSS 斜率 575→841→859 MiB/min，所以没签非退化。继续帧推进到第15轮（旧根13轮）。
3. 合成一条线 a765e2f4；资源释放 0cef1169（最外层事务结束时释放区域查询资源，红测复现滞留）；滚动前沿收敛 1ea3b6e1（每整轮完成并合并前沿后更新预算）：回归里64个独立符号条件的循环 4条→1条路径，嵌套 5条→1条；30s 探针 LOAD/STORE 分别 125/93 次逐轮收敛；六份 judge 6/6。
4. 回边预算 4a9643b1（真实回边扣费后更新预算，覆盖条件变具体后的尾部）、见证归还 de9e1267（临时只读臂条件结束后归还调用者见证）。
5. 30s 同二进制对照后端：qfaufbv 最多4次、default 7次逐轮收敛，不切换。
6. 原生区域快照 497d38d6（开关 ISLA_REGION_NATIVE_SNAPSHOT，默认关）：28项通过，30s对照结果待取回。
7. **最新现象**：2 分钟真实探针（LOAD/STORE，T32）热点最多只推进到第 10–11 轮，没有一次完整 64 轮根收尾；每轮代表成本约 653 步/64 查询，**每轮 SMT 耗时随轮号明显增长**（Codex 判断瓶颈已从"合并失败"转为"单次 SMT 查询成本"）。已让 Codex 用 30 秒探针量"每轮约束数/断言体积/查询耗时随轮号曲线"，结果未出。

## 想请你回答
1. 为什么单次 SMT 查询成本会随轮号增长？最可能的机制有哪些（约束累积？`pmpMatchAddr` 里的符号位移/掩码/比较的位宽爆炸？ite 链嵌套？Z3 增量状态？）各自如何用 30 秒级实验区分？
2. 有哪些**与已做方向不同**的思路？请至少考虑：把循环按"优先级编码/if-conversion"成一个无分支的 ite 链/位向量公式；循环不变量或摘要（summarization）；对每轮查询做独立子约束切片（cone-of-influence / independent-set slicing）；每轮收敛后重置/规范化累积的路径条件（让约束保持常量大小）；把 PMP 的 64 个条目当成符号数组做一次整体语义编码而不是 64 次展开；Z3 参数/策略针对该形状；预处理（简化、常量传播、等价类）；其他你认为有创新性的。给出适用条件、风险、预期收益、**30秒~2分钟可验证的最小实验**。
3. 当前路线（滚动前沿＋分段）有哪些你认为的**盲点或会翻车的地方**？STORE 分段后"合并/终态"偏低与 RSS 增长更快，你认为最可能的原因？
4. 若只能再做 1–2 件事就能让 LOAD/STORE 跑完，你会选什么？为什么？

## 资料位置（只读）
- 本汇总与第一次建议：agents/fuzz_strategy_20261112/exp/fullsym-timeout/{advice-brief.md,fable-advice.md}
- 11-16 实验全记录：agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/{result.md,status.md}（末节最新）
- 去重结果：agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter-dedup-result.md
- 配置二分与 70 项差异：同目录 iter/result.md 顶部
- 全符号基础配置说明：agents/pathmerge_remote_20261110/fullsym-base-config.md
- 源码（只读）：.worktree/isla-timeout-iter-segment-dedup/isla-lib/src/{executor/region_merge.rs,smt/,ir/regions.rs}；Sail 模型 pmpCheck 在 sail-riscv/model/ 的 PMP 文件
- 汇报：中文，先结论后依据；事实/推测分开标注。
