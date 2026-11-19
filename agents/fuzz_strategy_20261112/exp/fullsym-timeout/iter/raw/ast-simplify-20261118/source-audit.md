# 只读源码核对（fe2c9e08）

结论：送给solver前的化简和Z3结构共享均已存在；Rust Exp本身是树。离线导出已经经过原有定义与断言化简，不能从导出图反推所有原始Rust树的分配大小。

- `isla-lib/src/smt/smtlib.rs:160`：`Exp<V>` 使用 `Box<Exp<V>>`、`Vec`，derive Clone/PartialEq，无驻留表或结构共享句柄。`eval:419` 消费树并递归做具体位向量运算、布尔恒等式、常量切片、扩展、常量拼接、常量/同臂ite；并不是每个构造入口都会自动调用eval。
- `isla-lib/src/smt.rs:2428`：translate_exp递归调用Z3构造器；Var从decls取得已有Ast并clone引用，不递归复制变量定义。`DefineConst:2665` 翻译、化简后放decls，不创建等式断言；改绑会替换表项并失效已有知识/见证。不是把每个变量定义都展开成独立Rust树。
- `Ast::simplify:1025`：Default调用Z3_simplify；其它策略已有push_ite_bv/bv_le_extra/bv_sort_ac。`z3_assert:2590` 和DefineConst均先化简；`check_sat_with_strategy:3041` 目标也先化简，恒假可直接UNSAT，恒真仍检查路径。
- `smt/transaction.rs:556`：未发布事务断言在查询时逐条translate_exp，**此处没有单独simplify**，随后与活动作用域条件一起传给check/独立solver；因此“所有原生assumption均已提前化简”不成立。已发布前缀、定义和目标各有上述原有化简。
- `smt/dump.rs:608` 附近 slow_query_artifact 重放checkpoint，然后读取重放solver的断言并导出，重放通过z3_assert会化简；导出是完整可满足性查询，但不保留原进程增量搜索状态，也不能视作未化简原assumptions的逐节点副本。
- 同官方Z3 d6c9b4fbb，`src/ast/ast.cpp:1666` 的 register_node_core 用m_ast_table.insert_if_not_there做AST hash-consing；等结构节点复用原有节点。离线脚本对每份公式的所有带参应用重新构造并验证实际句柄相同，不靠文件哈希判断语义有效性。

解释范围：树/DAG差额量的是重复出现次数；已经共享的子图不能再按该差额宣称新增的内存或位爆破收益。逐子节点化简仅为离线评估代理，不是已实施的Rust候选。
