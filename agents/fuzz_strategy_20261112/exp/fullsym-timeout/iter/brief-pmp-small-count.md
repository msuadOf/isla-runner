# 诊断实验：PMP 条目数 0 / 2 / 4 的整 clause 实验（仅诊断，不作交付）

## 目的与口径
用户授权（2026-11-17）：只为定位"PMP 之外是否还有阻塞"，把 `sys_pmp_count` 分别设为 0、2、4 做整 clause 实验。这是诊断，不是 workaround；不得把它的结果当作全符号 64 条目的交付证据，文档里必须写明"仅诊断，count=N"。其余配置不动：usable_count=32、grain=10、PMP 寄存器数组 64 项、全符号前态、非对齐开、九段 PMA、不固定 x1/x2。测试配置用 includes 加载冻结的基础配置副本，只覆盖 `const_primops.sys_pmp_count`（参考 iter/pmp-small-diff-plan.md、iter/raw/ 里已有的 pmp2.toml / base-frozen.toml 做法）。

## 要回答
对 LOAD 与 STORE，在 count=0、2、4 下：
1. 整 clause 能否在时限内完成（无 error/panic/未完成路径）？完成时间、路径数、每路径 pmpCheck 调用次数。
2. 若完不成：卡在哪些函数/位置？（页表遍历 pt_walk@157/@210/@226 等此前 5 分钟 21 个根尝试无一成功；PMP 之外还有哪些阻塞：按预算失败、solver_unknown、超时、RSS。）
3. 完成时间随 count 0→2→4 怎么变（形状：线性/超线性），用于外推。

## 二进制与开关
- 基线：冻结 isarch（witness-fast 即 iter/raw/witness-eval-20261117/inputs/isarch-witness-fast，或你确认的当前基线），defer 关。
- 候选：iter/raw/const-false-dead-arm-20261117 里的冻结 isarch-deadarm，defer 开（开关与上轮 comparison.json 相同）。
- 两者同一配置、同一 -T 32 做配对；不跨线程数比较。

## 时限阶梯（定位类实验规矩）
每项从 **程序 30 秒 / 包装 35 秒 / scheduler 外限 1 分钟** 起；数据不够再 **2 分钟 / 外限 3 分钟**；再不够才 5、10 分钟；有候选已被证明完整完成才允许 ≥30 分钟，最长 2 小时。数据够判断就提前停。每次提交前在文档里写明程序限时与外限。节点：`nodes:["public-4090server"]` 优先，不指定 preston。探针 -T 32。count=0 先跑（最可能完成），再 2，再 4；LOAD、STORE 都做。
不加 `--smt-timeout`（用户说按需启用）；但记录每项最大单次 SMT 返回时间。

## 记录
每项：count、clause、开关、程序/外限、退出状态、终态数（一致路径数）、error/panic/unfinished 计数、最远轮号（pmpCheck 区域）、区域提交次数与种类、每路径 pmpCheck 调用次数分布、预算失败/solver_unknown/timeout 按函数@位置的 Top、RSS 峰值、完成耗时。是否出现 DAG；若出现，用 resident judge 抽几份确认候选开/关结果一致（只做简单核对，不过度测试）。

## 停止判据
- count=0 在 2 分钟内仍无任何一致路径 → 停，写出阻塞函数，交给我定方向。
- 某项完整完成 → 记数据，进入下一个 count，不为刷数据延长。
- 单步 30 分钟无进展、RSS 撑爆 → 停。

## 规则
只读用冻结二进制和配置，不改 Isla 源码、Sail 模型、基础配置；不 commit/push；输出放 iter/raw/pmp-small-count-20261117/；结果追加 iter/result.md 新章节"PMP 条目数 0/2/4 诊断"，更新 iter/status.md；中文，先结论后例子，写清未验证。走 scheduler，本回合内轮询状态直到出结果、写报告后才结束回合；不得 nohup/setsid/& 或自写排队脚本；节点调度交给 scheduler；不要取消或打扰 scheduler 里其他会话的任务。不使用 workaround（不具体化前态、不改条目数组长度、不关 PMP 之外的东西）。不要过度测试。
