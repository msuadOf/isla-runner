# 简报：第 3b 块 —— 活跃性分析与区域图共用同一份"已证明常量不可达"控制流图（第一阶段）

背景：读 impl-3a-result.md（全符号 LOAD 直接 incompatible_state 的 99.01% 是 missing_arm，热点是两处只在一臂出现的临时槽，合并点后不再读取）和 impl-3a-result.md 的 (b) 方案草案、plan-generic.md 第 3 节。根因（已核对源码）：`ir/regions.rs::analysis` 先建区域用 cfg 与保留异常边的 full_cfg，常量传播的 `retain_constant_branches` 只对前者生效；`future_reads` 与 `compute_region` 的额外出口边界却用 full_cfg，于是已证明恒 false 的分支（例如被常量 false 的开关保护的调试打印）在活跃性里重新引入了对槽的"使用"，使本该死亡的局部槽被判定为活跃，`local_variables` 不含它，合并失败。

## 目标
让活跃性分析与额外出口边界消费**同一份**可靠的常量不可达事实：只剪掉通用常量分析已证明不可达的边；其余异常边、回边、未知调用影响一律保守保留。第一阶段不放宽"入口已有槽不删除"的条件，不改 `return`/寄存器/lets/调用者帧/取地址逃逸的处理。

## 硬原则
- 通用：代码、测试、注释里不得出现任何 RISC-V / 模型函数名、寄存器名、PMP/PMA/TLB/CLINT 等硬编码或特例；以 IR 控制流与常量事实为依据。
- 不放松正确性：真实写保护、副作用、异常出口、返回值依赖保持原样；有任何不确定按活跃保留。

## 步骤
1. TDD：先写合成 CFG/IR 小测试（正例：被常量 false 保护的分支里读槽 → 槽现在判为死亡并可被区域合并；负例必须保持活跃：return 槽、被可行分支读取的槽、回边后重读、异常边读取、取地址逃逸、未知调用、常量事实不确定/符号条件、常量 true 保护的分支）。需要用测试证明：剪边只发生在常量证明处，反例不被误剪。
2. 实现：在 `ir/regions.rs`（及相关调用点）统一使用经常量剪枝的图做 `future_reads`、`compute_region` 额外出口边界；保持区域缓存/键、路径缓存 schema 不变（如必须变，停下写明）。
3. `cargo fmt`（不要混入继承文件的纯格式变化）；只跑与本块相关测试与一次 release 增量构建，不跑全库。
4. 验证（本机前台、-T 32、不走 scheduler——用户本批例外；每次外限 ≤ 355s；不留脱离进程）：
   a. E-cfg LOAD（同 impl-2b/exp/cache-fuzz 的设置，固定指令 0x0000b103，DAG-only）改前（第 3a 二进制）与改后各跑一次，开 `--merge-diagnostics summary`：对比 fork、区域调用/成功/拒绝、路径数、诊断 top；
   b. 语义等价（沿用 impl-2b 的做法，不靠路径数）：旧 582 份已认证 corpus 在新 DAG 上 judge-only 全部接纳，并新导出代表与旧二进制 judge 互认；
   c. 全符号 LOAD 一次（同 impl-3a 设置，355s，summary 周期输出）：对比 missing_arm 数量与分布、普通 fork、拒绝分类，如实写（新暴露的下一个拒绝也要列出；99.01% 不等于能消除 99.01% 的拒绝）。再跑一次全符号 STORE 改后看同口径分布（改前用 impl-2c 已有数据）。
5. 若 E-cfg 语义等价不通过或有崩溃/异常，停下分析，不要改验证凑数。

## 范围与规则
- 工作树 `.worktree/isla-genmerge-20261114/`（含第 1、2、3a 未提交增量）；独立补丁存 `impl-3b-evidence/implementation.patch`；结果写 impl-3b-result.md（先结论后例子，区分实测与推断，数据对照表）。不碰 T1 与其他树，不做 git 提交。
- 中文；单步 30 分钟无进展就停下写明现状；不要过度测试。
