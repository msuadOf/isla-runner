# 简报：P-G 候选收尾并提交（错误叶认证缺省串行）

工作树：`.worktree/isla-pg-fix-20261124`（分支 `perf/pg-overhead-20261124`，有大量未提交改动，不要丢）。

## 背景
[result-pg-fix.md](result-pg-fix.md)「Astra 审查后」：根错误叶并行认证使候选 CPU 1.19–1.20 倍、掉根；关掉后 CPU 1.00–1.02 倍、成功根 +1／持平。

## 要做
1. 把 `[execution_limits.path_merge.parallel].min_error_leaves` 的缺省值改为“实际上不触发并行认证”（`i64::MAX` 同量级，沿用现有字段类型；README 与配置注释同步，说明原因与数据）。不要删除并行认证代码，仍可显式配置打开。
2. 补一个单元测试：缺省配置下根错误叶认证走串行路径、显式小阈值走并行（复用现有 stage 4 夹具）。
3. `cargo fmt`；区域臂测试组、isla-lib 全库 release 测试（已知失败 `i128_to_i64` 一项除外）通过。
4. 不要 git 提交，不改 STATUS.md。把改动在报告里列清楚（文件、缺省值），写到 `result-pg-finish.md`，先结论后例子。
5. P-G 总开关 `arms_as_tasks` 缺省仍为关。

## 规则
中文；TDD；输出放 /data1；不删 scheduler 队列引用的文件；Codex 不留脱离进程。
