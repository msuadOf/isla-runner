# isarch 相关测试重构方案（草案，待用户过目，2026-12-03）

## 一句话

isarch 的测试分在三处、三套写法，没有统一入口，也不在合入门槛里，所以坏了没人发现。打算：
- 端到端测试从 bash 改成 Rust，并删掉已经失效的部分；
- 大文件里的内嵌测试按主题拆开，重复的搭建代码抽成共享夹具；
- 最后用一个 `make test-isarch` 入口把全部 isarch 测试纳入合入门槛。

## 范围

**包含**（都与 isarch 有关）：

| 位置 | 规模 | 内容 |
| --- | --- | --- |
| `test/isarch/cli/test_isarch_cli.sh` | 13 项，bash | 命令行参数、`list-instructions` 与期望文件对比、`debug-*` 子命令 |
| `test/isarch/cli/solve-state/test_isarch_cli_solve-state.sh` | 17 项，bash | `solve-state` 端到端：LOAD/STORE 是否路径爆炸、内存区域配置、PMA 区域、`executeas` 的 C_MUL/C_LD/C_SD、符号断言 |
| `test/isarch/misaligned_access/` | 1 个 example 程序 | 非对齐访问定向回归，需要手工准备专用 IR 和配置，再手工运行 |
| `test/isarch/fixtures/encdec_guard.{ir,toml}` | 小 IR 夹具 | 被 `exec.rs` 的单测用 `include_str!` 引用 |
| `isla/tests/*.rs` | 6 个文件、38 项 | 用 isla-lib 执行器加 isarch 顺序内存模型，手搭 IR 测执行语义（宽位、写读一致、菱形合流、数组遮蔽等） |
| `src/isarch/` 内嵌单测（除 fuzz） | 约 300 项 | `exec.rs` 88 项（第 3,319 行起约 2,900 行）、`target.rs` 46、`memory_model.rs` 34、`memory_builder.rs` 20、`pma/tests.rs` 19、`region_options.rs` 17 等 |

**不包含**：
- `src/isarch/fuzz/`（含 testcase、difftest，约 46 项）：属于 T2/T3，现在只关注 T1。
- `test/path-merge/`：路径合并矩阵，有自己的维护流程。
- `test/property/` 等 isla-property、upstream 的测试：与 isarch 无关。

## 现状的问题（已核实）

1. **`solve-state` 脚本已经失效**。
   - 它靠 27 个 `ISLA_RISCV_*` 环境变量开关内置检查（例如 `ISLA_RISCV_BUILTIN_PMP_CHECK`），但现在 Rust 代码里已经没有任何地方读这些变量。
   - 有几项的预期本身也过时了。例如 `t_load_no_gates_timeout` 断言“关掉检查后 LOAD 在 30 秒内必定超时，否则算失败”；现在路径合并已能处理这类情形，这个预期不再成立。
2. **找不到 IR**。两个脚本默认读 `rv64d.ir`，一个在仓库根，一个在 isla 上一级目录，两处现在都没有。不手工指定路径就跑不起来，所以平时没人跑。
3. **集成测试此前不在合入门槛里**。12-02 积了 14 项旧失败才被发现，`seq_constrained_diamond_must_preserve_values` 也是这样坏的（修复任务 `seq-diamond96` 在跑）。12-03 已把 `cargo test -p isla --release` 加进公共规则的门槛。
4. **大文件内嵌测试**：
   - `exec.rs` 是一个 306 KB 的单文件，测试占一半，在一个扁平的 `mod tests` 里，主题混杂：执行、重放内存、encdec 守卫、阶梯写、样本多样化、收集器、clause 跟踪等。
   - 拆分写法不统一：有的拆成 `xxx_tests.rs`，有的放在 `xxx/tests.rs`，有的仍内嵌。
5. **搭建代码重复**：新建 `Symtab`、`SharedState`、求解器上下文、内存的样板，在 `exec.rs`（32 处）、`target.rs`（28 处）和集成测试里反复出现。
6. **非对齐访问回归没有自动化**：需要手工准备带 `test_misaligned_access_policy` 的严格 IR，再手工运行，实际上没人跑。

## 方案

### 分三层，各有固定位置

| 层 | 测什么 | 位置 | 输入 | 进不进默认门槛 |
| --- | --- | --- | --- | --- |
| 单元 | isarch 内部函数（配置解析、内存模型、收集器、样本…） | `src/isarch/<模块>/tests/<主题>.rs` | 手搭数据或仓库内小夹具 | 进 |
| 执行语义 | isla-lib 执行器加 isarch 内存模型的组合行为 | `isla/tests/<主题>.rs`（保留，按主题重命名、合并） | 手搭 IR | 进 |
| 端到端 | `isarch` 命令行：参数、`list-instructions`、`solve-state` 输出、配置报错 | `isla/tests/cli_*.rs`，用 Rust 调用编译好的 `isarch` | 小夹具 IR 进默认门槛；需要完整 rv64d 的放长测试目标 | 小夹具的进；长的不进 |

### 逐项处理

1. **`test_isarch_cli.sh`（13 项）**：改写成 Rust 端到端测试。
   - 命令行参数、未知子命令、缺参数报错：用小夹具 IR。
   - `list-instructions` 与期望文件对比：需要完整 IR，放进长测试；期望文件和生成脚本保留。
2. **`test_isarch_cli_solve-state.sh`（17 项）**：
   - **删除**：基于环境变量开关、断言“路径爆炸必定超时”的 4 项（`t_load/store_no_gates_timeout`、`t_load/store_with_gates`）。前提已不成立，SD/LOAD 的完成性已由两小时正式验收覆盖。
   - **改写为 Rust 端到端测试**：配置报错必须硬失败（内存区域、PMA 区域）、符号内存区域、默认区域兼容、`executeas` 三项、真实 LOAD/STORE 前后态、PMA 区域内 RAM 写入、符号断言值域。能用小夹具的放默认门槛，必须用完整 IR 的放长测试。
   - 改写时逐项写明对应关系，删除的写明理由。
3. **非对齐访问 example**：改成长测试目标里的一项，用参数显式传入 IR 和配置，缺输入就报错退出；保留它原有的 judge 校验。
4. **`isla/tests/` 的 6 个文件**：
   - 内容保留，按主题重组：宽位与算术、顺序内存的宽度与写读一致、合流与菱形、数组和切片边界。
   - 搭建代码抽到 `isla/tests/common/`。
   - 与路径合并矩阵逐项对照，确认重复的只留一处，删除时写明覆盖它的场景名。
5. **`src/isarch/` 内嵌单测**：
   - `exec.rs`、`target.rs`、`memory_model.rs` 的测试拆到 `<模块>/tests/<主题>.rs`，统一成一种写法。
   - 共享夹具（建 Symtab、SharedState、求解器、内存）放 `src/isarch/test_support.rs`，只在 `#[cfg(test)]` 下编译。
   - 只搬移和去重，不改被测代码，断言不减弱。
6. **统一入口**：
   - `make test-isarch`：跑 isla crate 的全部默认测试，预计几分钟，进合入门槛。
   - `make test-isarch-long IR=… CONFIG=…`：需要完整 rv64d IR 的端到端测试和非对齐访问回归，缺输入报错。合入门槛里只在改动涉及命令行或内存配置时要求跑。
   - 原 `test/isarch/test_isarch.sh` 及两个 bash 脚本在改写完成后删除。

### 步骤与提交

1. 盘点：每项实际跑一遍，记下结果，并与路径合并矩阵、isla-lib 单测逐项对照。只读，交一张表。
2. 加测试夹具和 `test_support`，不动任何测试。
3. 逐模块拆分内嵌单测，一个模块一个提交，前后测试数逐项对得上。
4. 改写端到端测试，先改写、再删 bash 脚本，各一个提交。
5. 加 `make test-isarch`、`make test-isarch-long`，更新公共规则的门槛和 README。

实施交给 Codex（sol high），单独工作树，合入前由我核对测试数对应表。

## 风险

- **合并冲突**：拆分 `exec.rs` 等大文件时，在跑的分支（AMO、向量写回、分段增长）如果新增了这些文件里的测试，合并时会冲突。冲突只发生在测试代码里，由我合入时解决。也可以等这几个分支合入后再拆 `exec.rs`。
- **`seq_constrained_diamond`**：由 `seq-diamond96` 处理，重构时原样搬移。

## 需要你定的

1. bash 端到端测试是否全部改成 Rust？
   - 建议改：这样 `cargo test` 一条命令就能跑全，不用再维护两套框架。
   - 不改：bash 脚本继续保留，只修复失效的部分。
2. “路径爆炸必定超时”的 4 项直接删除，同意吗？
3. 需要完整 rv64d IR 的长测试，默认不进门槛，只在相关改动时要求跑，可以吗？
4. 拆 `exec.rs` 是现在就做，还是等在跑的几个分支合入后再做？建议先做其余部分，`exec.rs` 最后拆。
