# 续跑 drop-ordered71：跟进主线、解决冲突、补完原因覆盖

报告已读，删除得很干净。合入 isarch 前还差两件事：

## 1. 跟进主线并解决冲突

isarch 已前进到 `e6ccc523`。新合入的内容有：

- 原子功能，PMA 改为 11 字段；
- 深层表达式迭代化；
- screen4 修复；
- filtered-arms；
- 程序停止修复；
- 内存优化：根事务交付复用主迹事件、出口义务分批认证。

本分支与主线在 `isla-lib/src/smt.rs`、`isla-lib/src/smt/transaction.rs` 上冲突，主要和内存优化的事务交付改动重叠。

- 执行 `git merge --no-ff isarch` 后解决冲突：保留主线的事务交付与分批认证，同时删除严格顺序相关的代码。
- 主线新增的测试也要通过。若有测试依赖已删除的有序模式，就改为无序写法，或者删掉，并在报告里列出。

## 2. 补完原因覆盖

用户只关心测试是否写全。表中还有 23 项“待核对”，逐项给出结论：

- 能用有限 Sail 场景触发的：写成场景，逐输入写死结果和 `join_probes`；
- 确实写不出的：说明原因，并归入第 2 类（需要特定运行条件，例如求解器返回 unknown）或第 3 类（不可达）。
  - 归入第 3 类的，按“删除不可达的拒绝原因”处理，和前面 11 项一样删掉；
  - 归入第 2 类的，若能用 Rust 单测构造出那个条件，就写单测覆盖。

完成后，覆盖表里不应再有“待核对”。

## 验收

- isla-lib 和 isarch 单测通过；
- 全矩阵 0 FAIL；
- 冻结 SD/LOAD 600 秒对照改用 `output/frozen-v3-atomic-20261202/` 的 `rv64d.ir`、`sd.toml`、`load.toml`，与 isarch `e6ccc523` 同机同时运行；
- 构建目录用 `/var/tmp/codex-scratch/isla-loop-exit-tests-20261202/`。

结果追加到 `codex-out/result-drop-ordered71.md`，并更新 `reason-coverage.tsv`。
