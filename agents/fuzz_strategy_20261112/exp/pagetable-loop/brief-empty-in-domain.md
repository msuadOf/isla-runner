# 简报：查清 empty_in_domain 为什么占 55/64（LOAD）和 47/64（STORE）

背景：result-store-and-domain.md 显示，旧域与按香山九段 PMA 的宽域下，64 个抽样守卫类里 empty_in_domain 都一样多（LOAD 55、STORE 47）。域宽不是原因。要查出真正原因。

做法（只读调查 + 小实验，不改 isla 源码、不改 scheduler、不提交 Git）：
1. 读 isla/src/isarch/fuzz/classifier.rs 与 isla-lib/src/executor/merge_enumeration.rs 中 domain_witness 的实现，弄清 empty_in_domain 的判定：在哪个约束集合上、对哪个符号求域内解、结果为 unsat 还是别的。
2. 用 raw/domain-width/ 已有的任务定义与二进制（.worktree/target-fuzz-witness-20261124 或 raw/merged-run/bin 里已用过的 isarch）在 scheduler 上跑（4090/preston，-T 32，120 秒起步），对 LOAD 与 STORE 各取若干个 empty_in_domain 的守卫类，导出其路径条件，指出：这些类的守卫要求地址落在哪里？（例如地址被页表项/PMA/特权检查强制在保留区、需要某个 CSR 取值、满足某条 access fault 条件等。）统计 55 个类按“原因”的分布。
3. 回答三个问题：(a) 这些类是真不可达（域内确实无解，如要求访问 MMIO/保留区的 fault 类）还是求解/建模缺陷；(b) 若是真不可达，它们是否本就该被排除（即 empty_in_domain 是预期行为）；(c) 若有可挽救的类，需要怎样放宽（例如这些 fault 类应该由 reserved_ranges 内的地址去满足，而不是被域排除）。
4. 产出 exp/pagetable-loop/result-empty-in-domain.md，结论先行：原因分类表（类别、个数、代表守卫、是否预期），建议。不要钻牛角尖，数据够判断就停。
