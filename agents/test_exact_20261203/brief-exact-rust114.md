# Rust 测试期望写死 exact-rust114（sol high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-exact-rust114-20261203`，分支 `test/exact-rust114-20261203`，基于 isarch `2999b588`。

规则（必读）：`/data2/baiyifan/workplace/isla-runner/AGENTS.md` 的“回归测试期望一律写死”一节。盘点清单：`/data2/baiyifan/workplace/isla-runner/agents/test_exact_20261203/audit-haiku.md` 第二、三、四节（行号是盘点时的，先按源码核对）。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物和日志放工作树内（`codex-out/`、`.tmp/`），不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。`codex-out/` 不进提交。中文注释与报告。**本任务只改测试代码，不改被测的实现代码。** 不碰 `test/path-merge/`（另有任务）。

## 做法

对清单里每一处断言：

1. **A 类（区间、上下限）**：先跑该测试拿到实际值（临时 `eprintln!` 或 `dbg!`，改完后删掉），改成 `assert_eq!(实际, 确切值, "说明这个值是什么")`。原断言的意图若是“上限防爆炸”，确切值同样能拦住爆炸，直接替换。
2. **C 类（只查存在、非空、`> 0`、`is_some`）**：改成比较确切的条数、确切的值或确切的结构（例如 `assert_eq!(records.len(), 3)` 加关键字段的 `assert_eq!`）。`take_stashed_model().is_some()` 这类，改成用模型求出关键变量的值并 `assert_eq!`。
3. **第四节“待确认”**：
   - 两种做法的相对比较（如 `direct_checks < sparse_checks`、`test_query_count() > before`）改成两边各自的确切值，或确切增量；
   - 符号编号 `>= first_symbol` 这类只为排除别名、本身不是被测结果的，可以保留，在报告里逐条写理由；
   - 效果格序 `>=`、fuzz score 相对大小，若测试意图本身就是序关系（单调性），改成断言具体的两个值各是多少；若做不到，保留并写理由；
   - `reg_list().contains(...)` 改成比较完整列表。
4. **不确定性的值**：如果实际值随线程调度、哈希顺序、时间或内存分配变化（例如 `task_queue_tests` 的峰值、按线程数分区、置信区间、字节数），先想办法让测试确定（固定单线程、固定种子、固定输入顺序），再写死。实在无法确定的，**不要删测试、不要退回区间**，保留原断言并在报告里列出原因，由 Claude 决定。
5. 每改完一个文件就跑该文件的测试，确认通过且连跑 3 次结果相同（判断确定性）。

**不许**：为了写死而改实现代码；把断言删掉；把确切值改成区间或容差；只写 `assert!(x == y)` 而不给说明信息。

## 验收

- `cargo test -p isla-lib --release` 和 `cargo test --release`（isla 主 crate 的测试，含 isarch）全过，连跑 2 次结果一致。
- `cargo fmt --all --check`。
- 不跑 path-merge 全矩阵，不用 scheduler。

## 停止条件与报告

- 总时长上限 4 小时；单步 30 分钟没有进展就停下汇报。
- 按模块拆成几个清晰的提交，格式 `test(模块): 中文描述`，例如 `test(finite-domain): 访问与查询次数断言写死`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告写到 `codex-out/result-exact-rust114.md`：先写结论（改了多少处、保留了多少处及原因、是否有测试因不确定而无法写死），再按文件列“原写法 → 新写法 → 确切值”，最后列出保留项和理由。
