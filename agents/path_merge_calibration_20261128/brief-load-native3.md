# 简报：LOAD `n=2` 首段 `checked_mem_read@6` 原生 SMT 查询 275 秒以上不返回（sol high，2026-11-29）

## 背景

- isarch `2d082383` 的 LOAD 复验（[seg-growth2 结果](result-segment-growth2.md#load-复验)，4090、`-T 32`、600／630 秒）：首片 124.9 秒到 `@277`；`n=2` 首段 210.6 秒 `pt_walk` 返回，读侧 PMP 217–228 秒，`checked_mem_read` 内 PMP 245 秒返回；之后该函数 `@6` 进入的区域里出现**一次原生 SMT check，跑了 275 秒以上**，到程序限时仍未返回。其余窗口原生 SMT check 都是 0。
- 上一版 `63df97b2` 的 LOAD 复验在首片后 129 秒就收尾了，**没有观测到 `n=2` 首段**，所以不知道这是不是 `2d082383`（改了哪些断言进有限域投影、哪些候选能认证）引入的回退。

## 步骤

1. 工作树 `.worktree/isla-load-native3-20261129`、分支 `perf/load-native3-20261129`，基于 isarch `2d082383`。
2. **先判是否回退**：同一调度项在 `public-4090server` 上同时跑 `63df97b2` 与 `2d082383` 的冻结 LOAD（输入、探针沿用 `.worktree/isla-seg-growth2-20261129/artifacts/verify-load-r2/` 的配置；两版二进制各自独立冻结路径，核对远端确实用的是对应二进制——上一轮曾因路径别名误用基线二进制），`-T 32`，程序限时 420 秒、外限 450 秒。记录两版是否在 `checked_mem_read@6` 发出原生 check、何时发出。
3. **定位该查询**：它是哪个入口发出的（分支可行性？`concrete_length`？值投影回退？出口认证？），查询内容是什么（导出 SMT 到文件，记录断言数、大小、主要变量），为什么有限域路径没能认证而落到 Z3（哪一步返回“未认证”）。若是回退，写清 `2d082383` 的哪处改动导致。
4. **修复**（先在报告写方案）：通用、保持语义。优先让有限域路径正确认证或把该判定合理延后；不是让 Z3 跑更久，也不靠超时丢弃。不加开关、白名单、探索限制；不改 Sail 模型。先红后绿：加一个与真实查询同构的 Rust 单测（该查询应不发原生 check 或能在有限域内认证）。
5. **复验**：冻结 LOAD 600／630 秒：`n=2` 首段 RAM 读取时刻、第二段、读侧 PMP 段间比值、`@277` 汇合；同时跑一次冻结 SD 1200／1260 秒核对无回退（`n=2` 第二段写入时刻不晚于 `2d082383` 的 877 秒量级，计时受共享负载波动影响，不必精确）。数据够判断即取消。
6. **回归**：全矩阵 `make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建可放 `/tmp` 独立目录，用完删。
- 有限的带守卫具体值集合不是需要停止汇报的无界循环；若发现次数为不透明符号且无法证明有限的循环，停下汇报。
- 另有并行任务 `seg-carry3` 在改 `finite_domain/scalar.rs` 的守卫化简（跨片、跨段）；本任务尽量不改 `scalar.rs` 的 `guarded_assertion`／`guard_remainder`，必须改时在报告里写明。

## 汇报

`agents/path_merge_calibration_20261128/result-load-native3.md`，中文：先结论（是否回退、查询来源、为何落到 Z3、修后 LOAD 进度、SD 无回退），再写定位、修复（文件:行号）、测试、提交号。
