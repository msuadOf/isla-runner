# 简报：区域内写宽被局部具体化后，RAM 写不再被拒（S2）

## 第一步：审查方案（不超过 30 分钟）

完整读 [analysis-store-bottleneck-1128.md](analysis-store-bottleneck-1128.md) 最后一节“再补充：逐叶清单后的判断”，以及 [result-store-leaf-inventory.md](result-store-leaf-inventory.md)。对照源码核对：SB 与 SD／SW／SH 的差别是否确实只在子访问宽 `bytes` 是否为符号；表中列为“本该合成一片”的叶，行为是否真的相同（异常号、`mtval`、内存写、寄存器后态）。审查结论写进报告开头的“方案审查”：同意、有条件同意（写明修改）或不同意（写明反例；不同意就交报告停下）。

## 第二步：确认拒绝点（跑代码取数据）

工作树新建 `.worktree/isla-store-merge-write-20261128`，私有分支 `perf/store-merge-write-20261128`，基点 `isarch@e80727c4`。

用 STORE 冻结输入（`.worktree/isla-load-long-20261126/artifacts/merge2h-store/` 的 `rv64d.ir`、`scenario.toml`），本机 `-T 64`，交 scheduler。拒绝发生在约 650 秒（raw.log 第 92363 行附近），所以 `--program-timeout 900`，外限 990 秒，逐路径限时 900 秒。在一个只用于诊断的提交里，对 `SpeculativeRejectReason::StateEffect` 的每个产生点（`region_merge.rs` 的 `preflight`、`frame.rs` 的 `write_ram`、`transferable_instruction` 分支、`speculative_ram_write` 各返回 false 的分支，以及 `region_merge.rs:1732`、`:2327`）打印产生点标识、函数、pc、当前臂是否为局部具体化后的重放／远程臂、写宽与地址是否具体。回答：SD 的 Q12／Q13、SW 的 Q07–Q10 分别在哪一处被拒，条件是什么；SB 的同一条写为什么通过。数据够就提前取消。

## 第三步：修复（按第二步的根因）

目标：写宽经局部具体化成为有限候选后，各候选臂内的 RAM 写像 SB 一样作为带守卫的写事件留在区域内，回到区域汇合；不改变已有语义，不为 STORE 或 RISC-V 特判，内部优化不加开关。修改前先写红测：最小 Sail 或 Rust 夹具，函数内一次写宽为 {1,2,4} 之一的 RAM 写，前后有分支；断言合并成功、路径数等于按行为区分的最少数，带守卫写事件的取值与逐路径执行逐输入一致。回归：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）、`isla` 套件、Sail I1–I8、MRET。

若根因与 Claude 的推断不同，导致修法需要改变方案（例如涉及事件序列表示或缓存格式），停下，把根因和可选修法写进报告，不要自行选型。

## 第四步：测量

STORE 1800 秒同窗（`--timeout 1800s`、`--program-timeout 1800`、外限 1890 秒，不用 `--on-path-timeout dead`），基线 `e80727c4` 与候选同时跑，交 scheduler，本机 `-T 64`。要交的数据：每个 task 的叶数与每片叶的行为（异常号、`mtval`、内存写次数与宽度、CLINT 寄存器是否变化，同逐叶清单报告的口径，可复用其 `extract_cache.py`）；分叉位置统计；推演拒绝的六个键各多少次；成功根、未完成路径、原生 Z3 检查累计秒；样本 `--check-samples` 复核结果。

报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-merge-write.md`，以数据为主，结论简短。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；私有分支按功能提交（诊断提交与功能提交分开），中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程（不用 nohup、setsid、&），长任务交 scheduler 并在本回合内轮询到结果、写进报告后才结束回合；节点调度交给 scheduler；磁盘卡住的命令直接重试；单步 30 分钟无进展就停下写进报告；总时长上限 5 小时，到点先交报告。
