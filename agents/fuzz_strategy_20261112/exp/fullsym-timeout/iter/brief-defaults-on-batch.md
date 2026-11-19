# 简报：合并相关开关缺省打开（第二批）

## 用户原则与依据
所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并；缺省值不得按短测路径数决定。`merge-principle-audit.md`（同目录，第 4 节"哪些缺省值该改"）对各开关给出了建议缺省。第一批 `merge_concrete_values` 已缺省开启并合入 isarch（`80624e91`）。

## 本批要改成缺省开的开关（`[execution_limits.path_merge]` 或对应 TOML/CLI）
1. `prune_constant_branches`：缺省 `true`（Jump 的执行限制决策前消去已知恒真/恒假侧，未知继续走原规则）。
2. `defer_call_effect_checks`：缺省 `true`（对普通调用只延后传递的 StateEffect 检查；直接原语执行前仍检查，`CalleeStateWrite`、未实现 extern 仍拒绝）。
3. 精确有限域识别/枚举 `finite_domain_enumeration`：缺省 `true`（Known 直接复用，Bounded 是包含所有可能值的上界，每项仍受原前缀约束，Unknown 保留原出口；只在消费者需要具体值时枚举；仍无任何隐式候选数量上限）。
4. `merge_poison_slots`：只对已有**静态证明覆盖**的局部消除缺省开；其余活跃槽保持现行为（先读 audit 第 4 节与 `region_engine/poison_slots.rs`，说明你怎么做、不确定处写进报告）。
**不要改**：`arm_error_leaf`（需先让正常与失败同时交付，另有任务）、`filter_model_exceptions`（保持空）、`filter_match_failures`（保持关）、`ordered_events`（保持缺省 false）、各类显式资源限额（保持不限）。

## 任务
1. 工作树 `.worktree/isla-defaults-batch2-20261119`，分支 `perf/defaults-batch2-20261119`，基于 isla 当前 `isarch` 头。
2. 逐个改缺省（`isla-lib/src/config.rs`、`config/path_merge.rs`、`config/region_options.rs`、`executor/execution_limits.rs`、`isla/src/isarch` CLI 与 `isla/specs/isarch-cli.md`、README 及所有写"默认关闭"的测试断言/文档）。显式 `false` 仍可关闭。不用环境变量。库的 `ExecutionLimits::default` 与 `isarch` 符号 DAG 入口（`for_symbolic_dag`）的区别按 audit 第 4 节核对，使 isarch 入口缺省开启，并说明库入口如何处理。
3. 每个开关单独提交（红绿：先写测试断言新缺省，再改）。受影响测试按新缺省更新；区域串行测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge` 场景架子通过。Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设）；先在改动前的二进制记失败基线，只报新增失败。
4. 语义签收：PMP=2 judge（逐路径 450 秒以上，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
5. 记录性数据（不作为是否打开的依据）：本机 T32 原 IR 全符号 LOAD 120 秒、5 分钟，新缺省下的区域根成功、`translateAddr@13` 结束数、在途、RSS、拒绝分布。
6. 若某个开关缺省打开后发现错误或爆炸，不要回退缺省；修根因，写进报告。

## 规矩
中文；本机运行，不用 scheduler，不用 flock（本机另有多个长跑任务，不要碰其进程与文件）；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写进 result.md 新章节并给链接。
