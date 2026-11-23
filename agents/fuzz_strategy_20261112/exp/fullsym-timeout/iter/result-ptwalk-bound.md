# pt_walk 递归上界：诊断与修复结果

## 结论

已确认并修复延后出口检查下 `pt_walk` 能越过模型五层页表上界的问题。根因不在 `sv_width` 的初始取值、调用参数传递或递归深度控制，而在结构化分支判定：冻结 IR 的 `zgt_int(level, 0)` 翻译为有符号位向量比较 `Bvsgt`，原逻辑只认识无符号 `ULT`/`ULEQ`，故 `level = 0` 时无法在不查询 SMT 的分支路径中证伪 `level > 0`。

修复为增强有符号比较的区间推理，不添加递归或嵌套上限。最小夹具在延后与立即检查两种模式都保留了合法的最后一次读取与 `PTW_Invalid_PTE` 错误叶，且不会进入第六次读取。180 秒机制探针中，基线仍记录到 `@535`，候选则没有；候选还记录到 14 次 `@535` 的递归臂被结构推理判死。

## 改动

- `isla-lib/src/smt/no_smt.rs`
  - `structural_comparison` 保留原有无符号上界证明。
  - 新增 `SLT`、`SLEQ`、`SGT`、`SGEQ` 的有符号区间比较，并可穿透任意层 `not` 后反转结论。
  - 只有至少一侧是常量才作有符号推理；区间交叠、位向量回绕或无法安全界定的情况一律返回 `None`，保留原有 SMT/延后路径。
- `isla-lib/src/executor/tests/ptwalk_bound_tests.rs`
  - 以冻结 IR 的 `%i64→%i`、`zgt_int`、`zsub_atom`、`%i→%i64` 形态构造最小递归夹具。
  - 符号 `sv_width` 经 ITE 得到初始 `level ∈ {1,2,3,4}`；分别覆盖 `defer_exit_check=true/false`。
  - 第六次读取会触发 panic；测试断言 32/39/48/57 四种宽度仍分别在第 2/3/4/5 次读取进入 `PTW_Invalid_PTE`。
  - 另测有符号端点，以及 `-128 - 1` 的八位回绕仍为未决，避免过近似。
- `isla-lib/src/executor/tests/region_merge_tests.rs`
  - 注册上述夹具。

探针目录中的 `PTW_CALL`/`PTW_DEAD` 运行时诊断和基线比较 shim 仅用于本次观测，不属于正式源码改动，也没有合入库代码。

## 根因例子

模型的非叶逻辑等价于：

```text
if level > 0 then pt_walk(level - 1) else Err(PTW_Invalid_PTE)
```

初始层数最多为 4，所以合法读取序列只能是 `4, 3, 2, 1, 0`，共五次。此前 `level=0` 的守卫成为 `Bvsgt(0, 0)`，结构化逻辑不能识别，延后检查会把真臂作为候选继续执行。现在有符号区间 `[0, 0] > [0, 0]` 被证明为假，真臂立即成为死臂；错误叶仍然保留。

历史长跑中已出现六组 `pt_walk@167→@220→@236→@535`。本轮 180 秒探针不是完整 DAG 运行，不能以其较短观察替代那项历史证据或宣称整体性能结论。

## 机制探针

两次探针均通过 scheduler 在 `public-Super-Server` 运行，`-T 64`，程序限时 180 秒、外限 220 秒。程序都由诊断包装器在程序限时发送 TERM 后正常收尾：测量中的 `returncode=-15` 与 `stop=program_limit` 是预期的限时记录，不是 panic 或 RSS 终止。两次均无诊断错误或 solver drop。

| 指标 | 基线（unsigned-only shim） | 候选（本次修复） |
| --- | ---: | ---: |
| 墙钟秒数 | 181.632 | 182.158 |
| 完成根数 | 31 | 31 |
| 在途区域峰值 | 82 | 64 |
| RSS 峰值 KiB | 9,552,472 | 9,615,556 |
| 快照父链中 `@535` 最大次数 | 2 | 0 |
| `pt_walk@167→@220→@236→@535` 最大组数 | 2 | 0 |
| `@535` 真臂被结构证死次数 | 0 | 14 |

测量脚本与原始日志位于 `artifacts-ptwalk-bound/{baseline,candidate}/B-retry/`。基线在短时窗口内只推进到两组，不代表其上界是两层；候选的关键证据是 `pc=535 arm=false proof=structural`，即到达零层守卫时递归真臂被裁掉。两次运行均未完成完整 DAG，因此不把 RSS 或在途区域差异解释为性能收益。

## 验证

| 命令 | 结果 |
| --- | --- |
| `cargo test -p isla-lib --lib ptwalk_bound -- --test-threads=1` | PASS，3 项 |
| `cargo test -p isla-lib --lib finite_domain -- --test-threads=1` | PASS，24 项 |
| `cargo test -p isla-lib --lib merge_diagnostics -- --test-threads=1` | PASS，8 项 |
| `cargo test -p isla-lib --lib loop -- --test-threads=1` | PASS，53 项，1 ignored |
| `cargo fmt --check` | PASS |
| `cargo build --release --bin isarch` | PASS |
| `git diff --check` | PASS |

`cargo test -p isla-lib --lib region -- --test-threads=1` 结果为 323 passed、1 failed、22 ignored。唯一失败为既有的 `smt::dedup::tests::region_util_defer_range_obligation_preserves_error_domain`：它在“范围证明延后关闭、输入已精确枚举且安全”的子情形仍要求 `Err(Z3Unknown)`，但既有的精确有限域快速路径返回成功。为区分来源，曾临时恢复本次修改前的 `no_smt.rs` 实现后运行同一 `--exact` 子测试，复现相同失败；随后已恢复本次正式修复和测试文件。故该项未标为 PASS，但没有证据表明它由本次 signed-comparison 改动引入。

完整命令输出保存在 `artifacts-ptwalk-bound/verification-*.log`；发布构建仅有项目既有警告。

## 工作树状态

工作在 `.worktree/isla-ptwalk-bound-20261123`、分支 `perf/ptwalk-bound-20261123` 进行。未执行提交、合并、重置或删除；主工作区原有无关脏改动未触碰。当前未提交内容仅为本次代码、夹具、`artifacts-ptwalk-bound/` 证据目录和本报告。
