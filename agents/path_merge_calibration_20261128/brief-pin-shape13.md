# 简报：回归判据全面写死——划分、逐输入结果、去掉宽松分支（sol high，2026-11-29）

## 背景

用户要求（2026-11-29）：与内部实现无关的行为必须写死为精确期望，不能只看数量。例：输入 {a0,a1}×{b0,b1,c0}，合并结果形状写死为 `ab`、`ac0` 两条；形状不对或值张冠李戴都是缺陷。Claude 的逐场景审查见 [audit-exact-criteria.md](audit-exact-criteria.md)（P1–P5），本任务按它实施。

## 步骤

1. 工作树 `.worktree/isla-pin-shape13-20261129`、分支 `perf/pin-shape13-20261129`，基于 isarch 最新（`f41ed31b` 或之后）。
2. **运行器（P2、P4）**，改 `test/path-merge/run_scenarios.py`，复用现有 `check_paths.rb` 与 `summarize_paths`，不另造平行机制：
   - 新增 off 划分形状：同名 `.off.shape`（格式同 `.shape`），off 模式用同一检查器精确比较。规则：任一模式（off 或合并）的期望条数大于 1 且小于输入域大小时，该模式的形状文件**必须存在**，缺失即场景元数据错误（FAIL）。条数为 1 或等于域大小时可省略。
   - 删除 `expect_paths_merged` 为空时"至少一条汇合记录"的分支；`expect_paths_unmerged`、`expect_paths_merged` 改为必填（`symbolic_loop_report` 场景除外），去掉缺省 2／1，所有场景头部显式写出。
   - `loop_entries` 的值区分 `"symbolic"`（纯符号）和 `"guarded"`（带守卫的具体备选，诊断里的 `guarded`），不再互相接受。L1、L3、L8、L10、L11、L12 按 Sail 语义逐个推出应为哪一种：控制量拆片后的入口应是具体值或 `guarded`，数据实参才是 `symbolic`。
   - README 同步。
3. **场景（P2、P3、P5）**：
   - 给审查 P2 列出的 44 个场景补 `.off.shape`；合并模式条数介于 1 与域大小之间、尚缺 `.shape` 的一并补上。
   - 给 P3 的 17 个场景补 `expected_outcomes`（返回值、后态寄存器、有序访存，含地址、宽度、数据）。
   - **每个期望都从 Sail 源码与语义独立推出**，不得抄当前实现的输出；推导写进场景头部 `intent`／`must_merge`／`must_not_merge`，一两句即可。
   - A24：从语义判断抽象事件的变长实参能否带守卫合并。能合并就把期望改为 1 条；不能合并的，在头部写明表示上的原因。
4. **L16、L17（P1）**：两片在循环出口之后回到同一续点，只有数据不同，按"控制量先拆、数据合并、出口重新汇合"（与 L4 相同），合并模式期望改为 **1 条**，逐输入结果保持现有 `expected_outcomes`。改后实测若仍是 2 条，**不放宽、不标 XFAIL**，记 FAIL 并查清出口为什么不汇合：
   - 修法明确、局部的，在同一分支单独提交修复；
   - 涉及面大的（例如需要改片间交付协议），停下写进报告，由 Claude 定夺。
   其他场景实测与精确期望不一致的，同样处理。
5. **回归**：
   - `make -C isla test-path-merge`（从上层运行，输出放数据盘，不放 `/dev/shm`）。除判据变化引起的差异外，逐格一致；新判据下的每一处差异都要在报告里解释。
   - `python3 -m unittest discover -s test/path-merge`：给新规则补单测，至少覆盖缺 `.off.shape` 报错、`symbolic` 与 `guarded` 不互认、未写条数报错。
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`，仅在改了 Rust 时跑）；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，判据与代码修复分开提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；场景 `.sail` 只改 TOML 头部，不改 Sail 执行体语义；不改 Sail 模型。
- 判据只写与实现无关的行为：划分、逐输入结果、终态，以及场景本身要验的语义计数。区域尝试数、原生查询数、试配次数等仍只作诊断，不写成判据。
- 并行任务：`join-2h13`（2 小时长跑）、`seg-account14`（只读诊断）、`clause-screen2b`。提交前 rebase 到最新 isarch；短测注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录（`/tmp` 不够先清 `/tmp` 旧文件；禁止 `/var/tmp`），用完删。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-pin-shape13.md`，中文：
- 先写结论：运行器改了哪些宽松点；补了多少形状和逐输入期望；L16／L17 与 A24 的结论；哪些场景暴露偏差、如何处理。
- 再写逐场景的期望推导摘要（表格）、实现（文件:行号）、修复（如有）、测试、提交号。
