# 符号切片有限域枚举：整数链转换检查修复（2026-11-22）

## 本轮更新：精确有限域跳过 `%i→%i64` 通用查询

结论：已在 `.worktree/isla-slice-enum-20261122` 实现一个窄而精确的修复，改动只在 `isla-lib/src/primop.rs`。真实 IR 的 `zadd_atom`／`zsub_atom`／`zmult_atom` 并非 SMT 整数算子，而是 128 位位向量 `Exp::Bvadd`／`Bvsub`／`Bvmul`；`%i64→%i` 是 `SignExtend(64, ...)`，`%i→%i64` 是 `Extract(63, 0, ...)`。原有限域组合器本来已经精确支持这些节点；真正遗漏的是后一个窄化会无条件发起通用可表示性查询。在延后区域，该查询直接成为 `SolverUnknown`。

修复在 `%i→%i64` 前读取 `solver.finite_domain(sym)`：只有其为 `Known`、且每个候选都可精确表示为 `i64` 时，才记录 `finite_domain_i128_to_i64` 并跳过范围查询。`Bounded`、`Unknown`、包含不能表示值的 Known 集合均保持原语义，仍走既有检查。因而不会把过近似错误标记成精确值域。

新增 TDD 回归 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 覆盖：

- `sv_width ∈ {32,39,48,57}` 与 `level ∈ {0,1,2,3}` 的 OR-equality 类型约束；
- `level + 1`、`(level + 1) * vpn_i_size - 1`、`level - 1`（含 `-1`）的 Known 笛卡尔组合；
- `%i→%i64→%i` 互转，以及窄化过程零次 Z3 查询。

`$isla_type_assume` 在 IR 中是 Sail 插件生成的 `assume`。其 OR-equality 形式可由 `PathConditions::bounds()` 读取，测试已用同一表示得到 Known；因此 `{32,39,48,57}` 没有丢失，也不需要另加变量域。

已通过：

```text
cargo test -p isla-lib primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check -- --exact
cargo fmt
cargo test -p isla-lib finite_domain             # 24 passed
cargo test -p isla-lib merge_diagnostics         # 8 passed
ISLA_Z3_PREFIX=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb \
  cargo build --release --locked --bin isarch --features smt-thread-interrupt -j 12
```

未能给出本轮 10 分钟对比数值。新队列项 `slice-enum-intchain-load-600s-rss64-v8-20261122` 已在 `public-4090server` 验证任务脚本、64 GiB 守卫和自包含输入可以启动，但本机构建的二进制要求 `GLIBC_2.39`，节点只有 glibc 2.35；传入的本机 Z3 还要求更高的 glibc/C++ ABI。为此启动 Ubuntu 22.04（glibc 2.35）兼容构建，Rust 安装器下载阶段连续无进展，未生成二进制或 Z3，已停止且无遗留模型／构建进程。此前 v3--v7 还分别暴露了 scheduler 不物化缺失 cwd、输入路径缓存、Python 3.10 不支持 `process_group` 等启动问题；这些失败均未运行 Isla，不能与基线比较。

故当前可比较数据仍是下方旧候选：基线根／全层 `solver_unknown=65/311`，旧候选为 `77/361`，其 `vmem.sail:88/:402/:416` 首个未判定为 `25/14/7`。本轮为待测，不能宣称这些数字已改善。后续需要在 4090 或 glibc≤2.35 构建环境产出匹配的 `isarch` 与 Z3 后，以新的唯一队列 ID 重跑 600 秒／780 秒探针。

真实 IR 证据位于 `.worktree/isla-slice-enum-20261122/artifacts-rss64/rv64d.ir:56608` 附近：`zpt_walk` 先以 `$isla_type_assume` 约束 `zsv_width`，再通过 `zz5i64zDzKz5i` 进入 `%i` 算术，切片端点最终以 `zz5izDzKz5i64` 窄化。一次本地 25 秒 T32 探针同时确认，`:88` 的强制查询发生在此 `%i→%i64` 可表示性检查，而不是 `Bvadd/Bvsub/Bvmul` 的有限域构造。

以下内容是本轮修复之前的历史诊断结论，保留其原适用版本和数据。

## 结论

本轮未改 Isla 源码。`fdaf5b6a` 已包含 `a63905e2` 的有限域算术组合实现及对应测试，但在同一 LOAD、T32、600 秒诊断中没有消除 `sys/vmem.sail:88` 的首个未判定；`pt_walk` 的该站点根数从 22 增至 25。根／全层 `solver_unknown` 也分别从 65／311 增至 77／361。

原假设不成立的具体原因是：实际 IR 的切片端点沿 Sail 数学整数运算传播（`zadd_atom`、`zmult_atom`、`zsub_atom` 和 `%i64` 互转），而现有结构化有限域组合器只处理 SMT 位向量表达式 `Bvadd`／`Bvsub`／`Bvmul` 等。即使 `sv_width` 有 `{32,39,48,57}` 的类型约束，`level + 1`、乘法及减法在进入 `zsubrange_bits` 前也不是可由该 BV 组合器递归求值的表达式。因此没有继续硬改；需要另行设计数学整数有限域的表示、精确性与切片消费者接入后再立新议题。

## 实施与验证

受测 Isla 为 `fdaf5b6a`，工作树为 `.worktree/isla-slice-enum-20261122`，IR 复用 long11 的 `rv64d.ir`，Sail-RISC-V 冻结版本为简报指定的 `2edce019`。未重算 IR 哈希。

已执行：

```text
cargo fmt --check
cargo test -p isla-lib finite_domain
cargo test -p isla-lib merge_diagnostics
ISLA_Z3_PREFIX=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb \
  cargo build --release --locked --bin isarch --features smt-thread-interrupt -j 12
```

格式检查通过；有限域相关 24 项、诊断相关 8 项均通过。构建成功。构建和测试仅报告既有的 `unused_mut` 与嵌套 `unsafe` 警告，未新增源码改动。

## 10 分钟诊断对比

两次均为 LOAD、T32、`B-retry`、程序限时 600 秒、scheduler 外限 780 秒，运行在 `public-Super-Server`。基线见 `.worktree/isla-diag-20261122/artifacts/B-retry/`，候选有效结果见 `.worktree/isla-slice-enum-20261122/artifacts-rss64/B-retry/`。

| 指标 | 基线 | 候选 | 结论 |
| --- | ---: | ---: | --- |
| 根 `solver_unknown` | 65 | 77 | 增加 12 |
| 全层 `solver_unknown` | 311 | 361 | 增加 50 |
| 已检查正常终态 | 64 | 74 | 增加 10；不能抵消首次未判定未消除 |
| `pt_walk`、`vmem.sail:88` 根数 | 22 | 25 | 仍存在，增加 3 |
| 上述根墙钟总和 | 4,853.77 秒 | 4,610.50 秒 | 墙钟下降，但根数未消除 |
| `translateAddrWithPBMT`、`:402` 根数 | 14 | 14 | 未改善 |
| `translateAddrWithPBMT`、`:416` 根数 | 7 | 7 | 未改善 |
| 候选峰值 RSS | — | 34,310,884 KiB | 约 32.72 GiB |

候选在 605.466 秒由程序限时正常收尾：`stop=program_limit`、`returncode=-15`、`sent_sigkill=false`；scheduler 记录任务成功结束，未发生 panic 或执行错误。该运行按预期不是完整 DAG。

首次提交使用 scheduler 缺省 32 GiB RSS 保护，在 551.37 秒提前被终止，未生成 `summary.json`，不能用于比较；保留在 `.worktree/isla-slice-enum-20261122/artifacts/B-retry/`。重试只为稳定完成同一 600 秒程序预算，给队列 ID `slice-enum-diag-load-600s-rss64-20261122` 设置了专属 64 GiB 上限。选择理由是基线峰值为 32,808,876 KiB，已略高于 32 GiB；64 GiB 是当前节点可用内存约 205 GiB 下的最小整档可回退上限。该覆盖只作用于该新队列项。

## 证据与根因

候选最终 `region_first_unknown_summary` 中，仍有：

- `pt_walk` pc 167／220／236，均为文件 72（`sys/vmem.sail`）第 88 行、`model_or_general`；计数分别为 14／9／2。
- `translateAddrWithPBMT` pc 13／104，分别仍在第 402／416 行，计数 14／7。
- `checked_mem_read` 的文件 14 第 90 行从 6 个根增至 11 个根。

IR 的 `zpt_walk` 在第 88 行把 `level + 1`、与 `vpn_i_size` 的乘法和减一展开为 `zadd_atom`、`zmult_atom`、`zsub_atom`，随后经 `zz5izDzKz5i64` 传给 `zsubrange_bits`。`zsv_width` 的有限取值约束存在，但值域在这条数学整数链上，而非 `isla-lib/src/smt/finite_domain/arithmetic.rs` 所登记的 BV 表达式图。该文件的枚举节点只匹配 `Bvadd`、`Bvsub`、`Bvmul`、BV `Extract`／扩展及 ITE，所以无法为真实 `level` 派生出切片端点候选，延后模式最终仍触发 `model_or_general`。

这是实现模型与真实 IR 运算域不一致，不是延后模式 Unknown 语义失效；本轮保持其语义不变。

## 本轮续报：将 :88 的保守边界检查登记为出口义务（2026-11-22）

结论：`sys/vmem.sail:88` 已从首个未判定中消失。本次在新工作树 `.worktree/isla-slice-enum-20261122` 的未提交候选上，根／全层 `solver_unknown` 为 **7／7**；基线是 `65／311`，已提交 `21b1efa4` 的上一轮候选是 `62／270`。剩余的 7 个根全是 `get_X pc16`、`core/regs.sail:280` 的 `general`，不再是切片或内存读取路径。

根因不是有限域拿不到切片长度：`zsubrange_bits` 的长度 `high - low + 1` 已精确得出 9。但单独端点只能得到保守的 `Bounded` 联集。真实触发点的探针记录为 `high={17,26,35}`、`low={9,18,27}`，而来源向量宽度为 27；`high=35` 使“所有 Bounded 候选均在界内”的证明不成立。这个 35 来自另一 `sv_width` 情形；在此路径中它和来源宽度的关联不在两个独立 Bounded 集里。把它当作精确集而跳过检查会不健全。

修复保留已有的精确快速路径：宽度唯一、且端点候选全都在界内时，仍直接证明安全。其余保守情形改用已有的 `range_check_handled(not out_of_bounds)`：延后区域记录出口安全义务并在出口使用原到达域验证，而不在区域内调用 `check_sat_with`。这既不接受越界值，也不会把 `Bounded` 伪装成 `Known`；验证失败仍按既有路径合并拒绝语义处理。

临时诊断已删除，实验产物保留：

- `artifacts-slice88-general-debug-20261122/` 在 541 秒主动取消；它确认目标强制查询是 `subrange_internal` 的 `high >= source_width || low < 0 || low > high`，purpose 为 `general`，调用栈经过 `region_merge::execute_region`。
- `artifacts-slice88-domain-debug-20261122/` 在 175 秒主动取消；它确认上述 Bounded 端点与唯一 9-bit 长度。两项都由 scheduler 正常清理，无脱离进程。

TDD 回归 `primop::tests::subrange_uses_correlated_bounded_endpoints_in_deferred_region` 使用 27 位来源和 level `{2,3,4}`，覆盖“长度精确、端点保守且含越界联合候选”的真实形态。先移除出口义务处理，测试在延后区域以 `blocked_queries:{"general":1}` 和 `Z3Unknown` 失败；恢复实现后通过，并断言强制查询计数为零。以下检查通过（只有既有 warning）：

```text
cargo fmt --check
cargo test -p isla-lib primop::tests::subrange_uses_correlated_bounded_endpoints_in_deferred_region -- --exact
cargo test -p isla-lib finite_domain             # 24 passed
cargo test -p isla-lib merge_diagnostics         # 8 passed
cargo build --release --locked --bin isarch --features smt-thread-interrupt -j 12
git diff --check
```

最终探针为新队列项 `slice-enum-slice88-range-obligation-load-600s-rss64-20261122`，固定 `public-Super-Server`、T32、程序限时 600 秒、scheduler 外限 780 秒、64 GiB RSS 保护，使用本工作树 release `isarch`。程序在 606.908 秒按 `program_limit` 收尾；scheduler 用 607.552 秒确认 `finished`，无 SIGKILL、无残留进程。

| 版本 | 根 `solver_unknown` | 全层 `solver_unknown` | :88 首个未判定 |
| --- | ---: | ---: | --- |
| 基线 | 65 | 311 | 存在 |
| `21b1efa4` 上轮候选 | 62 | 270 | pc167 14、pc220 4，`model_or_general` |
| 本轮端点／长度首版 | 61 | 268 | 仍存在，改为 `general`；仅消除了端点模型查询 |
| 本轮范围候选证明版 | 51 | 162 | pc167 9，仍为 `general`；暴露 Bounded 联集问题 |
| 本轮最终出口义务版 | **7** | **7** | **不存在** |

`checked_mem_read file14:90` 的历史未判定也随最终运行消失；其含义保持此前定位：file 14 是 `prelude/prelude.sail`，line 90 是 `zero_extend(m,v)=sail_zero_extend(v,m)`，调用链为 `checked_mem_read -> sail_mem_read -> physaddrbits_zero_extend -> zero_extend(64,...)`，不是本次 `pt_walk` 切片端点链。`:402/:416` 同样未出现在最终首个未判定摘要，未为它们新增专项规则。

候选源码尚未提交；`isla-version.txt` 是实验输入的历史记录，不能当作本轮源码提交号。Git add/commit/merge/push 均未执行。
