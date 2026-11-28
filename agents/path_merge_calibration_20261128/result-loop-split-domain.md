# 真实 SD 写根段数认证与拆片

真实 SD 已在 `vmem_write_addr@49` 认证并拆出 `n=1、2、4、8`。四片分别带 `s469 == n` 守卫，以具体段数进入循环头 `@72`。各片首段写侧 PMP 耗时依次为 **9.480、10.760、14.063、19.021 秒**。600 秒内只观察到各片的第一轮，尚未验证后续轮次与四片在 `@298` 的完整汇合。 [拆片与计时日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/candidate600-focus.log) · [提取结果](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/candidate600-summary.json)

## 失败原因

符号 469 是对符号 467 的 64 位截取。467 是 ITE，已对齐的臂给 1，另一臂用 463。463 以 `Bvsdiv` 计算 `8 / 462`。462 是将 1 左移尾零数的结果。尾零数由 Isla 的 `count_trailing_zeros` 原语生成，是逐层检查低位是否为零的 SMT ITE 树。定域能沿符号定义读到这棵树，选择图在 `Bvsdiv` 处停止构造，无法用有限操作数求值。在普通查询模式、带 73 条前缀断言时，域解析先返回 `Unknown`，候选可行性检查尚未开始。 [定义链和原始拒绝](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/diag300-domain.log#L1) · [冻结 IR 站点](../../.worktree/isla-loop-split-20261128/artifacts/evidence/frozen-ir-sites.log)

## 修复与定向测试

- 复用有限域选择图，支持两侧操作数都有有限域的 `Bvsdiv`，按候选组合调用原有 Z3 位向量有符号整除。原有逻辑依照当前前缀排除不可能的候选。现场证据支持在定义链补运算，因此采用这个三行改动，未引入数值门槛或改动查询切片。 [选择图运算分派](../../.worktree/isla-loop-split-20261128/isla-lib/src/smt/finite_domain/arithmetic.rs#L279) · [运算求值](../../.worktree/isla-loop-split-20261128/isla-lib/src/smt/finite_domain/arithmetic.rs#L507)
- 定向测试从 4 位符号地址构造与真实段数同构的 IR 操作和 SMT 定义。尾零数经移位、整除、ITE 和窄化得到段数，最初因无法定域而失败。修复后检查四个段数均可行，并用地址最低位为 1 的约束把候选缩为 `8`。 [定向单测](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control_tests.rs#L102) · [先红](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/red.log) · [后绿及最终库测试](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/lib.log)
- 拆片日志增加汇合点和按值排列的守卫。真实 SD 复验从候选源码副本编译，额外采集循环头及 PMP 调用时间。该探针只发出诊断记录，未纳入提交。 [拆片日志实现](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/loop_control.rs#L542) · [临时计时探针](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/sd-pmp-probe.patch)

## 冻结 SD 复验

三次作业均由调度器在 `public-4090server` 执行，`-T 32`，指令为 `--instruction-bits=0x0020b023`（`sd x2, 0(x1)`），使用原短测的冻结 IR 和 `scenario.toml`。IR 来源记录的 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。Z3 为 `d6c9b4fbb`，Rust 为 1.93.1。 [冻结输入来源](result-loop-split-impl.md#真实-sd-短测) · [600 秒命令](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/queue-candidate600.json)

| 运行 | 程序限时／外限 | 调度结果 |
| --- | --- | --- |
| 基点 `a1a79fbc` 加诊断 | 120／150 秒 | 121.593 秒到限，退出 124。实时日志未保留该站点，随后从远端全量日志确认已记录符号 469 的失败。 [完整日志提取](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/diag120-domain.log) · [退出记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/scheduler-diag120.jsonl) |
| 基点 `a1a79fbc` 加诊断 | 300／330 秒 | 取得定义链后取消，68.326 秒，退出 143。 [退出记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/scheduler-diag300.jsonl) |
| 候选 `f5e11553` 加计时探针 | 600／630 秒 | 程序到限，602.144 秒，退出 124。调度器确认进程收尾。 [退出记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/scheduler-candidate600.jsonl) |

| 段数 `n` | 拆片守卫 | 首次到达 `@72`（秒） | 首段写侧 PMP（秒） | 后续段 |
| ---: | --- | ---: | ---: | --- |
| 1 | `s469 == 1` | 9.270 | 9.480 | 单段 |
| 2 | `s469 == 2` | 81.904 | 10.760 | 到限前未观察到第 2 段 |
| 4 | `s469 == 4` | 201.148 | 14.063 | 到限前未观察到第 2–4 段 |
| 8 | `s469 == 8` | 368.656 | 19.021 | 到限前未观察到第 2–8 段 |

PMP 取写侧 `translateDataAddr@35 → phys_access_check → pmpCheck@0` 的入口到返回墙钟，排除了页表读取的 PMP。四片的首次循环下标均为 0。表中秒数是不同片的首段实测，共享节点负载会影响耗时。目前缺少同一片后续段的计时数据。拆片日志给出目标汇合点 `@298`，该轮到限时尚无完成汇合的记录。 [逐调用入口、返回和调用链](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/candidate600-focus.log)

## 回归与提交

- `cargo test --offline --locked -j 8 -p isla-lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。库单测 1,536 通过、27 忽略、1 项按简报跳过，集成和文档测试通过。 [库测试日志](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/lib.log)
- 路径合并的 Make 入口用 `PATH_MERGE_FILTER='^L'` 复测。Sail 0.20.1（`446fb477`）。相对 `a1a79fbc`，168 格逐格一致，148 PASS、16 既有 XPASS、4 既有 FAIL。L14 的 4 个长跑合并格仍退出 `-11`，只归一化了错误消息里的日志路径。首轮本机调度在库测试后因磁盘延迟达到 600 秒外限，L 组随后以同一份候选源码在内存目录重新构建，调度在 172.33 秒完成。 [矩阵对照](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/matrix-compare.json) · [L 组结果](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/l-results.json) · [重跑调度](../../.worktree/isla-loop-split-20261128/artifacts/evidence/domain/scheduler-matrix.jsonl)
- `cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。中文提交 `f5e11553`（修复循环段数经过有符号整除时的有限域认证）在 `perf/loop-split-20261128`。

真实 SD 的剩余验收卡在简报指定的 600 秒程序限时。若需先定位第二段未出现的位置，可复用已冻结的 SD (4,2) 输入，记录首段写入、回边和第二轮入口。若需验证四片的完整汇合，则需要给同一份符号输入更长的验证窗口。本轮保留固定短测口径。
