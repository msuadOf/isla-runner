# 简报：延后义务前缀增量化

## 背景

`isla-lib/src/smt/deferred_assertions.rs` 的 `defer_assertion`（约 `:207`）每记一条延后义务，都调用 `preceding_assertions`（约 `:228`），做两件事：
- 把事务中从 `event_start` 起的全部断言事件拼成一条左深 `And` 链，再 `define_const` 作为本义务的前缀。断言数 n、义务数 m 时，总工作量 O(n·m)，每个前缀定义的嵌套深度 O(n)。
- 为判断断言是否引用 `state.arm.exit_constraints` 里的变量，对每条断言调用 `map_var`：它递归重建整棵表达式，只为做一次成员检查。

在 `test/path-merge` 的 H5 场景（循环每轮都有范围义务）和长跑配置下，这条递归在 debug 构建中途就退出了；真实 LOAD、STORE 长根上的义务和断言也很多，这块工作量也需要降下来。

## 做法

工作树新建 `.worktree/isla-deferred-prefix-20261128`，私有分支 `perf/deferred-prefix-20261128`，基点 `isarch@c21020be`。

1. 成员检查改为迭代遍历变量，复用仓库里已有的变量遍历接口（先查 `Exp::variables` 或已有的迭代式遍历），不重建表达式。
2. 前缀增量化：在延后断言状态里缓存“截至第 k 个事件的前缀符号”，`prefix_k = define_const(And(Var(prefix_{k-1}), a_k))`。新义务只接上上次之后新增的断言，前缀定义深度恒为常数，总工作量 O(n + m)。
3. 不变量（逐条写测试）：
   - 每条义务的前缀与原实现语义相同；
   - 被排除的断言，即引用 `exit_constraints` 变量的断言，要随该集合变化重新判定：集合变化时让缓存失效，或在缓存键里带上集合的版本；
   - 保存点回滚、提交、`event_start` 变化时，缓存同步截断或重建；
   - 已提交兄弟臂的断言仍按原注释的约定处理。
4. TDD：
   - 先写红测：构造上千条断言、上百条义务的事务，在一个小线程栈（例如 256 KiB 的 `std::thread::Builder`）里调用，旧实现应在中途退出或超出计数上界；
   - 新实现下，逐条义务的前缀与参考实现等价（用 Z3 判两者的双向蕴含）；
   - 回滚与 `exit_constraints` 变化各有一条用例。
5. 回归：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）0 失败；`isla` 套件；`make solve-MRET`。再在 `.worktree/isla-pm-phase0-20261128` 的测试运行器里，用本分支 debug 构建的 `isla-property` 单跑 H5：`python3 test/path-merge/run_scenarios.py --bitvector both --path-merge-filter '^H5-' --property-bin-dir <本分支 target/debug> --output-dir <新目录>`；如果该运行器还不支持长跑配置档，就按它当前的方式跑，并在报告里注明。
6. 测量：交 scheduler，本机 `-T 64`，LOAD 与 STORE 各跑一场 600 秒（冻结输入用 `.worktree/isla-load-long-20261126/artifacts/merge2h-store/` 与 `merge2h-load/` 的 `rv64d.ir`、`scenario.toml`，`--timeout 600s --program-timeout 600`，外限 690 秒）。基线与候选同时跑，对比延后义务数、前缀定义的累计节点数、成功根、CPU、峰值 RSS；逐根结果与发布路径签名必须一致。

报告写 `agents/path_merge_calibration_20261128/result-deferred-prefix.md`，以数据为主。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；私有分支按功能提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程，长任务交 scheduler 并在本回合内等到结果；单步 30 分钟无进展就停下写进报告；总时长上限 4 小时。
