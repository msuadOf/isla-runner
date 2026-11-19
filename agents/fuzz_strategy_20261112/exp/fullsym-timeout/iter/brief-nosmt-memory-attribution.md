# 无 SMT 模式下内存仍然暴涨：内存到底是谁占的（堆分析）

## 目标（围绕它）
前态全符号下 LOAD/STORE ≤2h 产出完整 DAG。无 SMT 实验（result.md「无 SMT 生成 DAG」）：全关模式（`--no-smt`）真实 check 为 0，30 秒终态/分钟 LOAD 142 对基线 11.7、STORE 194 对 68；但 **LOAD 2 分钟在 115.5 秒触 64 GiB OOM**（RSS 斜率约 42 GiB/分钟，对比基线 15 GiB/分钟）。也就是说**内存暴涨不是求解造成的**，去掉 Z3 求解后反而更快地吃满内存。此前 `--memory-stats` 的逻辑分账只覆盖执行帧/checkpoint/solver 容器（约 3 GiB），明确排除 Z3 AST/opaque 存储和分配器，主体内存没有归属。要回答：**这 64 GiB 具体是谁占的**（Isla 的 Rust 结构：执行帧/队列任务/事件缓冲/保存点/路径结果？Z3 的 AST 节点与 Context？分配器碎片/保留？），随时间如何增长，哪几类随路径数/轮号线性或超线性增长。

## 工作树
`.worktree/isla-no-smt-20261117`（分支 `fix/fullsym-no-smt-20261117`，已提交，含全部无 SMT 开关）。在同一分支上追加诊断；不要另开分支。注意：该分支基于旧的 segment-dedup 线，环境变量版延迟作用域等；本任务只用其二进制做实验，不涉及合并。

## 步骤
1. **只读**：读上述报告与 `raw/no-smt-20261117/`（`final-rss.png`、`comparison.json`、`tables.md`、OOM 记录），先列已知：队列任务数、活动任务数、保留终态路径数、`--memory-stats` 各类别随时间的值。
2. **堆分析（不改 Isla 语义）**：用 gperftools（已安装，上轮 CPU 采样用过 libprofiler；若有 libtcmalloc 的堆分析版本 `HEAPPROFILE`/`heap_profile`，用它；这些是诊断用的外部工具环境变量，不进 Isla 配置，Isla 自己的开关用 flag/TOML）对 `--no-smt` LOAD 做堆剖析：本机 `public-Super-Server`，T32，64 GiB scope（写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`），冻结二进制来自上轮 `raw/no-smt-20261117/inputs/`（用修订版全关二进制），**程序 60 秒、包装 70 秒、scheduler 外限 2 分钟起步**（对应 RSS 约 20–40 GiB 时刻），每 ~10 秒落一份堆快照；够判断就停，不够 100 秒，再不够 115 秒前（OOM 前）。预算与外限提交前写明。只在一台机器跑一次。
3. 若 tcmalloc 堆剖析不可用或开销过大：改用 `--memory-stats` 之外的补充——在执行器加**默认关闭（flag/TOML）**的"按类别分账"：Z3 Context 的 AST 数（Z3_get_ast 统计/`Z3_global_param_get("memory")`、Z3 统计的 `memory`/`max memory` 字段）、事件缓冲总字节、队列任务数×平均帧大小、保留路径结果大小；与 RSS 对账，找出差额。TDD：先写失败测试；`cargo fmt`；区域 118 项、去重/义务 18 项不退化。
4. **对账**：RSS ≈ Rust 堆（按分配栈归类）+ Z3 堆 + 分配器开销（碎片/arena 保留）+ 其它；给出每类 GiB 与占比；并给出增长归类：随"活动任务/队列任务数"、随"已保留终态数"、随"PMP 轮号/保存声明项/缓冲事件"哪个成正比（用多个时间点拟合）。
5. **结论**：主因是什么；哪些是通用可压的（例如：终态/排队任务持有完整事件迹但只需要守卫＋读足迹？同一前缀被多个分叉各复制一份而没有共享？Z3 AST 在 Context 里不释放？分配器 arena 保留？），给出最小的通用修正方向（只描述，不实施；Isla 代码不得含 RISC-V/模型名/函数名/位置特判）。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 通用；防御性编程不写 fallback；不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；定位类实验预算由小到大，数据够判断就提前取消。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「无 SMT 内存归因」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/nosmt-memory-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：节点失联、堆剖析不可用且补充诊断也无法对账（写清原因）、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
