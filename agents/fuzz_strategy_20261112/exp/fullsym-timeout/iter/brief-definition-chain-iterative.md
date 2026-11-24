# 简报：定义链代入改为迭代（堆上显式栈）

目标：把 `Solver::project_finite_definition` 从递归改成迭代，使定义链再长也不占线程栈。

## 背景（已定位）
- 工作树：`.worktree/isla-stage1b-pe-poison-20261123`（分支 `perf/stage1b-pe-poison-20261123`，Isla 提交 `0d6431cc`）。
- 2 小时 LOAD 在约 33 分钟、`add_to_TLB@54` 附近，执行线程的栈用尽（线程栈固定 2 MiB，改 RLIMIT 无效）。
- 现场采样（`artifacts/stack-ab/historical/trace.log`）：调用栈 1494 帧，其中 `project_finite_definition` 约 199 层，每层夹着 2 到 3 层 `Exp::map_var` 与闭包，是沿定义链的递归，不是别处。
- 递归点：`isla-lib/src/smt/finite_domain.rs:570-600`。它对 `prefix.definition(sym)` 做 `map_var`，闭包里对每个输入符号再递归调用自己；`projected: HashMap<Sym, Option<Exp<Sym>>>` 是记忆表。调用点：同文件 636、744 行，`arithmetic.rs:195、509`，`arithmetic_reference.rs:73`，`tests.rs:181`。

## 做法
1. 不放大栈，不加递归深度上限。用堆上的显式栈做后序遍历：
   - 入栈 `sym`；若 `projected` 已有则跳过；否则取 `prefix.definition(sym)`，收集其直接输入符号（`map_var` 只读遍历即可），把尚未在 `projected` 里的输入先处理，处理完再回到 `sym`。
   - 回到 `sym` 时，所有输入已在 `projected`，此时再做一次非递归的 `map_var` 代入（闭包里只查 `projected`），沿用原来的 `changed` 判断、`translate_exp`、`finite_bits().or_else(structural_bool)` 逻辑，结果写入 `projected`。
2. 语义必须与现在完全一致：返回值、`projected` 里每个键的内容、被调用次数相关的计数（如测试里的 `PROJECT_TRANSLATIONS`）都不变。
3. 同一定义里可能有重复输入、也可能有环以外的菱形共享，用“已在 projected”去重；定义链上不应有环，遇到环按现有不变量 `panic!`，不要静默兜底。
4. 同文件其他递归（`resolve`、`translate_exp`、`structural_bool` 等）本轮不动；若在 LOAD 探针里新的溢出点出现在它们身上，写进报告，不要顺手改。

## 先写测试（红到绿）
- 在 `isla-lib/src/smt/finite_domain/tests.rs` 加一个测试：构造长度 5000 的别名定义链（`v[i] = v[i-1] + 1` 之类，末端有已知有限域值），在 `std::thread::Builder::new().stack_size(256 * 1024)` 的线程里调用，断言得到正确的投影值。旧实现应在该线程里溢出（先确认测试在旧实现上失败，失败形态是进程被信号终止即可），新实现通过。
- 再加一个小例子，对比新实现与原递归实现（可在测试里保留一份朴素递归参考）在含菱形共享的短链上返回值与 `projected` 内容一致。

## 验收
1. 红测试到绿；`cargo fmt`。
2. isla-lib 全库测试全绿（已知失败 `primop i128_to_i64` 一项除外）；isla 套件与 Sail I1–I5 不退步。
3. LOAD 探针：scheduler 提交，节点 `public-Super-Server`，`-T 64`，600 秒限时、外限 660 秒，沿用 `.worktree/isla-load2h-20261124/artifacts/load2h/` 的二进制与配置（重新用新构建的 isarch）。能越过 `add_to_TLB@54`，没有线程栈相关退出。如果 600 秒内没复现过旧位置，则放宽到 1800 秒。
4. 不要自己跑超过 30 分钟无进展的任务；长任务交 scheduler，在本回合内等到结果再结束。

## 规则
- 中文；TDD；`cargo fmt`；遵循 `isla/AGENTS.md`。
- 不要 git 提交，不要编辑 `STATUS.md`。
- 输出放 `/data1`；不删 scheduler 队列引用的文件。
- 报告写到 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-definition-chain-iterative.md`，先结论后例子：改了什么、红绿证据、整库结果、LOAD 探针是否越过该点、是否出现新的深递归点。
