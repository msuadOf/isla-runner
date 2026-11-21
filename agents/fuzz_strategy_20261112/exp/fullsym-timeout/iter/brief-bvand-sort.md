# bvand-sort：查清 long5 的 位宽一致性错误（bvand 要求 36 位，实参却有 27 位）

背景：long5（带 SMT 全符号 LOAD，isarch@父仓 5078e03c，Isla fc908dfb）在约 997 秒因表达式构造时发现按位与的两个操作数位宽不一致（36 位对 27 位）退出码 1。原始报错见 result.md 的 long5 章节（`.worktree/isla-long5-20261121/artifacts/A/raw.log#L281792`、`z3-sort-errors.json`）。此前 long4 A 跑 51 分钟没出现该错误，所以可能与线程调度/路径相关；它是 P0（整轮探索丢失）。
目标：定位构造这个 `bvand` 的 Isla 代码和触发条件，写失败的最小单测（TDD），修复，并在 Isla 的表达式构造入口加防御：位宽不一致时 panic 并带上两个操作数的位宽、算子名和（若可得）Sail 站点，而不是把它交给 Z3 的 C 错误。
技术路径：
1. 读 raw.log 报错前后各 200 行和 z3-sort-errors.json，确定线程、最近的 Sail 站点；在 isla-lib/src/smt* 里列出所有直接构造 `bvand`（Z3_mk_bvand / Exp::Bvand 等）的位置，逐一审阅哪些没有保证同位宽；重点怀疑近期新增/改动：结构范围分析与窄化（primop.rs 约 430、smt/no_smt.rs、smt.rs 约 3246）、切片端点有限域（slice-endpoints）、union-width（不同位宽备选并存）、错误叶共享前缀的 selector 认证、guarded 具体值合并。位宽 36=27+9 或 64−28 之类的关系可作线索。
2. 用 git log/blame 判断是哪次合入引入；在冻结 IR 与 long5 的场景上最多用 120 秒探针复现，复现不了就靠构造单测复现。
3. 修复必须保持语义；不加 fallback；`cargo fmt`；相关库测试通过。
可改：在独立 Isla 工作树 `.worktree/isla-bvand-sort-20261121`（基于当前 isarch）、分支 `fix/bvand-sort-20261121`，可 git commit，不 merge、不 push。不可改主工作区和 `.worktree/isla-long5-20261121`。
资源：每次实验程序限时 ≤120 秒，用 scheduler 或本机 T32；Codex 不留脱离进程；单步 30 分钟无进展停下。
汇报：result.md 追加“bvand-sort”章节：先结论（根因、触发条件、修复提交），再例子（出错的具体表达式与位宽），再验证证据。中文，措辞中性（这是 SMT 表达式位宽一致性的正确性修复）。
