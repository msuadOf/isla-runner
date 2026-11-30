# 简报：并行推进的五项（2026-12-01）

本简报供五个任务共用，每个任务只做启动指令指定的那一节。五项之间不互相依赖。

## `part1-merge39`：完备化第二批里不拖慢的前 5 个提交先合入（sol high）

[bisect36](result-bisect36.md) 已逐提交确认：`perf/merge-recheck17b-20261129` 上的前 5 个提交没有让冻结 SD/LOAD 持续变慢，依次是 `0fc068fa`（字符串末次使用后顶层续行）、`c8d89421`（嵌套跳转具体化重试）、`3e0efd70`（只读布尔实参证明准入拒绝点不可达）、`62365ee8`（严格模式逐输入寄存器写次序）、`fe868e61`（无环区域同指令片段汇合）。

- 用 git worktree 建工作树 `.worktree/isla-part1-merge39-20261201`，分支 `perf/part1-merge39-20261201`，基于 isarch 最新头（`7c61e199` 或之后），按上面的顺序 cherry-pick 这 5 个提交。
- `62365ee8` 必须只在显式 `ordered_events=true` 时生效，不能改变缺省行为。核对它的代码和测试；若影响缺省行为，就停下汇报。
- 回归：
  - 全矩阵逐格一致，或者只出现按预期的多合并，每一处差异都要解释；
  - `cargo test -p isla-lib -- --test-threads=4 --skip i128_to_i64`；
  - 冻结 SD/LOAD 各跑 600 秒，与 isarch 同机对照，确认不变慢。
- 交付一条能从 isarch 快进的分支，由 Claude 用 `--no-ff` 合入。

## `slow-fix40`：`29d0e35b` 及之后提交带来的变慢，在保留合并能力的前提下修掉（astra high，总时长上限 4 小时，不得产生二级子代理）

依据是 [bisect36](result-bisect36.md)。

- **`29d0e35b`（在提前返回前共享普通续行）**：47 次跨暂停点拆分之后，下游 PMP 的原生化简次数不变，但单次变贵。到 `n=2` 第 2 段，SD 82,233 次化简从 38.75 秒涨到 83.94 秒；PMP 循环从 80 秒涨到 163 秒，小组出口从 16 秒涨到 39 秒。报告给了两个候选：
  - (1) 把穿过暂停点的嵌套区域临时收口到该点，暂停点之前仍走原组织者；
  - (2) 在 `merge_same_pc` 和 `resume` 交付完整守卫时，先用 `join_groups::factor_guards` 提取公因子，再给重复的布尔定义建缩写等式。

  先测化简输入 AST 的大小，确认根因是守卫膨胀；然后选一个或两个都做，目标是让这批提交相对 `fe868e61` 不再变慢。
- **`8be8d5a1`（闭合时用原始出口重新分组）**：PMP 每轮最大前沿从 2 涨到 64，新增逻辑臂从 6 涨到 2,835。按报告候选处理：保留原始到达，但另行独立压缩逻辑臂图。
- 基于 `perf/merge-recheck17b-20261129` 用 git worktree 新建工作树 `.worktree/isla-slow-fix40-20261201`、分支 `perf/slow-fix40-20261201`，修复作为新提交叠在上面。先写红绿测试。复验时冻结 SD/LOAD 各跑 600 秒，与 `fe868e61` 同机对照，要求推进不慢于它。回归跑全矩阵和库测试。
- 交付后，Claude 会把第二批剩下的 6 个提交连同修复一起合入，所以分支交付前要 rebase 到 isarch 最新头。若 `part1-merge39` 已经合入，就基于合入后的 isarch，避开前 5 个提交。

## `flaky41`：库测试 `region_arm_adaptive_gate_samples_then_claims_only_the_large_site` 在缺省并发下偶发失败（sol high）

缺省并发下，这个测试偶尔得到计数 2，预期是 3；用 `--test-threads=4` 时通过。疑似测试之间共享了进程级的全局状态，例如配置 OnceLock、全局计数器或采样器。

- 定位它依赖、并且会被其他测试写入的全局状态。按项目惯例改成子进程隔离，写法照 `smt/dedup/tests.rs` 的 `current_exe()` 子进程模式；也可以改成按实例记账。不能用加锁或减并发来掩盖问题。
- 再全库排查有没有同类测试，即写进程级全局配置却没做子进程隔离的，一并修掉。
- 验证：缺省并发下连续完整跑 `cargo test -p isla-lib -- --skip i128_to_i64` 5 次，全部通过。
- 用 git worktree 建工作树 `.worktree/isla-flaky41-20261201`，基于 isarch 最新头。一个提交，说明写 `test(...)` 或 `fix(...)`。

## `retest42`：主线已合入修复后，复测几类到限的 clause（sol high，只读运行）

- 使用 isarch `7c61e199` 的 release 构建，配新 IR（`output/ir-regen27-20261130/`）和全符号 TOML，`-T 32`。
- 复测对象及限时：

  | clause | 限时 | 主要看什么 |
  | --- | --- | --- |
  | RIVVTYPE、MVVMATYPE、VAESDM | 600 秒 | 循环入口拆片情况和热点；VAESDM 的拆片组合数 |
  | `F_MADD_TYPE_D` | 1200 秒 | 能否完成，`accrue_fflags` 不应再出现慢查询 |
  | AMO | 1200 秒 | 能否完成，是否触发内存保护，RSS 曲线 |
  | FVFMATYPE、FVFMTYPE | 600 秒 | — |

- 优先派到 4090，不指定 preston。不改代码。
- 每项给出：是否完成、耗时、到限时停在哪个 Sail 函数和行、错误数、RSS 峰值。若有新的明显卡点，写清站点和计数，作为下一步的依据。

## `pmp-bound43`：给 PMP 的 1–2 位配置字段提供可枚举上界，减少构图失败（sol high）

依据是 [seg-scope20 续查](result-seg-scope20.md)。每个后续译址窗口有 13,214 次布尔目标在构图阶段失败，其中 93.8% 在 PMP 函数。首个障碍分布：缺可枚举上界 5,648 次（来自 PMP 地址配置 1,524 次、`x1` 514 次等）、`Bvlshr` 3,048 次、`Bvor` 2,950 次、`Bvand` 1,546 次。涉及站点：

- `pmpCheckRWX@8,26`、`pmpLocked@6`、`pmpAddrMatchType_encdec_backwards@8,21`：1–2 位字段与常量比较；
- `pmpRangeMatch@4,7,14,21`：范围端点比较。

要做的：

- 对 1–2 位的 RWX、锁位、地址模式字段，由位宽直接给出结果侧上界（2^w 个取值），同时保留同一源字段各处取值之间的关联。
- 让 `Bvand`／`Bvor`／`Bvlshr` 在操作数有可枚举上界、组合数很小时也能构图。复用 `arithmetic.rs:214` 的构图入口和 `finite_domain.rs` 的上界设施，不另建平行机制。
- 不变量：构图得到的候选集合必须是真实取值的超集；反证与精确枚举的结论不变。

验证：

- 先红后绿，Rust 单测覆盖 RWX 字段比较、锁位、地址模式解码、按位与或移位后再比较；
- 冻结 SD/LOAD 跑 1200 秒，看 `n=4` 第 2–4 段的构图失败次数、联合投影访问量、后续段与首段的比值；
- 回归跑全矩阵（逐格一致，原生查询计数一致）和库测试。

工作树 `.worktree/isla-pmp-bound43-20261201`，基于 isarch 最新头。

## 通用规则

- 源码和构建一律用 git worktree，不复制源码；cargo target 放在 worktree 内。
- 一个功能一个提交，实现和测试放在同一提交；提交说明用 `类型(范围): 中文描述`；代码和提交说明里不出现计划编号或任务名。新增场景按功能命名，放进 `test/path-merge/scenarios/` 下合适的子目录。
- 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；只写本任务的报告。
- 不加开关、白名单、探索限制或环境变量；不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- 库测试暂用 `--test-threads=4`，`flaky41` 修好之前都这样跑。
- 正在跑的任务有 `formal-2h35`（本机，正式 2 小时）和 `arm-error37`，注意别抢它们的内存。长任务交给 scheduler（持久队列），不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果；单步 30 分钟无进展就停下汇报。
- 报告写到 `agents/path_merge_calibration_20261128/result-<任务名>.md`，中文，先写结论，再写实现（文件:行号）、证据和提交号。
