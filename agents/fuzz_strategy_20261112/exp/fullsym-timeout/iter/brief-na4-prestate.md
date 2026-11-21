# 简报：NA4 断言路径在前态合法性上就应排除，而不是作为错误叶保留

## 用户的明确判断（2026-11-21）
全符号 LOAD 里 4,500 多个已检查错误叶全部来自 `pmp/pmp_control.sail:77:6`（`pmpMatchAddr` 的断言：`NA4` 模式要求 `sys_pmp_grain < 1`，而本配置 `sys_pmp_grain=10`）。用户指出：**给定前态之后这条路径根本走不进去**——合法前态里不会出现 `A=NA4 且 G≥1` 的 PMP 配置项；正确行为是：解释执行到 `match ent[A]` 这个条件跳转时，Isla 判断“A 等于 NA4”不可行，于是**根本不进入该分支**（这是 Isla 对任何条件跳转的常规做法，不需要额外的剪枝机制），而不是生成一条断言失败的“错误叶”再花大量 Z3 去认证它（该站点占 Z3 总时间约 25%，3,712 次 check、5,176 秒）。

## 要做的
1. **查清**：全符号前态是如何构造的（`isla/src/isarch/` 下前态生成、PMP 配置项的符号化、CSR 合法值约束的现有配置机制——见 AGENTS 的“Isla 通用＝对 Sail 模型通用：CSR 合法值做成配置，不硬编码进 Isla”）；为什么前态约束没有排除 `pmpcfg.A=NA4 ∧ G≥1`；这条约束在 RISC-V 规范里的依据（`sys_pmp_grain≥1` 时 NA4 不可选；写入时 WARL）以及 Sail 模型里 `pmp_control.sail` 附近对应的写入／读取逻辑。
2. **实现**：用现有的前态合法性约束机制（TOML 配置，不硬编码 RISC-V 名字或函数名到 Isla 通用代码），加入“每个 PMP 配置项的 A 字段在 G≥1 时不为 NA4”的约束，使 `match ent[A]` 的 NA4 分支在条件跳转判断处因不可行而不被进入（不要为此新增任何特判或剪枝机制，只通过前态约束让既有的分支可行性判断得出“不可行”）。约束放在哪、怎么用 Sail 侧符号表达（例如在场景配置里写约束表达式）以现有机制为准，找不到合适的现有机制时在报告里说明并给出最小新增方案。
3. **保持其它语义不变**：不能因此丢掉合法前态的任何路径；`sys_pmp_grain=0` 的场景（NA4 合法）仍须保留 NA4 路径，请用测试覆盖两种 grain。
4. 不关闭 `arm_error_leaf`，不改 Sail 标准行为，不改 `sys_pmp_grain` 的值，不具体化 PMP 配置。

## 验证
- TDD：先写红灯测试（小场景：前态含 PMP 配置，grain=10 时断言臂不可行被剪、无错误叶；grain=0 时 NA4 路径保留）。`cargo fmt --all`；`cargo test -p isla-lib --lib`、`cargo test -p isla-lib --tests`、`cargo test -p isla --lib` 0 失败；`python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug` 退出 0 无新增 FAIL／XPASS；PMP=2 语义签收沿用 `result.md`“PMP=2 语义签收”同口径（原 IR、冻结 `pmp2.toml`、LOAD 0x00008103、两份 r4 输入、逐路径 600 秒，`--path-cache-only` 探索再 `--path-cache-read --judge-resident` 判定）：该签收程序较小，若内存紧张可延后到 long10 结束，在报告里写明是否已做。
- **本机正在跑 long10（占大量内存）：不要跑全符号 LOAD。** 全符号探针由 Claude 在 long10 结束后安排（预期：错误叶数、NA4 位置 Z3 秒数大幅下降）。cargo 用 `-j 4` 以内。

## 约束
- 工作树 `.worktree/isla-na4-prestate-20261121`，分支 `perf/na4-prestate-20261121`，基于 Isla 当前 `isarch`（若涉及 sail-riscv 仓库的 scenario 或前态配置，在对应仓库独立分支做，报告里写明）。git 写操作只在你的分支（`git add` 指定文件，不 `commit -a`，不 push），合并由 Claude 做；不留脱离进程；中文；单步 30 分钟无进展停下。
- 汇报：`result.md` 追加“NA4 前态合法性”一节，先结论后例子；写清约束加在哪、为什么不会丢合法路径、哪些没验证。
