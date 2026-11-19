# 能力测试：内层路径合并失败不得影响外层合并成功（以 LOAD/STORE 的结构为参考例子）

## 要固定的正确行为（用户 2026-11-18）
区域内嵌套的子区域或函数调用里，**合并（merge）阶段**哪怕失败（例如两臂在内层汇合点留下不同的具体字符串/整数，值合并做不了），也**不得**使外层区域失败：**内层可以合并失败，外层仍然合并成功。** 合并失败是**局部事件**——只影响这一个汇合点：该汇合点不合并，各片段作为独立片段继续往下走（退回普通分叉），祖先区域在自己的汇合点对到达的全部片段做 n 路合并。现状（`isla-lib/src/executor/region_merge.rs` 约 :735 `if nested { Err(error) }`）是内层失败向上抛，整个外层直到根都作废，所以这批测试**现在预期是红的**；它们是共享区域核心重构任务（`exp/flat-merge-20261118`，flat-merge3）的验收标准。

## 参考例子：LOAD / STORE 的结构
`sail-riscv/model/extensions/I/base_insts.sail:285` 的 `execute LOAD`（`match width { 1 => vmem_read(.., 1, ..) 2 => .. 4 => .. 8 => .. }`）：**最顶层是非常对称的 4 臂，臂与臂只在常量取值上不同，肯定能合并**；每条臂里调用同一个重函数（`vmem_read`：页表遍历、PMP、PMA），其内部深处有合不上的地方。要求：深处合不上，顶层 4 臂仍然合成一个。用合成 IR 复刻这个形状，不要依赖真实 Sail 模型。

## 工作树
`.worktree/isla-nested-fail-tests-20261118`，分支 `test/nested-merge-failure-20261118`（基于 isarch@966486b7）。**只新增测试与测试辅助**，不改生产代码；允许把 `region_merge_tests.rs` 里被复用的私有辅助函数（`paths_with_state`、`equivalent_paths`、`import`、`differential`、`input`、`helper` 等）改成 `pub(super)`/`pub(crate)`（最小改动），或抽到共用的测试辅助模块；不要大范围搬动现有测试。

## 要写的测试（详细）
新建 `isla-lib/src/executor/tests/nested_merge_failure_tests.rs`，在 `isla-lib/src/executor.rs`（约 :4051 的 `mod region_merge_tests;` 旁）注册。参照 `region_merge_tests.rs` 里已有的写法（合成 `Instr` 序列、`paths_with_state`、`equivalent_paths` 做"与不合并的普通执行等价：返回值关系相同、覆盖相同"的差分判据、`shared.execution_stats.merge_json()` 读区域统计）。构造"内层合并必然失败"的方法：两臂在内层汇合点各自留下**不同的具体 `Val::String`（或不同的具体 I64）并且该变量在内层汇合点之后仍然存活**（之后被使用一次，再在外层汇合点之前变成死变量）——默认配置下值合并会因具体值不同而拒绝（参见 `isla-lib/src/executor/region_merge.rs` 的 `merge_val`/`concrete_required`）。不要开启任何"合并具体值"的候选开关。

1. **`nested_inner_merge_failure_outer_merges_load_shape`（核心）**：两个符号布尔输入选出 4 臂（模拟 `width∈{1,2,4,8}`），每臂调用同一个辅助函数 `access(k)`，`access` 内部有一个会合并失败的区域（上述具体字符串不同）和一些可正常合并的分支。**断言**：①根区域尝试 success（统计里根 outcome 为 success；用 `merge_json()`/诊断读取）；②完成的路径数 = 1（顶层 4 臂合成一个），且 `records` 非空；③用 `equivalent_paths` 断言与完全不合并的普通执行语义等价（返回值关系和覆盖相同）。
2. **`nested_three_levels_innermost_fails`**：三层嵌套区域，只有最内层合并失败，其余两层和根都应成功。
3. **`nested_callee_region_fails_caller_merges`**：被调用函数里的区域合并失败，调用方的区域仍合并成功。
4. **`nested_inner_failure_reasons`**：内层失败的原因取两种以上：(a) 值合并（具体字符串不同）；(b) 其他合并阶段原因（如内层区域步数预算耗尽——给该内层很小的 `step_budget` 但外层足够；或出口义务无法认证的情形，视现有可构造性选一个）；每一种都断言外层成功，且内层失败原因被记录在诊断里（不丢）。
5. **`nested_failure_is_local_to_its_join`（反例/边界）**：当失败发生在**外层汇合点自己**（外层汇合点之后仍存活的变量在各臂里是不同的具体字符串）时，外层这一层应当不合并（路径数>1），但**不得连累更外层**：再套一层最外区域，最外层仍成功合并其余部分；并与普通执行等价。这一项**现在可能就是绿的或红的，如实标注**。
6. **`nested_failure_defer_and_immediate`**：把 1 在 `defer_exit_check` 开/关两种配置下各跑一次（沿用已有测试设置 `RegionOptions`/`path_merge` 配置的方式，见 `region_merge_tests.rs` 里 defer 相关用例）。
7. 所有用例通过一个 `strategies()` 辅助函数参数化"合并策略"，目前只返回 `[recursive]`；平铺组织者（`exp/flat-merge-20261118`）合入后在这一个函数里加上 `flat` 即可让同一批测试覆盖两种组织者（`merge_strategy` 配置尚未存在于 isarch，这里先留一个明确的扩展点和注释，不要伪造配置项）。
8. **有序/无序事件**（`ordered_events`，只在平铺里有）这批测试暂不包含，留注释说明由平铺任务补。

## 红灯处理
现状下 1、2、3、4、6 预期失败。**不要为了变绿去改生产代码或放宽断言。** 给这些测试标 `#[ignore = "待共享区域核心：内层合并失败不得使外层失败（flat-merge3）"]`，使默认 `cargo test` 保持绿；同时：(a) 在报告里用 `cargo test -p isla-lib --lib nested_merge_failure -- --ignored --test-threads=1`（`RUST_MIN_STACK=67108864`）实际跑一遍，**逐个贴出失败信息**，证明它们失败的原因恰好是"内层失败导致外层失败"（例如根 outcome 是 rejected、路径数>1），而不是测试本身写错；(b) 对每个红灯测试，写一个**"控制变量"版本**（把内层失败的因素去掉，例如两臂留下相同的具体字符串）并断言它现在**通过**（不 ignore），证明测试骨架本身是对的，红灯确实由"内层合并失败"这一个因素引起。5 如果现在就绿，则不 ignore。
测试里如实记录：用 `#[ignore]` 的测试清单、预期的变绿条件（共享核心重构完成，由 flat-merge3 任务取消 ignore）。

## 验证
`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1` 与新测试文件的非 ignore 部分通过；原有区域/去重/共享历史/配置测试不变。不要跑实验，不需要 scheduler。

## 规则
- 只改本工作树测试；中文注释；防御性编程；先检索复用已有辅助，不新创平行写法；git 提交在本分支内完成，不 push；不要合入 isarch（我来合）。
- **报告用绝对路径**写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「内层合并失败不影响外层：能力测试」，写前重读、局部编辑）；不要写进 isla 工作树的 `agents/` 里的 result.md。
- 单步 30 分钟无进展停下汇报。
