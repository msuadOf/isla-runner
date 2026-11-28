# 简报：L14 修复让真实译址变慢 10 倍以上——改为按控制值拆分递归（sol high，2026-11-29）

## 背景

- [变慢对照](result-loop-split-slowdown.md)：真实 SD 首片首段前两笔 PTE，旧版 `f5e11553` 在 10.7、17.4 秒完成，期间**没有**分支可行性查询；isarch `5a800d56`（及候选 `130832f3`）要到约 80、282 秒，首笔前 `matching_pma_bits_range` 的递归分支做了 9 次实际 SMT 查询、耗 57–64 秒（`sail-riscv/model/sys/pma.sail:108–112`）。
- 引入点：L14 修复 `1d37f0a5`（[结果](result-loop-tests-integrate.md)）——`isla-lib/src/executor/region_merge.rs` 的 `feasible`（约 303–321 行，当前 ~306 行）在“延后区域内发生当前函数的递归重入”时用 `with_region_resume_queries` 恢复分支可行性查询；`try_region`（约 751–764 行）同条件交回普通分叉。它对**所有**延后区域内的递归重入生效，包括 `matching_pma_bits_range` 这种在具体列表上递归、本来不需要查询的情况。
- L14 的真实问题：递归参数是有限的 2 bit 且逐层递减，但合并后参数保持符号，基例 `n == 0` 剪不掉，深度无界增长。

## 方向（Claude 已定）

按“循环展开视角”处理有限递归（能力 R15）：**递归的控制参数在递归调用传参前按有限值拆片**（复用已合入的入口拆片：`executor.rs` 普通 Call 前拆分、`region_merge/loop_control.rs` 候选域、`ir/regions/loop_control.rs` 站点识别），每片参数是具体值，基例自然剪掉、深度有界；然后**撤掉 `1d37f0a5` 那种无差别恢复查询**，或把它收窄到“递归控制参数仍是符号、且不能证明有限域”的情形（这种情形按 R9 报告）。

## 步骤

1. 工作树 `.worktree/isla-loop-split-20261128`、分支 `perf/loop-split-20261128`（当前 `130832f3`，含挂起修复）。
2. 先红：在 `test/path-merge/` 或 Rust 单测里加一个对照——延后区域内对**具体参数**递归（类似 `matching_pma_bits_range` 遍历具体列表）的场景，断言不发起分支可行性查询（用已有统计计数，例如 `[MERGE_STATS]` 或求解器查询计数）。当前实现应失败。
3. 实现：
   - 让 L14 形状（递归控制参数为有限域合并值）在递归 Call 处按控制值拆片；扩展站点识别到“递归调用的、决定基例分支的参数”，不按函数名。
   - `feasible`／`try_region` 的递归重入恢复查询只在拆不了（域不可证有限）时才用；能拆或参数已具体时不查询。
   - 不加开关、白名单或深度限制。
4. 验收：
   - L14 12 格仍 PASS（尤其长跑 recursive／flat），并核对递归入口参数是具体值。
   - 新对照转绿。
   - 真实 SD 300／330 秒（`public-4090server`、`-T 32`、冻结输入同前、探针 `artifacts/evidence/pending/probe.patch`）：首段前两笔 PTE 回到 `f5e11553` 量级（约 10–20 秒）。然后 1200／1260 秒：记录越过 `@106` 后的写侧 PMP、`Store`、`@231`、回边、第二段各段写侧 PMP、`@298` 汇合。LOAD（`scenario-B-retry.toml`，`0x0000b103`）600／630 秒：首段耗时、`@277`。数据够判断即取消。
   - 全矩阵 `make -C isla test-path-merge`（从上层运行）逐格一致或仅新增场景 PASS；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，按功能拆。
- 不改 Sail 模型；判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建可放 `/tmp` 独立目录，用完删。
- 发现符号次数、无界的循环或递归，立即写进报告首段并结束。

## 汇报

`agents/path_merge_calibration_20261128/result-l14-query-regression.md`，中文：先结论（SD 首段是否恢复、后续段写侧 PMP、汇合、LOAD），再写实现（文件:行号）、测试、提交号。
