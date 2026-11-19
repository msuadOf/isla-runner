# 块 2：配置驱动的共同输入域 + 同类替代见证（Rust isarch）

## 范围与分支
- 工作树 `.worktree/fuzz-feat-domain-20261119`，分支 `fuzz/feat/common-input-domain-20261119`（基于 `fuzz/main`=1509b7a5）。只改本工作树；**不合并、不提交 Git（Claude 审查后提交）**；不动其他工作树。
- 只改 `src/isarch/fuzz/ablation/input_domain.rs`、`sampling.rs`、`classifier.rs`、`generation.rs`，必要时 `ablation.rs` 中接线处；不改 isla-lib。块 1（testcase/）和块 4（ablation.rs 日志/observe/perf）在别的工作树并行进行，**不要碰 `testcase*`、`observe.rs`、`perf.rs`**，`ablation.rs` 只做最小接线。
- 术语 corpus / corpus entry / mutant。Isla 通用：不新增具体指令集名；域由配置给出（字段引用、位片、槽宽、级数、保留区、允许区间、模式）。

## 背景（读 `exp/pagetable-loop/design.md` 第一、三、五节）
- `ablation/input_domain.rs:37 InputDomain::compile(&self, path, shared) -> Exp<Sym>`：把 runtime 里冻结的输入域编译成表达式，对活动 `ReadMem/WriteMem` 事件检查首字节、末字节、地址回绕。`generation.rs:56 GenerationPool::with_domain` 把域作为额外约束用于 mutant 求解（`ablation.rs:445` 调用）；普通 `campaign` 路径默认域为 `true`。
- 问题：`export-corpus`（`sampling.rs`、`classifier.rs:105,138,357`）取代表解时不带域；某个类的第一个代表在硬件域外（例如 PA 落在平台外/保留区/整槽跨界）时，该类被直接丢掉，而类内可能有可执行解。

## 要实现
1. **域描述配置化统一**：把 `with_domain`（mutant）与代表导出用同一份 `InputDomain` 描述；新增配置项（均在 runtime/`input_domain` 里，缺省保持旧行为，遇未知字段报错，不留旧字段兼容层）：`slot_width`（整槽检查宽度，如 8）、`allowed_ranges`（半开区间列表）、`reserved_ranges`（排除区间）、`check_whole_slot: bool`（缺省 false，保持旧"首末字节"行为）。区间与宽度全来自配置，代码里不出现具体地址常量。
2. **整槽与回绕**：开启 `check_whole_slot` 时，对每个活动内存事件要求 `[addr, addr+slot_width)`（槽对齐后）整段落在某个 allowed 区间内、不与任一 reserved 区间相交，且 `addr + width` 不回绕；同址同值别名允许；预期故障路径（事件不存在）不加该约束，**约束只跟随实际发生的事件**（STORE 3479 类空表输入不能被删）。
3. **同类替代见证**：在导出初始 corpus 时，若某守卫类的代表不满足域/可构造性过滤，在**同一类**内（原路径 ∧ 目标守卫向量 ∧ 域）重新取点（复用 `sample_mutation.rs` 的同类重解入口与 `GenerationPool::with_domain`），记录结果为四种之一并写入导出统计：`original_ok`、`replaced`（找到替代见证，保留原见证与替代见证两条来源记录）、`empty_in_domain`（SAT 证明空交集）、`budget_exhausted`（预算内未解出）。守卫类身份沿用原定义，类目录不变。开关为 CLI/runtime 配置，缺省关闭；**不要用环境变量**。
4. 统计输出：`export-corpus` 的汇总 JSON 增加 `domain_witness: {original_ok, replaced, empty_in_domain, budget_exhausted, classes_total}`。

## 禁止
- 不在域里硬编码平台地址或特权名；不把故障路径或合法别名一并删掉；不改默认行为与既有输出字段含义（只新增字段）。

## 测试（`cargo test --release --lib fuzz::ablation::input_domain` 与受影响模块；构建环境按 `exp/fuzz-loop/raw/initobs/code-done.md`，target 目录 `../target-fuzz-domain-20261119`）
覆盖：活动/非活动事件；整槽跨 allowed 边界被拒、整槽在界内通过；地址回绕被拒；同址同值通过；与 reserved 区间冲突被拒；缺省配置与旧行为逐点一致（用既有 fixture 对比旧结果）；"首个代表失败、同类另一个代表可行"→ `replaced`；"同类无解"→ `empty_in_domain`；未知配置字段报错。再用 `--fuzz-mode mutation-probe` 做本机最小短测（只检查流程不跑硬件，时限 ≤2 分钟、`-T 8`）。不要过度测试。

## 交付
未提交改动 + `exp/pagetable-loop/result-block2.md`（结论先行：做了什么、配置项说明、测试结果、未验证项）。
