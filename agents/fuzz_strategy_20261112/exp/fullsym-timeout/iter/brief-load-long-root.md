# 简报：LOAD 三个 `vmem_read_addr@149` 长根（主线，无 PM）的瓶颈定位与优化

事实（[result-long-2h-mainline-1126.md](result-long-2h-mainline-1126.md) 第二轮，先读）：主线 `isarch@f0d13cf2` 2 小时 LOAD 有 3 个独立根到限仍在途，根内已运行 6425–6890 秒、IR 步数 85 万–100 万，最后位置在 `pmpCheck@80`、`sail_mem_read@57`、`read_kind_of_flags@23`；其余根都完成。STORE 只剩 6 条普通路径，LOAD 是离完整 DAG 最远的一项。已知线索：[result-vmem-read-roots-analysis.md](result-vmem-read-roots-analysis.md)（约 55% 在 `checked_mem_read@13` 臂内推演、RAM 读长有限域）、[result-load-read-length-profile.md](result-load-read-length-profile.md)（叶帧 78–84% 在 libz3，`Z3_simplify` 占 41–77%、`Z3_substitute` 15–50%）；PM 侧采样也看到“求具体位长”是热点。

目标：找到这三个根耗时的主要来源，给出通用优化，把根内耗时降一个量级（至少先做到能量化的较大块）。不是只复述采样。

做法：
1. 在工作树 `.worktree/isla-load-long-20261126`（分支 `perf/load-long-root-20261126`，基点 `isarch@f0d13cf2`）构建；沿用主线 2 小时 LOAD 的冻结 IR、场景与命令（`.worktree/isla-long2h-20261126/artifacts/load-path7200/command.json`）。
2. 时间预算由小到大：先本机 `-T 64`、10 分钟起步抓到长根入场后的窗口，用 perf／栈采样（`perf record -g` 或 pstack 多次采样）按“调用方—被调用方”聚合，列出叶帧之上最大的 Isla 函数（谁在调 `Z3_simplify`、`Z3_substitute`、求具体位长）；数据不够再放宽到 30、60 分钟。节点优先本机，需要时 4090，不用 preston。
3. 对最大一项做代价拆分（调用次数、每次耗时、是否重复、能否缓存/增量/跳过），给出能让调用数或耗时降一个数量级的通用办法并实现：不特化 LOAD 或某个位置，不加探索数量上限，不加开关（内部优化原生合入）。
4. 红测先行；`cargo fmt`；isla-lib 全库（过滤已知 `i128_to_i64`）、Sail 场景全集、I1–I8、MRET 不退步；本机 `-T 64`、同一冻结 LOAD 窗口（600 秒与你能拿到的更长窗口）对比基点：成功根与长根进展不退步，长根推演步数或根内耗时的改善如实写数字。

规则：中文；TDD；遵循 `isla/AGENTS.md`；在私有分支阶段性提交，中文提交按功能拆分；不改 STATUS.md、不 push、不改子模块指针；输出放 /data1；长任务交 scheduler 并在本回合内等到结果；磁盘卡住直接重试；终态数量不是好坏判据，看完成性、耗时、叶数最小性、语义一致；**总时长上限 4 小时，到点（或单步 30 分钟无进展）先交报告**；报告写 `result-load-long-root.md`，先结论后例子。
