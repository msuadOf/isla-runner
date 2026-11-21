# 简报：汇合点确定性分组 JoinPlan，并分账 pt_walk 的 finish_arrivals 成本（全函数合并设计阶段 4–6；当前 LOAD/STORE 的下一处阻塞）

## 问题与依据
1. **当前阻塞**（`result.md` "访存请求长度的有限域枚举" 末尾，产物 `.worktree/isla-read-size-20261119/artifacts/final/`）：read-size 合入后，原 IR 全符号 LOAD/STORE 的枚举终止和执行错误已清零，下一处可见阻塞是**页表遍历的到达片段汇合**：STORE 最后 4 条在途采样都在 `pt_walk@61` 的 `finish_arrivals`，LOAD 300 秒还有 9 条停在该点、3 条在 `PPN_of_PTE@21` 的相同阶段；同窗内区域根成功数反而下降（STORE 120 秒 573→4），LOAD 120 秒峰值 RSS 2.86→5.20 GiB。需要先**分账** `finish_arrivals` 中同侧片段折叠、状态汇合、条件读记录、历史后缀的成本，再优化。
2. **确定性分组**：`groupmerge-review.md` 与 `total-merge-design.md` §5、§8 阶段 6：现在 `finish_arrivals`（`isla-lib/src/executor/region_engine.rs`）先整批汇合，失败则回滚后用 `region_engine/join_groups.rs` 按"字符串分桶 + 首次适配逐个试合并"分组；兼容关系不传递（3、x、7 反例：A、B、C 得 1 组，A、C、B 得 2 组），且重复构造（二次工作量）。用户明确：分组应是确定的机械步骤，"能不能合并"是统一判断，外层内层同一策略，不要试合并回退来弥补。

## 目标
1. **分账与优化**：在 `pt_walk@61`/`PPN_of_PTE@21` 一类汇合点，用最小可复现负载（本机 T32，无 SMT，原 IR 全符号 LOAD 或 STORE，120 秒到 5 分钟）给出 `finish_arrivals` 内各类成本占比（同侧折叠 `fold_exit_frontiers`、`merge_states`、条件读记录、历史后缀扫描与重编号、写时复制、化简），针对前 1–2 个热点做通用优化；保留上一轮 PMP 优化的收益（`pmpcheck-cost.md`）。
2. **JoinPlan**：汇合点收齐同一控制延续的到达片段后，先**纯判定**产出分组与每组的构造方法（不先修改求解器状态、不先整体回滚），再按计划**一次构造**每组；"兼容性判定"与"合并构造"共用同一份规则代码（不另写一份会漂移的布尔函数）。分组规则必须是**确定划分**：不依赖到达顺序（FIFO/栈两种 organizer 结果相同；对同一输入集合的所有到达排列得到相同分区）；稳定排序（成员坐标：来源臂/fork 位置等可复现的坐标）。在值合并已基本全函数化（`Val::Guarded`、异宽位向量、union 负载）的前提下，冲突只来自真正不可合并的情形（可达错误、不同控制延续、不可撤销效应、预算等，见 `merge-principle-audit.md` 第 7 节），其余一律合并；批准后的组再报结构不兼容视为不变量错误（panic，附成员与槽位诊断），求解错误/超时仍按区域事务处理。
3. 内层有多少 path，外层就有多少 path 的对应关系：每个已批准的出口类恰好一个继续帧；根发布 k−1 个任务；`merged_groups`、统计、`region_arrivals` 同步。

## 验收
- 场景：`D3`、`D4`、`D5`、`D7`、`D8-permute-five`（需要能固定同一棵树并指定到达排列；运行器补该能力或在 Rust 里测）、`D9`、`S1–S6`（`isla/test/property/nested_merge_*`）；Rust 测试新增 3/4/5 成员的**全排列**一致性（含 I64 的 3、x、7；union 的 P("a")、Q(())、P("c")）、栈与 FIFO 一致、递归与平铺一致、批准后无结构拒绝、重复构造计数为 0（可加计数器断言）。
- 性能：同负载、同 `-T`、相邻运行对照（注明并行负载），记录 `finish_arrivals` 总 CPU、区域根成功数、在途数、RSS。

## 技术路径
读 `region_engine.rs`（`finish_arrivals`、`finish_region`、`merge_states`、`prepare_local`）、`region_engine/join_groups.rs`、`region_engine/organizer.rs`、`executor/region_merge.rs`（`fold_exit_frontiers`、记录与历史）、`primop_util.rs`（`merge_val*`、`build_ite_with_inner`）、`executor/concrete_values.rs`；先写红灯测试再改。注意同一波有其他任务在改 `region_summary.rs`/内存写（memory-writes）和循环/调用（loops-calls），你只动汇合与分组，合入冲突由我处理。

## 通用规矩
中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback，不变量违反直接 panic；不要过度封装；新代码放合适文件，测试放新增测试文件不要堆进已有大文件；复用已有抽象；`cargo fmt`）；工作树与分支如下，基于 isla 当前 `isarch` 头；git 写操作只在该工作树分支，每个逻辑步骤单独提交；本机运行，不用 scheduler，不用 flock（本机同时有其他任务在各自工作树里，不要碰它们的进程与文件，注意 CPU 竞争对时间指标的影响并注明）；Z3 用官方 5.4（`LD_LIBRARY_PATH`/`LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`；构建后用 `ldd` 核对确实链到 `libz3.so.5.4`，若链到系统 4.13 只对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设）；先在改动前的二进制上记失败基线，只报新增失败；不留后台进程，实验在本回合内等到结束；单步 30 分钟无进展就停下写报告。用户原则：所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并，改动面大没问题；通用实现，不特判 RISC-V/函数名/PC/类型名；不加探索限额；不使用环境变量做配置；SMT 与无 SMT 共用逻辑。语义签收：PMP=2 judge（逐路径 600 秒，T32，本机，沿用最近 result.md 章节的命令与冻结输入），样例 0 接纳 0 次、样例 1 唯一接纳、守卫与后态唯一，与既有签收一致。回归：区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge/run_scenarios.py --bitvector both` 全量。汇报先结论后例子，结果写入 result.md 新章节并给链接，列出需要用户拍板的取舍。

工作树 `.worktree/isla-joinplan-20261119`，分支 `perf/joinplan-20261119`。
