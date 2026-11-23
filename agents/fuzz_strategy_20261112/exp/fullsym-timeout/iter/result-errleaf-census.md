# long10 错误叶分类统计与纯前态断言核实

## 结论

long10 的 **6,338** 个错误叶全部是同一种可达的断言排除：
`pmp/pmp_control.sail:77:6–77:80` 的 `Assertion failure`。该站点的失败条件是
`pmpcfg_n[i].A == NA4 && sys_pmp_grain >= 1`；它只读初始 PMP 配置和固定的平台
参数，不读 LOAD 编码、访存地址或页表内容。因此，纯前态断言排除为 **6,338/6,338
（100.00%）**。上一轮“long10 的 6,338 个错误叶全部来自 NA4 前态断言”的结论成立。

这里的“错误叶”是开启 `arm_error_leaf` 后保留下来的断言失败前沿。缓存终态名称为
`execution_error`，但这次的 6,338 条并不表示模型执行发生了 Type、BadRead 等真正的
执行错误；它们的错误字符串全部是 `Assertion failure`，应按断言排除处理。

| 分类（long10 已检查错误叶） | 数量 | 占错误叶 | 依据 |
| --- | ---: | ---: | --- |
| 纯前态断言排除 | 6,338 | 100.00% | 全部终态行的来源和错误字符串相同，且该断言只依赖 PMP 前态。 |
| 非前态断言排除 | 0 | 0.00% | 未见第二个断言来源。 |
| 真正执行错误（非断言 `ExecError`） | 0 | 0.00% | 终态日志未见非 `Assertion failure` 的 `execution_error`。 |
| SMT 超时错误叶 | 0 | 0.00% | 未见以 SMT 超时写出的错误叶；区域内部 timeout 统计不能改算为错误叶。 |
| `solver_unknown` 错误叶 | 0 | 0.00% | 未见以 `solver_unknown` 写出的错误叶。 |
| 逐路径到限错误叶 | 0 | 0.00% | 到限未作为 `PATH_CACHE_TERMINAL` 错误叶写出。 |
| 无法判定 | 0 | 0.00% | 6,338 条均有完整来源和错误字符串。 |

长跑仍有与错误叶不同的未完成工作：`summary.json` 记录最终逐路径到限 102 条，程序在
7,206.899 秒到总限后被 TERM；区域统计还记录 `solver_unknown` 963 次、timeout 44 次
（分别为已结束区域尝试的 all-outcomes 计数）。这些不是缓存终态的错误叶，不能并入上表，
也不能由现存汇总反推为 963／44 条独立路径。

### 错误站点前 20

现存 long10 日志只有一个错误叶站点，故“前 20”只有下列一项；其余 19 项为 0，不能虚构
来源或分类。

| 排名 | Sail 站点 | 错误叶 | 分类 | 纯前态依据 |
| ---: | --- | ---: | --- | --- |
| 1 | `pmp/pmp_control.sail:77:6–77:80`，`pmpMatchAddr` | 6,338 | 纯前态断言排除 | NA4 分支由 `pmpcfg_n[i][A]` 选中，失败测试只读 `sys_pmp_grain < 1`。二者均为前态／固定平台输入。 |

同一口径的长跑对照也只出现这个站点：long7 为 3,692／121（错误叶／正常终态）、long8 为
4,511／151、long9 为 5,015／190、long10 为 6,338／242。四轮各自所有
`execution_error` 终态均指向第 1 项；这支持该结论在该冻结配置链上稳定，但不把它外推到
其他 clause、平台配置或后续 IR。

## 证据与判定过程

### 1. long10 的全量日志核对

受测项为 `.worktree/isla-long10-20261121/artifacts/A/`：Isla `5a008335`、冻结 Sail-RISC-V
`2edce019` 的 IR、`LOAD`、T32、`arm_error_leaf = true`。对 `raw.log` 的全部
`[PATH_CACHE_TERMINAL]` 行按终态、来源和错误字符串分组，得到：

| 终态 | certification | 数量 | 来源／错误 |
| --- | --- | ---: | --- |
| `execution_error` | `checked` | 6,338 | 全部为 `pmp/pmp_control.sail 77:6 - 77:80`／`Assertion failure`。 |
| `normal` | `checked` | 242 | 无错误来源。 |

总数 6,580 与 `A/summary.json` 的 `terminal_log_counts`（6,338 个
`execution_error/checked`、242 个 `normal/checked`）一致。long10 的缓存段文件后来被清理，
且此次发布没有生成 manifest；本报告没有声称重新读取缓存或 judge 了错误叶。分类证据是保留的
全量终态日志，而不是抽样诊断：汇总中的 `execution_error_log_lines = 102` 只是诊断限流后的
日志行数，不能拿来替代 6,338 的计数。

### 2. 为什么缓存标签是 `execution_error`

`isla/isla-lib/src/executor/region_engine.rs:61–95` 在开启 `arm_error_leaf` 时，会为
`ExecError::AssertionFailure` 冻结失败臂、保存其完整到达守卫和 checkpoint。随后
`region_merge.rs:874–910` 在根保存点上检查该守卫；UNSAT 的失败臂丢弃，SAT 的失败臂才发布。

`isla/src/isarch/samples.rs:331–336` 将任意已保留的 `frame.arm_error()` 序列化为
`Terminal::ExecutionError`，所以这个标签是存储联合类型，不是本次原因分类。schema 7 的
缓存通过共享前缀段保存路径（`isla/src/isarch/path_cache.rs:601–602`），manifest 则将
`Terminal::ExecutionError` 单列为 `execution_error_paths`，并从 `normal_paths` 扣除
（`path_cache/publish.rs:223–248`）。这解释了“错误叶”有可审计来源和完整守卫，且不混入正常终态。

### 3. NA4 条件只依赖前态

冻结模型 `2edce019` 的相关代码如下。

| 位置 | 已确认事实 | 对依赖性的含义 |
| --- | --- | --- |
| `sail-riscv/model/pmp/pmp_regs.sail:21` | `sys_pmp_grain` 来自 `config memory.pmp.grain`。 | 是固定平台输入；long10 配置将其固定为 10。 |
| `pmp_regs.sail:27–36,44–45` | `NA4` 编码为 `0b10`，`A` 是 `Pmpcfg_ent` 的位 4..3，`pmpcfg_n` 是 PMP 配置寄存器数组。 | 选中 NA4 的值来自 PMP 前态。 |
| `pmp_control.sail:65–80` | `pmpMatchAddr` 仅在 `ent[A]` 解码为 NA4 的分支执行第 77 行 `assert(sys_pmp_grain < 1)`；地址和宽度只在断言之后参与 `pmpRangeMatch`。 | 失败臂条件为 `A=NA4 ∧ grain>=1`，不含地址、指令或页表数据。 |
| `pmp_control.sail:118–122` | `pmpCheck` 从 `pmpcfg_n[i]` 取 `cfg` 后调用 `pmpMatchAddr`。 | 传入 `ent` 是该次检查读取的前态 PMP 项。 |
| `pmp_regs.sail:118–130` | 合法 CSR 写入经 `pmpWriteCfg`；在 `G>=1` 时 NA4 被改为 OFF。 | 这条断言排除的是全符号前态绕过写入合法化后留下的非法组合，不是 LOAD 的可见结果。 |

long10 的 `scenario-A.toml:51–53` 固定 `sys_pmp_count=64`、
`sys_pmp_usable_count=32`、`sys_pmp_grain=10`，而 `pmpcfg_n`／`pmpaddr_n` 没有模型初始化，
读取时为符号前态。因而此轮的完整条件可化为“相应前态 `pmpcfg_n[i].A` 不是 NA4”；保守实现时
仍应保留实际失败叶的**完整到达守卫**，不能把这个化简无条件套到所有 PMP 项。

例如，若较早的 PMP 项已匹配并提前返回，较晚 PMP 项即使是 NA4 也不会到达断言。无条件加入
`pmpcfg_n[i].A != NA4` 会删掉本来有效的前态；完整守卫的否定才保持原执行的可达域。

## 自动回灌前态约束的可行性意见（未实现）

对 long10 这一冻结运行，自动收集可覆盖 **6,338/6,338（100.00%）** 已检查错误叶。这个比例
只表示错误叶数量，不表示总耗时、未完成路径或任何未来运行也会按同一比例下降。

建议采用“第一轮收集、下一轮回灌”的保守流程：

1. 在 `region_engine.rs::advance_arm` 已获得失败臂完整 `reach` 守卫和
   `ExecError::AssertionFailure` 的位置时，为候选记录来源、完整守卫和其符号依赖；继续复用
   `region_merge.rs::publish_arm_errors` 的 SAT/UNSAT 认证，绝不把未认证、Unknown 或 SMT
   失败的叶子变成约束。
2. 仅当守卫中所有自由符号都可追溯到 `setup_pre_state` 后登记的初态寄存器／初态内存符号，且
   不含 `$instruction`、译码符号、执行后写入、访存地址或由页表读取产生的符号时，才接受为
   “纯前态”。来源行相同不是充分条件；依赖检查必须逐个候选做。
3. 将候选保存为可用初态位置表达的谓词 `g`，下一轮添加 **`not g`**。在
   `isla/src/isarch/exec.rs:1859–1865` 调用 `RegisterBindings::apply_constraints` 的同一初始化点
   回灌；无法无损转换成该接口使用的 `Exp<Loc<String>>` 时只报告、不施加。不要把内部 `Sym`
   名字字符串化后猜测其前态位置。
4. 每个自动加入项都输出人工确认清单：Sail 来源范围、错误类型、规范化后的 `g` 与 `not g`、
   全部自由符号及其前态归属、认证结果、覆盖的错误叶数、首次／末次观察轮次和未接受原因。
   同时保留“只报告、不回灌”的开关。

这样做可以把本轮 NA4 非法前态在下一轮入口排除，又不会把真正执行错误、SMT 超时、
`solver_unknown` 或逐路径到限伪装成前态合法性约束。此次简报要求只读调查，故没有修改源码、配置、
缓存或 scheduler，也没有运行 cargo、isarch 或 judge。
