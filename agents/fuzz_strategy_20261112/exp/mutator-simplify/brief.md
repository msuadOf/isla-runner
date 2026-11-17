# 任务：把 fuzz 变异器简化为通用的"求解取点"，去掉 8 位切片/字段掩码/父值钉死/PPN 偏好

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。不做 git 写操作。只在 `.worktree/isla-randfill-20261112` 里改（随机填值已在此树，变异要用它）；不动主工作区、其他 `.worktree/`、scheduler/、emu/XiangShan。不要过度测试：相关单测通过 + 一次小规模真实冒烟即可。

## 用户的设计意图（已明确，不要再讨论）
isarch 里的机制都是**通用机制**，fuzz loop 也是。变异 = 对 corpus 里选中的一个 path/类，由 DAG 选一个语义相近的 path/类（形态 B：同路径、守卫向量汉明距离最近的邻类；形态 A：同一个类），然后对该类的约束**直接用 Z3 求解，取随机值**（随机来自已实现的 `sat.phase=random` + 对未约束变量的随机填值），并排除该类已出现过的解。**不要**做"只放开一个 8 位切片、其余钉死为父值"这类局部变异，更不要有任何针对页表/PPN/某个字段的特化逻辑。理由：8 位切片会拖慢求解、可能改出约束外的值、而且是为某个功能特化。

## 现状（读代码确认）
`isla-lib/src/executor/sample_mutation.rs` 的 `PathMutator::generate_inner`：形态 A 为每个可变字段的每个 8 位切片构造候选掩码，固定其余字段/位为父值，要求所选字段与父值不同，再按 8 位一桶随机极性偏好逐桶求解；形态 B 放开"受翻转守卫影响的位"，其余钉父值；还有 `avoid_known_ppn_overflow`（`sample_mutation_ppn.rs`，该偏好已被用户禁止）。调用方：`src/isarch/fuzz/mutator.rs`、`campaign.rs`（选邻类、A/B 各 50%）。

## 要改
1. `generate_inner` 改成：断言父 entry 被原路径接纳（若不再需要父绑定就去掉，但要保证"目标类可满足"与"每个 mutant 经 judge/--check-samples 认证后确实落在目标类"）；约束 = 目标守卫向量（类）∧ 排除该类 `history` 里已出现的整解；求一次解，取值由随机相位+随机填值决定，随机流仍由 `(random_seed, scenario, mutant id)` 派生，保持确定性可复现。形态 A、B 用同一套求解，区别只是目标类是父类还是邻类（邻类由 campaign 的 `neighbors` 选，保持不变）。
2. 删除：字段切片/掩码候选、`fixed_buckets`/`bucket_rejections` 相关统计、`sample_mutation_ppn.rs` 与 `avoid_known_ppn_overflow`（含 CLI `--fuzz-avoid-known-ppn-overflow`、options.rs、campaign.rs、mutator.rs、tests 里的引用；若删除 CLI 选项会破坏已有测试/脚本，改为保留选项但报错"已移除"，并在报告里说明）。
3. 若"类内已无新解"：返回 None（现有 `try_mutate` 语义），campaign 已有处理，保持。
4. 更新/删除 `sample_mutation_tests.rs` 里断言"局部性/只改一个字节/PPN 偏好"的测试，保留并补：目标类命中、整解排重、同随机流确定性、形态 B 落在邻类。
5. 文档：在 `isla/agents/path_merge_call_support/fuzz-step3.md` 之类现行文档中，对旧描述加"此处已被 2026-11-12 简化取代"的注记（历史结论不静默删改）；`agents/rust_testcase_20261112/` 或本目录写 `exp/mutator-simplify/result.md`。

## 验证
- `cargo test`（相关包/筛选，`-j 4`）通过；
- 小规模真实冒烟：用该树 release `isarch` 对一个已有小场景（例如 `agents/rust_testcase_20261112/` 下 L1/随机填值时用过的 Sv39 LOAD 配置，**不带 --prestate**）做 ~100 个 mutant，A/B 各约一半，全部 judge 认证落在目标类；记录每个 mutant 的平均变异耗时，与改前对比（改前可用 git stash 外的方式：直接用旧二进制或读已有 profile，不要动 stash）。
- 如实写：没测的、风险、对既有 campaign 数据的影响（旧 campaign 的 mutant 是局部变异产物，结论只适用于旧算子）。

## 交付
`exp/mutator-simplify/result.md`（①一句话结论 ②改了什么 ③数据 ④风险/未测）。最终回复 ≤ 10 行。同一步 30 分钟无进展就停下写报告。
