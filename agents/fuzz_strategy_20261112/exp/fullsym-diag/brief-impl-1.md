# 简报：Isla 通用合并改进 · 第 1 块 —— 建独立工作树 + 状态不兼容诊断（带 flag）

先读同目录 plan-generic.md（方案，含源码位置与验证安排）、result.md、inputs/instrument-notes.md、inputs/instrument.patch。用户已批准按方案顺序实施：诊断(2) → 联合值向量(1，只做第一阶段) → 常量传播(3) → 查询复用(4，A/B 再 C)。本简报只做第 1 块；每块完成后停下汇报，由 Claude 派下一块。

## 硬原则
- Isla 改动必须通用、与 Sail 模型无关：代码、日志、测试里不得出现任何 RISC-V 函数名、寄存器/CSR 名、PMP/PMA/TLB/CLINT 等硬编码或特例。
- 诊断只在显式 flag 开启时输出；flag 关闭时不得有额外计算与输出（性能路径零开销，至少不增加热路径上的分配/格式化）。flag 用命令行选项（如 `--merge-diagnostics`，名字可调整并在汇报里写明），默认关闭。

## 步骤
1. 建工作树（不动 .worktree/isla-fullsym-diag-20261114 及其它现有树，不动根 isla/ 已提交内容）：在 isla 仓库里 `git worktree add` 新树 `.worktree/isla-genmerge-20261114`，分支 `feat/generic-merge-20261114`，基点为诊断树当前 HEAD 31a36d2f10ca6a52d2e380640075f35ecadc91d5；然后把诊断树里的未提交改动（v13 继承修改，`git diff HEAD` 加需要的未跟踪文件）带过来。诊断专用的只读打点（inputs/instrument.patch 那部分）不带入新树，除非它与 v13 改动无法分开，此时保留并在汇报里说明。新树能 `cargo build --release` 即可，不跑全库测试。
2. 实现 plan-generic.md 第 2 节：`incompatible_state` 拒绝发生时，在 flag 开启下输出一条记录——失败的槽（IR 变量名/槽位）、所在函数/pc、两臂值形态（常量/符号/联合构造子/类型/未初始化）、差异类别。日志格式按方案 2.2；汇总计数（按差异类别）在运行结束时输出。
3. TDD：先写小而全的单测/golden 预期（用小型合成 IR 或现有测试夹具，覆盖：常量 vs 符号、构造子不同、一臂未初始化、类型相同值不同；flag 关闭时无输出），再实现。
4. `cargo fmt`；只跑与本块相关的测试与一次编译，不要过度测试。

## 验收
- 新树 build 通过，新增测试通过，flag 关闭时输出与改动前一致。
- 在 E-cfg LOAD（沿用 exp/cache/inputs 的 IR 与场景，-T 32，DAG-only）上用 flag 开启跑一次短诊断，输出能把 incompatible_state 归到具体槽与形态；结果写到本目录 impl-1-result.md（先结论后例子，区分实测与推断）。长任务不要超过 360 秒外限，本机直接前台跑（用户本批例外：本机 -T 32，不走 scheduler），不留脱离进程。

## 范围与规则
- 可写：.worktree/isla-genmerge-20261114/ 、agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-1-result.md。其他一律不改，不碰 T1 目录与进程，不做 git 提交/推送（Claude 做）。
- 中文注释与汇报，先结论后例子；数据放数据盘；单步 30 分钟无进展就停下写明现状。
- 不留脱离进程（nohup/setsid/&）。
