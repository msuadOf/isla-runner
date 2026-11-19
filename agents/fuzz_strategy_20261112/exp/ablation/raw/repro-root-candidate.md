# 通用取点可复现性：候选验证

`repro-before/run/reproducibility.json`：3份同路径认证父输入，各4次首请求；9次重复均不同。solver_seed始终559959077。

`repro-trace/formulas/`：12份Rust原始断言／类约束，前三份逐字相同；种子、浮点状态及查询形态一致，无emu或反馈参与。

仅删除 `sample_mutation.rs` 中提前 `drop(parent_solver)`，把父绑定AST引用保留到取点结束，`repro-retain/run/reproducibility.json` 的12次结果全部相同。原因指向父solver符号HashMap析构顺序影响同Context的AST编号回收及SAT取值顺序，约束和随机算法不变。仍待独立通用回归及B0／B1／T实际首请求小跑。

首次通过Z3接口打印SMT导致诊断超时，证据单列，未当作原取点性能。临时诊断代码已从生产通用层撤去。
