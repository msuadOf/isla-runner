# 简报：第 3a 块 —— 诊断 summary 支持周期输出/被终止时也能落盘，并在全符号 LOAD 上取到失败槽分布

背景：读 impl-2c-result.md。第 2 块在 E-cfg 有效（TLB 式下标枚举占 fork 43%），但在全符号上趋势不明：按"每个已收集终态对应的 fork 数"算，LOAD 改前 6149/3957≈1.55、改后 3657/2361≈1.55，几乎不变；STORE 1.54→1.47。说明全符号的主要拖累不是下标枚举，而是 `incompatible_state`（LOAD 占拒绝约 80%，热点在 pmaCheck@3 与 clint_load）。第 1 块在 E-cfg 上已把这类拒绝分解为"一臂有变量、另一臂没有该变量"（missing_arm）与初始化形态差异，但全符号上因进程被 timeout TERM 终止，summary 只在收尾输出，从未落盘，拿不到失败槽分布。

## 任务
1. 改第 1 块的诊断（`isla-lib/src/executor/stats/merge_diagnostics.rs` 及接入处）：summary 在 flag 开启时除收尾外，还须**周期性**输出（跟随已有的周期性统计快照，沿用其节奏），并在收到 SIGTERM/被终止前尽量落盘一次（沿用现有信号/超时处理方式，不新造复杂机制）。flag 关闭时仍零额外开销。保持通用：不得出现任何 RISC-V/模型名硬编码。
2. TDD：先写测试（周期输出至少触发一次；关闭时无输出；现有第 1 块测试仍过）。`cargo fmt`（不混入继承文件的纯格式变化），只做相关测试与一次 release 增量构建。
3. 用改后二进制在全符号 LOAD（沿用 impl-2c 的同一设置：-T 32、path merging、default、DAG-only、355s 外限、--merge-diagnostics summary）跑一次，取得 `incompatible_state` 与其他拒绝的失败槽/两臂形态/差异类别分布（前 10 及占比，区分 missing_arm / init_mismatch / 值不同等）。如果在 355s 内周期输出能落盘就用最后一次周期输出。
4. 在 impl-3a-result.md 里回答两个问题（先结论后例子）：(a) 全符号 LOAD 的 incompatible_state 主要是哪种形态——是否仍是"只在一臂出现的临时变量"（missing_arm）？占多少？这些槽在合并点之后是否会被读取（用 IR 的活跃性或源码核对说明；如果合并点后不再读取，则可通用地丢弃，请给出判断依据和需要的通用分析，不要实现）。(b) 据此给出下一块（通用的"未被后续读取的槽合并"或其他）的方案草案：判定条件、正确性论证、风险。只给方案，不实现。

## 范围与规则
- 工作树 `.worktree/isla-genmerge-20261114/`（在其上继续，含第 1、2 块未提交增量）；只改诊断相关文件和测试；独立增量补丁存 `impl-3a-evidence/implementation.patch`。不碰 T1 与其他树，不做 git 提交。
- 本机前台、-T 32，不走 scheduler（用户本批例外）；不留脱离进程；单步 30 分钟无进展就停下写明现状；中文；先结论后例子；不要过度测试。
