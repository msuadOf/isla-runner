# 跟进主线并解决冲突：deep-expr 深层表达式迭代化（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-stack-overflow-20261201`，分支 `fix/stack-overflow-20261201`，当前 HEAD 为 `ede7a05d`，已通过验收。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。
- **构建目录**：`/var/tmp/codex-scratch/isla-stack-overflow-20261201/target`。

## 背景

isarch 已前进到 `25bc20c9`，新合入了三项：

- `0d327ebf`：寄存器组下标拆片；
- `b9814c1b`：有限域选择图按声明位置识别自由守卫，改了 `smt/finite_domain/arithmetic.rs` 的构图入口和 `prefix_index.rs`；
- `25bc20c9`：screen4 修复，其中汇合计划复用 `Exp::infer`，改了 `smt/smtlib.rs`。

本分支与它们在两个文件上冲突：`isla-lib/src/smt/finite_domain/arithmetic.rs` 和 `isla-lib/src/smt/smtlib.rs`。

## 要做的

1. `git merge --no-ff isarch`，解决冲突。两边的语义都要保留：
   - **arithmetic.rs**：
     - 保留本分支的显式工作栈构图和迭代释放；
     - 把主线的“按声明位置查询自由布尔守卫”（前缀索引查询，不再逐一比较历史声明）接入到工作栈版本的同一位置；
     - 两边的回归测试都要保留并通过。
   - **smtlib.rs**：
     - 保留本分支的迭代遍历和类型推断；
     - 主线 screen4 改动扩展了 `Exp::infer` 接受的表达式形式，这些形式在迭代版里同样要支持。
2. 验收：
   - isla-lib 库单测全部通过，含 seg-growth 与 screen4 带来的新测试；
   - `make test-path-merge` 全矩阵，6–8 片并行，只构建一次，0 FAIL；
   - 不必再跑 SD/LOAD。
3. 合并提交说明写成 `merge(smt): 中文描述`，说明冲突是怎么解决的。把结果追加到 `codex-out/result-deep-expr-iterative64.md`，先写结论，然后结束回合。
