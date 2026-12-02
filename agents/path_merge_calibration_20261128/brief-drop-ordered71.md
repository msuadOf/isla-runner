# 简报：移除严格事件顺序，补全无序模式下的回归（sol high，2026-12-02）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-loop-exit-tests-20261202`，分支 `test/loop-exit-tests-20261202`，基于 isarch `dbd933e4`。
  - 先执行 `git merge --no-ff isarch`，跟上最新主线 `1fcdba53`。不要 rebase。
  - 上一个会话在这里留下了未提交的文件，先用 `git status` 看清楚。
- **可写范围**：只能写这个工作树、它的分支和 `scheduler/runtime/`。
- **报告和产物**：写在 `codex-out/`。
- **构建或运行前**：先执行 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 here-document；合并到 isarch。

## 用户的决定（必须照做）

1. **isarch 不支持严格事件顺序。** 我们的符号执行场景是单条指令的全符号前态，用不到严格事件顺序。
   - 只要配置里出现 `ordered_events = true`，在读取配置时就直接 `panic!`，提示信息写成"isarch 不支持严格事件顺序（ordered_events），该配置已移除"。
   - 不保留这个字段的兼容写法，旧字段一律报错，不加开关，不做降级处理。
   - 目的是防止过度防御式编程，同时删掉为严格顺序写的代码。
2. **无界循环的场景不需要。** `loops/unbounded-symbolic-count` 测的是符号执行跑不完的行为，没有用，删掉。运行器中只为它服务的 `symbolic_loop_report` 支持，如果再没有其他使用者，也一并删掉。
3. **回归只规定能符号执行完成的行为**，也就是有限输入、逐输入写死结果，同时写死汇合点分组。

## 要做的

1. **删掉严格顺序。**
   - 配置字段 `ordered_events` 改为：出现 `true` 就 panic，见上。
   - 删除所有只在 `ordered_events = true` 时才会执行的代码路径，搜索 `ordered_events`、`access.ordered_events`、`register_write_order` 等，其余分支按"恒为无序"化简。
   - 删除后永远不会再产生的拒绝原因、子原因，从 `speculation.rs` 的枚举里删掉，并删掉对应的 Rust 单测。候选包括：
     - `LoopRegisterOrder`、`LoopExitPrefix`；
     - 严格顺序类的 `RegisterReadAfterWrite`、`RepeatedRegisterWrite`、`RegisterReadWrite`、`RegisterSequence` 等。

     每一项都要核实它在无序模式下是否仍可能产生；仍可能产生的就保留。
   - 用 `rg -n ordered_events` 确认，除了那个 panic 检查，源码和测试里不再有残留。
2. **处理测试场景。**
   - 把带 `ordered_events = true` 的场景逐个列出，例如 `state-events/register-ram-order`、`merge-everything/opposite-register-write-order-strict`、`global-state/cycle-count-survives-fork` 等，再加上上一个会话新写的 `loops/loop-*-ordered*`、`loop-register-order`。
   - 逐个判断：去掉严格顺序后，它是否仍在检验一项有意义的无序语义，例如同一地址的写入次序、读到之前写入的值、两支写序不同但结果相同。
     - **仍有意义**：改成无序场景，期望和汇合探针重新按 Sail 语义推导。
     - **只为严格顺序而存在**：删除。

     判断结果和理由写进报告。
   - 删除 `loops/unbounded-symbolic-count`。
   - 上一个会话为无序场景补的 `.off.shape` 和 `.shape` 保留，前提是核对正确。
3. **`LoopExitShape` 在无序模式下的触发。**
   - 判据在 `region_merge.rs` 的 `fold_loop_exit`：出口既不在 End，也不在汇合点。
   - 判断无序模式下能不能从 Sail 触发：
     - **能触发**：写一个场景，逐输入写死结果，用 `--merge-diagnostics detail` 确认确实触发；
     - **不可能触发**：作为死代码删掉，在报告里给出依据。
   - 不要再把 Astra 审查（`codex-out/review-loop-exit70.md`）里只与严格顺序有关的建议当作要求。
4. **原因覆盖表。** 用全矩阵本来就会产生的诊断，统计每个拒绝原因及子原因实际被哪些场景触发过，对照删减后的枚举，列出从未触发的原因。写入 `codex-out/reason-coverage.tsv`，报告里单列一节。
   - 矩阵默认不输出 detail 诊断时，只对开启合并的格加 `--merge-diagnostics detail` 重跑。
   - 从未触发的原因，按以下三类分别说明：
     1. 补一个 Sail 场景就能触发；
     2. 求解或资源限制、需要专用内存区等，原理上不靠 Sail 回归；
     3. 已经是死代码，应该删除。

     第 1 类直接补场景，第 3 类直接删除。
5. **验证。**
   - `cargo fmt --check`；
   - isla-lib 库单测、isarch 单测；
   - `make -C <工作树> test-path-merge` 全矩阵（6–8 片并行，只构建一次）：删掉和改写的场景之外，不得新增 FAIL；
   - 运行器单测；
   - 冻结 SD／LOAD 各跑 600 秒，与 isarch 同机同时对照，确认不变慢、无错误。冻结输入见 `output/formal-2h35-20261201/`。
6. **提交**：按功能拆成 2–4 个提交，例如：
   - `refactor(merge): 移除严格事件顺序`
   - `test(path-merge): …`

   中间提交在交付前整理好。

## 规则

- 长任务交给 scheduler，节点优先 4090，`-T 32`。不留脱离会话的进程。
- 单步 30 分钟没有进展就停下来汇报。
- 报告写到 `codex-out/result-drop-ordered71.md`，中文，先写结论。必须包含以下几节：
  - 删除的代码，按"文件：函数"列出；
  - 删除的拒绝原因，以及每项的依据；
  - 场景处置表；
  - `LoopExitShape` 的结论；
  - 原因覆盖表；
  - 验证结果；
  - 提交号。
