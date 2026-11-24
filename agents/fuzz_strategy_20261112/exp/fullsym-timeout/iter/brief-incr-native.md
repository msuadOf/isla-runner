# 简报：增量重写六项改动去掉配置开关，改为原生行为

用户的原则：只是内部实现、不改变外部契约的优化，不要加开关，直接作为原生能力合入；开关也不应放进 `execution_limits`（那是“限制”分类，而这些是内部缓存与改写策略）。

工作树 `.worktree/isla-incr-rewrite-20261124`（分支 `perf/incr-rewrite-20261124`，改动未提交，保持）。

## 要做
1. 去掉六个配置字段：`branch_candidate_sparse_rewrite`、`joint_candidate_sparse_rewrite`、`structural_bool_cache`、`retain_ordinary_prefix_cache`、`reuse_narrow_truth`、`skip_independent_predicate_substitution`（`[execution_limits.path_merge]` 下）：配置结构、CLI、`RegionOptions`、README、specs 全删；新行为成为唯一路径。旧配置里出现这些字段**报错**（项目规矩：不留兼容别名，遇旧字段报错；沿用现有“未知字段拒绝”机制并补红测）。
2. 等价性测试（768 组随机联合断言开／关对比，以及六项红测的“旧路径调用次数”断言）依赖开关：改成测试代码内部的参照实现或测试专用构造参数（`#[cfg(test)]`），不暴露为用户配置。保留“与旧实现结果逐项一致”的检查，不要降低覆盖。
3. 缓存大小等常量（65,536、16,384 等）保持常量，写清来源与理由的注释；不新增配置。
4. 验收：isla-lib release 全库（已知 `i128_to_i64` 除外）、区域臂组、isla 套件、Sail I1–I6、`cargo fmt`、MRET 冒烟（见上一轮命令）通过。不需要再跑 LOAD 长对照；但跑一场本机 `-T 64` 600 秒的短对照确认根数与之前同量级、无新错误。
5. 不 git 提交，不改 STATUS.md；报告 `result-incremental-rewrite.md` 末尾新增「原生化」一节。输出放 /data1，不留脱离进程。
