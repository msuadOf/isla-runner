# `--check-samples` 的缺失 `mip` 前态调查

## 结论

long11 B-retry 的失败不是缓存读回、LOAD 后态或 `mip` 值本身的语义反例。它是
`--check-samples-judge` 的完整前态预检拒绝了一个旧的代表样例：输入缺少 `mip`，而恢复的
路径要求该键存在。这个预检是有意写下的严格校验，不是 JSON 解析的默认值遗漏；但它与“样例未写
的前态表示无约束”的语义不相容。

最小且通用的改法是不填固定值。删除两处完整键集预检，让已有的 `SamplePath::bind` 只约束样例明确
给出的前态；随后 `SamplePath::concretize_judged` 已会在同一条可满足路径的求解模型上调用
`materialize`，并由其 `set_complete_model(true)` 输出包含缺失寄存器的完整具体见证。这样缺失的
`mip` 和任何其他寄存器都由 DAG 约束选择一个合法值，不需要硬编码寄存器名，也不会把 0、随机值或
当前模型外的值强加给路径。

本轮只读检查，未运行 cargo、isarch 或 scheduler，未改源码、缓存或样例，也未做 Git 写操作。

## 1. 拒收位置和实际判据

`--check-samples` 在 `isla/src/isarch/samples.rs:126-136` 用
`SampleChecker::load` 读取 JSONL，在 `isla/src/isarch/samples.rs:209-212` 对恢复路径调用
`check_path_with_judge`。实际报错位于下游库：

- `isla/isla-lib/src/executor/samples.rs:965-972`：只要启用了 judge 输出，就逐个遍历
  `path.pre.keys()`；任意一个不在 `sample.pre_registers` 中即返回
  `Type error: 缺少前态寄存器`。long11 的 `judged.jsonl` 为空，正是这一处预检先停止。
- `isla/isla-lib/src/executor/samples.rs:527-540`：`SamplePath::judge` 中还有同一完整性检查，
  因而即使绕过前一处，judge 仍会拒收。
- `isla/isla-lib/src/executor/samples.rs:428-485`：真正的绑定只遍历
  `sample.pre_registers`。样例未给出的键本来就不会产生等式约束。

因此，判据既不是“配置 `[symbolic_registers]` 中列出的全部寄存器”，也不是“只要求当前 DAG 已经读取
的寄存器”。它要求 `SamplePath.pre` 的全部键。`SamplePath` 在
`isla/src/isarch/samples.rs:280-310` 先纳入所有已初始化的入口寄存器和 target 前态，再补入执行迹中
“先读、后写”的寄存器。因此，一个未被当前叶子读取、但在入口已初始化的寄存器，同样会触发拒收。

现有单元测试 `isla/isla-lib/src/executor/samples.rs:1263-1286` 明确断言缺键应报错，说明这是被测试锁定
的策略，而不是没有实现默认值。

## 2. long11 样例和配置

触发失败的文件是
`.worktree/isla-long11-20261121/artifacts/B-retry/judge/input.jsonl`。它只有一行：

- `mode` 为 `merge`、`class_id` 为 `null`，表示合并路径的单代表样例；
- `pre_registers` 含 x/f/vector 寄存器及多个 CSR，但没有 `mip`；
- 运行日志在缓存读回、校验和 DTO 重建成功后，于
  `.worktree/isla-long11-20261121/artifacts/B-retry/judge/raw.log:283` 报缺 `mip`；
  `report.json` 对 sample 1 记录 0 条接纳、0 条不一致。

long11 用于建缓存和读回的冻结配置副本
`.worktree/isla-long11-20261121/artifacts/B-retry/judge/scenario.toml` 与
`isla/configs/riscv64_xiangshan_fullsym.toml` 一致：`[symbolic_registers]` 在后者第 67 行开始，
没有 `mip` 条目；整个配置也没有直接设置 `mip`。因此它没有把 `mip` 显式设为当前态符号。

样例自身没有导出配置、命令或来源字段，故不能从该 JSONL 还原它最初由哪一份配置导出。能确认的是：
它是已有的 `merge` 代表样例，而不是 B-retry 从这份 partial 缓存新导出的样例；B-retry 的读回命令只
使用它作 `--check-samples` 输入。缺失原因只能确定为旧样例没有序列化该前态，不能据此断言是哪个导出
版本或配置主动删除了它。

## 3. `mip` 是否影响这个 LOAD 叶子

**目前不能从这次失败断定“不会影响”，所以不能以 `mip=0` 作为语义上安全的补值。** 失败发生在
路径成员检查之前；程序尚未运行 `SamplePath::bind` 的可满足性检查，更没有比较后态。错误本身只证明
恢复的某个 `SamplePath.pre` 有 `mip` 键。

缓存 manifest 的全局 `pre_state` 中不含 `zmip`，而 name table 中存在 `zmip`。这与源码的构造规则一致：
`mip` 可能来自已初始化入口寄存器，也可能来自“读早于写”的执行事件；仅凭 `path.pre` 的完整性预检
无法区分两者。long11 的 per-path 内容在 `paths.bin`，而本轮硬性约束禁止用 isarch 读回或执行 DAG，
manifest 不提供每个叶子的 `ReadReg(mip)` 或分支清单。

所以本轮的精确结论是“未验证”，而非“没有读取”。若以后需要作专门诊断，应在不改样例的前提下从该
缓存的 `SamplePath`／事件中列出 `ReadReg(mip)`、相关守卫和最终路径签名，再判断该叶子是否受它影响。
若确实没有读取，任一可表示的值都不改变这个叶子的约束；若有读取或分支，固定 0 或随机值会选择一个
特定完成，而不是原来“未指定”的语义。

## 4. 建议的最小实现

建议修改 `isla/isla-lib/src/executor/samples.rs`，不改 RISC-V target、TOML 或样例格式：

1. 删除 `SampleChecker::check_path_with_judge` 第 965-972 行的完整前态预检。
2. 删除 `SamplePath::judge` 第 536-540 行的同类预检。
3. 保留 `SamplePath::bind` 的现状。它只给输入中存在、且当前路径认识的键加等式；未知额外键继续忽略。
4. 保留 `concretize_judged`（第 488-524 行）和 `materialize`（第 325-425 行）。它们从同一受 DAG、
   前态、内存和后态约束限制的求解模型导出完整 `judged.sample.pre_registers`，自然补齐 `mip`。

这相当于“取 DAG 约束下的任一值”，而不是“默认 0”或“随机”。前两者可能令一个原本可接纳的部分样例
错误地不接纳，或把输出改成与输入期望不相容的路径；随机还会使 judge 不可复现。

这一语义是存在式完成：样例明确给出的字段、入口内存、返回值和后态仍必须与某条路径一致；省略字段表示
允许求解器选择一个完成。若未来要证明“所有 `mip` 取值都产生同一后态”，那是额外的全称唯一性需求，
不能把它伪装成缺字段检查。

### 应补的测试

- 将现有 `samples_judge_rejects_missing_pre_register_and_nonunique_post` 的“缺 x 必报错”部分改为：
  缺 x 仍可 judge，输出的 `judged.sample.pre_registers` 含模型选出的 x；保留“后态不唯一”断言。
- 单独构造一个未读取的前态寄存器：缺它的样例可接纳，judge 输出补齐该寄存器；显式给值时结果保持不变。
- 构造一个读该寄存器并以其控制守卫或结果的路径：缺字段只能在存在满足完成时接纳，输出必须记录实际选择；
  与期望结果不相容时必须不接纳。
- 覆盖 `--check-samples-judge` 入口，确保 `check_path_with_judge` 不再在路径循环前报缺键，且只写一条
  完整 judged 输出。
- 保留完整样例、错误类型/位宽、未知额外键、重复接纳和后态不唯一的既有拒绝测试，确认放宽的只有“缺失
  前态等于无约束”。

## 证据范围

- [long11 结果](result.md#long11) 记录缓存读回成功和本次 1 个未接纳样例。
- [B-retry 输入](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/judge/input.jsonl)、
  [运行日志](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/judge/raw.log) 与
  [检查报告](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/judge/report.json) 给出该样例和
  实际报错。
- 本文没有把 partial 缓存或这次未运行的 judge 写成语义 PASS。
