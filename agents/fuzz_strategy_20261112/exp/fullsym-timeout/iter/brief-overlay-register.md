# 简报：OV 延伸——寄存器值里的向量保留写日志，不在发布时展开成 64 个槽

背景：OV（`OverlayVector`，[result-overlay-vector.md](result-overlay-vector.md)，已合入 `isarch`）把符号下标向量的写入记成写日志，向量 `DefineConst` 降了 18×，但第二次 `lookup_TLB` 原生查询没提速。调查结论见 [result-ov-second-query.md](result-ov-second-query.md)（先完整读）：交给 Z3 的公式只少了 6.6% 的节点，因为第一笔寄存器写发布时 `publish_register_writes`（`isla-lib/src/executor/region_engine.rs` 约 645 行）调 `materialize_last_write`，把执行帧里寄存器值也替换成逐槽的普通向量（128 个定义），下一次读又逐槽选择（256 个定义），Z3 仍要搜索展开后的路径约束。

目标：把“写日志”一直保留到真正需要普通向量的地方（可观察事件、最终出口、与普通向量的比较/拼接），让后续读只做 `read_index == write_index` 的一次比较，再合取写守卫；不再在寄存器发布处展开。

技术路径（先读代码再动手，不改方案）：
1. 读 `isla-lib/src/primop_util/overlay_vector.rs`（`OverlayVector` 的写日志、读、收口）、`isla-lib/src/register.rs` 约 333 行（寄存器执行值的覆盖）、`region_engine.rs` 里 `publish_register_writes` / `materialize_last_write`、`smt.rs` 约 3515 行定义绑定。
2. 保持“收口”语义不变：任何会让向量被观察的出口（写事件导出、寄存器写入事件、断言/比较的普通向量参与、路径汇合时的值等价比较）都仍收口成普通向量，导出值与定义使用同一检查点，回滚、最后一次写入优先、越界检查、符号下标读的守卫语义与现在完全一致。
3. 对“基值均匀、只有一笔已验证写入”的向量，后续读只需 `read_index == write_index` 一次比较（有写守卫时再合取）；多笔写入按写日志顺序递归，仍不展开 64 槽。
4. 通用，不为 TLB 或某个寄存器特化；不加探索数量上限；不加开关（内部优化原生合入，不改外部契约）。
5. 红测先行：加一个小测试，构造“寄存器写入 64 槽向量一笔 → 另一函数里符号下标读一次”，断言发布后执行帧里该寄存器值仍是写日志、读生成的定义数为常数而非 64 倍；再对照展开版本断言读到的值逐输入等价（随机 + 边界下标）。再加回滚后读、两笔写入最后写优先、汇合（region merge）后读的测试。

验收：
1. `cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）、`isla` 套件、Sail 场景全集、I1–I8、MRET 不退步；红测由红到绿。
2. 采集对照：在 LOAD 的短复现窗口里（报告里的固定 LD、`.worktree/isla-overlay-vector-20261125/artifacts/probe/`）重复“向量定义数／第二对检查的 Z3 内部墙钟／不同 AST 节点数”三项，对比基点 `isarch`（`c06bd9a4`）。目标：第二对检查的不同 AST 节点和 Z3 墙钟下降到 1/3 以下；达不到也如实写数字，不丢弃。
3. 本机 -T 64、600 秒 STORE 与 LOAD 各一场（交 scheduler，沿用 `.worktree/isla-merge-complete-20261125/artifacts/` 里上一轮对照的冻结 IR 与配置），成功根不应系统性少于基点同窗。

规则：中文；TDD；遵循 `isla/AGENTS.md`；在私有分支 `perf/overlay-reg-20261126`（工作树 `.worktree/isla-overlay-reg-20261126`）阶段性成果后提交，按功能拆成清晰的中文提交；不改 STATUS.md、不 push、不改子模块指针；输出放 /data1；不要留脱离会话的进程，长任务交 scheduler 并在本回合内等到结果；磁盘卡住的命令直接重试；报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-overlay-register.md`，先结论后例子。
