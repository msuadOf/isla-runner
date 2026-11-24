# 简报（Astra 续）：保持契约不变，让入口可行性查询本身变快

[result-skip-entry-check.md](result-skip-entry-check.md) 的结论我接受：直接跳过入口查询会改变外部契约（只有一臂可达时，另一臂的 `ReadReg`／合并记录会进入迹；强制合并且预算 0 时退出码 86），所以**不采用跳过**，已恢复基线是对的。

但你测出的事实很有价值：同一个 Jump 两侧输入规模几乎相同（约 8,400 个假设节点、364 条已发布断言），`g` 侧 74.538 秒、`¬g` 侧 0.376 秒，相差约 198 倍；复杂根入口前的原生查询占原生 SMT 时间 82–86%。保持契约的前提下，请找出**数量级**的提速办法（目标：这一类入口查询的总耗时降到 1/10 以下）：

1. **先弄清为什么 `g` 侧要 74 秒**：是 SAT 找模型慢，还是 UNSAT 证明慢？（看结果与模型；用 `Z3_solver_get_statistics`／同输入单独喂 `z3` 命令行并试不同 tactic、`smt.random_seed`、`sat.phase`、`smt.arith.solver`、`qfbv` 专用 tactic 和 `bit-blast + sat`，记录时间）。Isla 的 `--tastic default` 与 `branch_feasibility` 查询当前用哪个 tactic／参数？
2. **候选办法（逐个量化，成立的再做）**：
   a. 两侧并行：`g` 与 `¬g` 各用一个线程（私有 Context，沿用 P-G 的快速入口恢复 0.3 ms 的 Solver 复用机制）同时查，墙钟取较大者而不是和；任一侧先出 UNSAT 就能取消另一侧的某些计算吗？要证明语义不变；
   b. 见证复用：用已有的模型（上一次查询的 SAT 见证）先评估 `g`／`¬g`（`ground::AstEvaluator` 或 `Z3_model_eval`），评估为真即得 SAT 免调原生求解；记录命中率（用第 2 次、第 3 次查询的实际数据）；
   c. 求解器策略：对布尔假设的这类查询换更合适的 tactic（例如先 `simplify + propagate-values + solve-eqs` 再 `bit-blast + sat`）或设 `smt.arith.solver`／`sat.*` 参数；记录每个参数在这几个真实查询（重放断言与假设，参照前一份报告里的输入）上的耗时；
   d. 增量：入口查询与其前面的 `translateAddrWithPBMT@13` 提交查询共享大部分断言，能否复用同一个 Solver 的学习子句（`push/pop` 增量，而不是每次重新装载）。
3. 在真实输入上测（Carbon 的探针与你的重放：Sv39 `sd x5,0(x6)`，本机 `-T 64`），把每个办法的耗时写成表；有数量级收益的做进生产代码：不加开关，不改外部契约（缓存、迹、样本、错误行为不变，路径条数不变，等价性红测）。
4. 验收：同输入下入口查询总耗时降到 1/10 以下，或写明每个办法为何达不到（数据）；回归同上次（isla-lib release 全库除已知 `i128_to_i64`、isla 套件、Sail I1–I6、区域臂、MRET，`cargo fmt`）；LOAD 600／STORE 400 秒短测记录 `outside_smt` 占比与各根时间线（1 倍级差异也如实记录）。

规矩同前：不 git 提交、不改 STATUS.md；中文；报告续写在 `result-skip-entry-check.md` 的新章节「保持契约的提速」。被内容过滤误报打断时原样续跑，用尽就新开会话。
