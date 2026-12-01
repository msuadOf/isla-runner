# 简报：让 path merge 全部能合并（2026-12-01）

先读 [plan-merge-everything.md](plan-merge-everything.md)，里面有用户确认的原则和分类做法；再读 [merge-failure-catalog.md](merge-failure-catalog.md)，开头的"实测更正"一段是当前实测行为。三个任务共用本简报，每个任务只做启动指令指定的那一节。

回归基础是已合入的 `test/path-merge/scenarios/merge-failures/`：20 对场景，每对一个失败场景，一个 `-merges` 对照场景。本轮的目标是让失败场景也合并成功。

- 失败场景的期望要改成"合并成功"：同一组逐输入结果，路径划分合为一组，续接只推演一次，该原因的拒绝次数为 0。
- 改期望时，在场景头部注释写明：原来为什么拒绝，现在怎么合并。
- 不得放宽逐输入结果；不得标 XFAIL。

## `join-relocate51`：汇合点移动（astra high，总时长上限 4 小时，不得产生二级子代理）

### 形状不同

- **相关站点**：
  - `NoJoin`：`ir/regions.rs:453`（没有直接后支配点）、`:531`、`:886`，`executor/region_merge.rs:767`、`:2398`；
  - `RegionEscaped`：`executor/region_engine.rs:253`，`executor/region_merge.rs:586`、`:674`、`:770`，`region_merge/top_level_continuation.rs:263`。
- **做法**：区域内没有汇合点时，汇合点后移到函数出口，即返回续接：一臂提前 `return`、另一臂在 if-else 之后才 `return`，在函数返回处合并返回值和状态。如果函数出口仍不够，再上移到调用方的续接点。
- **`exit` 和不返回的调用**：作为叶子交付（错误叶或终止叶），其他臂照常合并，不拒绝整个区域。
- **复用**：现有的顶层续行、提前返回前共享普通续行（`normal_continuation.rs`），以及 `top_level_continuation.rs`。

### 作用域

- **相关站点**：`IncompatibleState`／`UnionPayload` 在 `executor/region_engine.rs:248`、`:360`、`:783`、`:831`、`:1143`、`:1173`、`:1239`，`executor/region_merge.rs:565`、`:1540`，`executor/speculation.rs:659`。
- **实测触发形状**：两臂持有不同的寄存器引用，或同一构造子携带不同引用。见场景 `distinct-register-references`、`union-register-reference`。
- **做法**：用户判断这是作用域问题，可以通过移动汇合点解决。两种做法，先评估再选，在报告里写明理由：
  1. 把汇合推迟到该槽位失活，或引用已经解引用之后；
  2. 把引用表示为带守卫的选择，解引用处按候选展开为带守卫的读写。
- **要求**：两种都不能按函数名或寄存器名硬编码。

### 回归

- 上述 4 个原因对应的失败场景，期望都改成合并成功。
- 新增场景：
  - 嵌套两层的提前返回；
  - 一臂提前返回、另一臂调用后再返回；
  - 引用在内层作用域里解引用后才汇合。

## `value-split51`：按值局部拆分与符号字符串（astra high，总时长上限 4 小时，不得产生二级子代理）

### 需要具体值

- **相关站点**：
  - `smt.rs` 中 `check_sat` 的延后分支（约 4441 行）、`check_sat_with` 的延后分支（约 4240 行），以及模型提取（约 4581 行）；
  - `smt/no_smt.rs:65`；
  - `executor/symbolic_length.rs:697`、`:723`、`:778`、`:955`、`:973`；
  - `executor/concrete_values.rs:222`；
  - `executor/region_merge/prefix_commit.rs:98`。
- **做法**：原语需要具体值时，不拒绝，改为按候选值局部拆开：
  - 候选来自有限域、构图上界或位宽，允许是超集；
  - 每片带守卫 `v == cᵢ` 执行该原语；
  - 原语执行完立刻在其续接点合回去；
  - 不可行的片交给出口认证删除。
  - 延后模式下不需要当场问 Z3，可行性一律留到出口认证。
- **复用**：循环控制量的按值拆片（`executor/region_merge/loop_control.rs`）、`separate_nested_fragments` 的互补片段交付。按 Astra 审查意见，保留"同次求值得到的操作数只取一次"，以及符号长度按当前模型选择候选或余集的语义。
- **候选太多时**（如 64 位地址）：不能枚举。这时值本来就应该保持符号（地址、宽度已有合并路径），检查是哪种原语强求具体值，把它改成接受符号值。实在需要具体值才拆，并在报告里列出这类原语。

### 符号字符串

- **现状**：`string_of_segment`（`primop.rs:3594`）先取模型再要求取值唯一，否则报 `SymbolicLength`。`hex_str`（`:3275`）、`decimal_string_of_bits`（`:3653`）类似。
- **做法**：符号位向量格式化时，返回符号字符串，不要求唯一。可选做法：
  - 惰性项：记下源位向量表达式和格式；
  - 带守卫的字符串选择。
- **字符串操作**：
  - 拼接保持符号；
  - 相等比较转成源位向量上的谓词，例如 `string_of_bits(y) == "0b01"` 等价于 `y == 0b01`；
  - 打印类原语输出符号形式，不分叉；
  - 只有真正需要具体字符串的消费者（如按名字查表）才按值局部拆分。
- **核对**：确认 CSR 名称映射（`csr_name_map`）这类已有的配置替换、回调与本机制不冲突。

### 回归

- `UnknownDeferredMode`、`UnknownFiniteDomain`、`RetryOperand` 对应的失败场景，期望都改成合并成功。
- 新增场景：
  - 目录里 `bits_str` 的例子：`b` 和 `x` 都为符号，写死一条合并路径；逐输入的字符串结果正确，不报 `SymbolicLength`；
  - 字符串比较转谓词；
  - 拼接后打印。
- 跑 clause：`CSRImm`、`CSRReg`、`VSXSEGTYPE`、`VLSEGTYPE` 120 秒档，与 [clause-screen3](result-clause-screen3.md) 对比。这几个是 `UnknownDeferredMode` 和 `RetryOperand` 的主要来源。

## `effects51`：状态更新一律带守卫合并（sol high）

- **相关站点**：`StateEffectReason`（`executor/speculation.rs:113`）共 10 个子原因：ZeroByteWrite、OpaqueRangeOverlap、MissingRamVersion、CustomRegion、RemoteArmNotTransferable、LoopMemoryWrite、LoopExitShape、LoopRegisterOrder、LoopExitPrefix、IndirectWriteDepth。
- **发出位置**：`executor/frame.rs:691`，`executor/region_merge.rs:649`、`:659`、`:689`、`:2541`、`:3214`，`memory.rs` 约 360 行的推演判据，`executor.rs` 约 1062 行的间接写检查。
- **原则**：`ordered_events=false` 时，读写只是状态更新，加守卫即可合并。逐个子原因处理：
  - 能作为带守卫状态更新的，就改为合并。例如：
    - 计数器、分支公告：守卫自增；
    - 间接写：对每个候选寄存器做 `ite(guard ∧ ref == R, v, old)`；
    - 零字节写：现在已无事件，去掉拒绝；
    - 循环内的内存写、寄存器次序：不比较次序时不该拒绝。
  - 不属于效应、而是实现缺口的（如缺 RAM 版本、远端臂不可转移、自定义区域），找出缺口修掉。
  - 确实修不了的，在报告里写明原因。
- **`ordered_events=true`（非缺省）**：保持现有严格行为，不改。
- **回归**：
  - `branch-cycle-effect`、`zero-byte-store`、`indirect-register-write` 等失败场景，期望改成合并成功；
  - 每个能触发的子原因各补一个场景；
  - 全符号 TOML 下（`region_global_state=true`）的间接写也要覆盖。

## 通用验收（三个任务都要）

- 全矩阵：
  - 原有场景逐格一致，或只出现按预期的多合并，每一处差异都要解释；
  - 改成"合并成功"的场景全部 PASS。
- `cargo test -p isla-lib -- --skip i128_to_i64`（缺省并发），`cargo fmt`。
- 冻结 SD／LOAD 跑 600 秒，与 isarch 同机同时对照，不变慢。
- 拒绝统计：在 RIVVTYPE、CSRImm、VSXSEGTYPE、AMO 上跑 120 秒档，按原因列出 `[SPECULATION_REJECT_STATS]` 的变化。

## 通用规则

- **工作树**：用 git worktree 建在 `.worktree/isla-<任务名>-20261201`，分支 `perf/<任务名>-20261201`，基于 isarch 最新头（`d77c384c` 或之后）。不复制源码，cargo target 放在 worktree 内。
- **提交**：
  - 一个功能一个提交，实现和测试放在同一个提交里；有里程碑才提交；
  - 提交说明用 `类型(范围): 中文描述`；
  - 代码和提交说明里不出现计划编号或任务名；
  - 新场景按功能命名，放进合适的子目录。
- **禁止事项**：
  - 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；只写本任务报告；
  - 不加开关、白名单、探索限制、环境变量；
  - 不改 Sail 模型；不在 Isla 里硬编码模型函数名；
  - 不为通过测试而放宽逐输入判据。
- **并行**：三个任务和 `crypto-regress50`、`loop-domain50`、`pmp-rss50` 同时进行，会改到同一批执行器文件。交付前 rebase 到 isarch 最新头，冲突自己解决，并重跑矩阵。
- **长任务**：交给 scheduler，节点优先用 4090，不指定 preston，`-T 32`。不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-<任务名>.md`，中文。
  - 先写结论：哪些原因已消除，哪些仍会拒绝，为什么；
  - 再写实现（文件:行号）、场景期望的变更理由、测试、证据和提交号。
