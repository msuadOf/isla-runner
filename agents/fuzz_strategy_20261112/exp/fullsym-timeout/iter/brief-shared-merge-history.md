# 实现：合并历史（RegionMergeRecord）改为不可变共享，消除深复制造成的内存暴涨

## 目标与证据（围绕目标）
前态全符号下 LOAD/STORE ≤2h 产出完整 DAG；目前内存先撑爆（STORE 在 32/64 GiB 下分别约 226/182 秒 OOM；PMP=2 judge 峰值 68.8 GiB）。无 SMT 内存归因（result.md「无 SMT 内存归因」，堆采样）：**主体是 Rust 区域合并历史的深复制**——91.6 秒快照 RSS 32.96 GiB，其中 Rust 存活堆 31.0 GiB、Z3 仅 0.58 GiB；**24.57 GiB（74.5% RSS）的分配栈经过 `RegionMergeRecord::clone`，其中 24.37 GiB 再经过 `GuardedRegisterRead::clone`**（携带 `value`、字段访问路径、守卫）。增长规律：每个循环调用 63 次前沿折叠，返回前沿的记录条目数为 `10r²−6r+21`（r=1..63，二次拟合 R²=1，r=63 时 39333 条）；64 轮结束后下游区域继续复制已膨胀的历史，81→92 秒 Rust 堆 15.1→31.0 GiB，约 83% 的增量来自记录复制。队列/活动任务数/保留终态数在此窗口基本不变，所以不是路径数造成的。
源码事实（bf1ef7a2 线；请在 isarch 现行代码上重新核对行号）：`isla-lib/src/executor/frame.rs` 的 `LocalFrame::clone`/`freeze_frame` 直接深复制 `region_merge_records: Vec<RegionMergeRecord<B>>`（共享的 `local_state: Arc` 不含这份 Vec）；`merge_record.rs` 的记录与 `GuardedRegisterRead` 派生 `Clone`，内部含 `Vec`、`HashSet`、`Val`、`Exp`；`region_merge.rs::merge_states` 把左右臂相对 base 的记录后缀逐项 `cloned()` 追加；`fold_loop_exit` 合并 previous/next，允许两前沿带着先前轮次的共同记录，重复后缀只改新 ID、不共享载荷。

## 工作树
`.worktree/isla-shared-merge-history-20261118`，分支 `perf/shared-merge-history-20261118`，基于 `isarch@caa1b084`（已建好）。这是**通用的内存表示优化，不是实验开关**：行为/语义必须与现状完全一致，不加开关（若设计确需过渡开关，用 flag/TOML，不用环境变量，并说明）。

## 要求
1. **设计（先写一页进报告）**：把"已完成的合并历史前缀"变成不可变共享段（`Arc` 持有的持久化序列/带共享尾巴的链或分段），帧、循环前沿、臂只持有前缀引用＋本臂新增后缀；`GuardedRegisterRead` 的 `value`/访问路径/守卫载荷也共享（例如 `Arc<...>`）。需要改父记录/臂/ID 时只复制小的位置元数据或新增映射，保留各臂的条件与记录出现次数。**仅把整个 `Vec` 包一层 `Arc` 再 `make_mut` 仍可能每次修改都深复制整段历史，不算解决。** 必须保持事务回滚、作用域、父子关系、读取顺序、path-cache/resident/合并枚举对记录的消费语义；通用实现，Isla 代码不得含 RISC-V/模型名/函数名/位置特判。先找出所有读/写/消费这份记录的位置（文件:行号清单）。**若设计需要改变事务语义或大范围重构（超过约 800 行变动），停下写方案，等用户定。**
2. **TDD**：先写失败/特征化测试——(a) 克隆帧后修改一方，另一方记录不变；(b) 循环折叠 N 轮后记录条目数与现状逐项相同（语义不变，保留二次条目数的"逻辑条目"，但物理分配随共享而线性）；(c) 回滚后记录恢复；(d) 记录的内存占用度量（如分配计数/`size_of` 加共享计数）证明克隆是 O(1) 或仅复制后缀。`cargo fmt`；区域 118、去重/义务 14、转储 7、配置/CLI 测试数目与改动前一致（isarch@caa1b084 基线先记下；7 项缺 `rv64d.ir` 的既有失败保持）。
3. **内存对照实验**（走 scheduler，本机 `public-Super-Server`，T32，64 GiB scope 写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`；不指定 preston；一台机器一次）：同配置、两个二进制（改前 `isarch@caa1b084` 的 release 构建 vs 改后），整条 clause 运行配置（`raw/whole-clause-20261117/` 任务 JSON 为模板，换二进制；开关用 TOML/flag：`defer_exit_check=true`、`lazy_z3_scope=true`、`witness_eval` 等与上轮冻结配置同，诊断 `--memory-stats`，**不用环境变量**；完整 IR、`raw/merge-iterate-20261116/inputs/current.toml`），LOAD，**程序 60 秒、包装 70 秒、scheduler 外限 2 分钟起步**，数据不够 100 秒，再不够 115 秒前停；记录 RSS 曲线与斜率、64 轮提交次数、终态数、已结束根区域分布、`--memory-stats` 逻辑分账；同时用 tcmalloc 存活采样（上轮 `raw/nosmt-memory-20261118/` 的外部 observer 脚本可复用）对比 `RegionMergeRecord::clone` 分配栈的占比是否消失。
4. **语义检查**：PMP=2 两份输入 judge（`raw/lazy-judge-signoff-20261118/attempt2-15m/` 的做法：逐路径 `--timeout=30s`、整进程窗口 15 分钟、本机 96 GiB scope、defer/lazy/witness 开），改后结果必须与已签收结果逐字段一致（sample0 未接纳，sample1 接纳一次且 guard_unique/post_unique 为真，后态一致）；这一步消费合并记录（resident/path-cache），是共享改动的关键语义门，不可省。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 防御性编程不写 fallback；不加无用下划线变量；通用代码不含模型特判。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「合并历史共享」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/shared-merge-history-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：设计需大改事务语义（见 1）、改后 judge 不一致（写反例并停）、RSS 撑爆、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
