# 简报：把 path merge 失败原因的最简负载做成回归场景（sol high，2026-12-01）

## 背景

[merge-failure-catalog.md](merge-failure-catalog.md) 梳理了 55 种拒绝原因，并为主路径缺省配置下能触发的原因各写了一段示意性 Sail 负载。这些负载都没有编译运行过。用户要求把它们做成回归场景并跑通。

## 目标

为下列原因各写一个可运行的回归场景，放到新子目录 `test/path-merge/scenarios/merge-failures/`。文件名按功能命名，不带计划编号。每个场景要做到两点：

- 在缺省配置下**确实触发**该原因；
- 写死与实现无关的精确期望。

| 原因 | 触发形状（以 catalog 中的示意为起点，按实际执行修正） |
| --- | --- |
| `IncompatibleState` | 一臂有值、一臂未初始化，且汇合后仍会读 |
| `UnionPayload` | 同一 union 构造子，载荷位宽不同 |
| `StateEffect`（分支公告等静态效应原语） | 分支内调用有外部副作用的原语 |
| `StateEffect` 的 `ZeroByteWrite` | 字节数可能为 0 的写内存 |
| `StateEffect` 的 `IndirectWriteDepth` | 经引用间接写寄存器（主路径上一律拒绝） |
| `RetryOperand` 的 `Index`／`ReadWidth`／`Address`／`WriteWidth` 等 | 下标、读宽、地址、写宽为符号值；缺省会拆片，期望写成拆片后的结果 |
| `NoJoin` | 一臂 `exit` |
| `ExceptionCheck` | 调用可能抛异常后的异常检查跳转 |
| `RegionEscaped` | 调用不返回的函数 |
| `UnknownFiniteDomain` | 符号值进入只能按具体值处理的映射，且候选列不全 |
| `UnknownDeferredMode` | 延后模式下需要立刻求模型的原语（如 `bits_str`）。已有场景"中途失败保留前缀"覆盖了一种形状，可复用或补另一种 |
| `SymbolicAssertion` | 区域内断言条件为符号值 |
| `Exit`、`Arbitrary` | 推演遇到不能作为错误叶的出口、未认可的 `arbitrary` |

做的过程中如有发现，按下面处理：

- 某个原因在主路径缺省下实际触发不了（例如被其他机制先接住），或者 catalog 对它的描述有误：在报告里写明实际行为，场景改为固定实际行为。不要为了触发而改配置。
- 某原因确实只在特定配置下才能触发（例如 `RegisterSequence` 需要 `ordered_events=true`）：场景里显式写出该配置，并在头部写明这是"非缺省形状"。

## 每个场景的判据（必须写死）

按 [逐场景分析](metrics-per-scenario.md) 的口径，写死与实现无关的量：

1. **拒绝本身**：原因名、发生的函数、IR pc 或 Sail 行、次数。运行器已有 `expect_local_rejections`、`root_rejection`、`expect_prefix_rejection` 三种设施，用法见 `test/path-merge/README.md`。缺设施时在运行器里补上，并补单测。
2. **失败后的处理结果**：
   - off 和合并模式各自的路径划分（`.shape`／`.off.shape`）；
   - 逐输入结果，包括返回值、寄存器、访存、终态（含错误叶与异常终态）；
   - 走的是哪条处理路径：只退一条指令、拆片、汇合分组还是整区域回滚。若能由观测区分，就写死。
3. **语义一致**：逐输入结果与 off 一致，并与从 Sail 推出的期望一致。

期望从 Sail 语义推出，不抄实现输出。

## 步骤

1. 用 git worktree 建工作树 `.worktree/isla-failure-scenarios44-20261201`，分支 `perf/failure-scenarios44-20261201`，基于 isarch 最新头（`cde7f92a` 或之后），不复制源码。
2. 逐个写场景并定向运行，命令形如 `make -C isla test-path-merge PATH_MERGE_FILTER='^<场景名>$'`，从上层目录执行，两种位宽、两套配置、三种模式都要跑。实测与期望不一致时：
   - 是期望写错，就按语义改期望，并写明理由；
   - 是实现缺陷（例如本该可合并却被拒，或拒绝后结果错误），**不在本任务修**，场景照实写死当前的正确语义期望并标为 FAIL，写进报告，由 Claude 派修。
   - 不得放宽判据，不得标 XFAIL。
3. 全矩阵回归：原有场景逐格一致，新场景全部 PASS，或报告中写明的已知缺陷 FAIL。另跑 `python3 -m unittest discover -s test/path-merge`，`cargo test -p isla-lib -- --test-threads=4 --skip i128_to_i64`（仅当改了 Rust 代码时跑），以及 `cargo fmt`。

## 规则

- 一个功能一个提交：运行器设施（如需）一个，场景一个。提交说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。
- 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型；场景用自带的最小 Sail。
- 并行任务：`formal-2h35`、`arm-error37`、`slow-fix40`、`flaky41`、`retest42`、`pmp-bound43`。交付前 rebase 到 isarch 最新头。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-failure-scenarios44.md`，中文：

- 先写结论：做了多少个场景，覆盖哪些原因，哪些一次通过，哪些暴露了实现缺陷，catalog 哪里需要更正；
- 再给逐场景表，列出原因、触发形状、写死的量、实测结果；
- 最后写提交号。

## 追加（用户 2026-12-01）：成功的对照场景

每个失败场景都要配一个"最小改动后合并成功"的对照场景。

- 放在同一子目录，文件名按功能命名，例如失败场景 `xxx` 对应 `xxx-merges`。
- 对照场景只改掉触发拒绝的那一点，例如：两臂都初始化、union 载荷同宽、写宽恒为非零、调用会返回的函数、断言条件为具体值。
- 写死成功时与实现无关的量：
  - 合并后的路径划分，通常为一条；
  - 逐输入结果；
  - 汇合点之后的续接只推演一次；
  - 该原因的拒绝次数为 0。
- 成对写入报告的逐场景表。
