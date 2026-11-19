# 块 4：固定闭环见证（父 → mutant → 认证 → 硬件观察 → 入 corpus → 再选父）

## 范围与分支
- 工作树 `.worktree/fuzz-feat-witness-20261119`，分支 `fuzz/feat/loop-witness-20261119`（基于 `fuzz/main`=1509b7a5）。只改本工作树；**不合并、不提交 Git**；不动其他工作树。
- 改动限于 `src/isarch/fuzz/ablation.rs`（campaign 日志与记录）、`ablation/observe.rs`、`ablation/perf.rs` 的日志/记录字段与测试，及新增一个只读的汇总/校验入口。块 1（testcase/）与块 2（input_domain/sampling/classifier/generation）并行，**不要碰它们**。
- 术语 corpus / corpus entry / mutant。Isla 通用，不新增具体指令集名。

## 背景（读 design.md 第四、五节）
`ablation.rs::campaign`（约 :382）每个有效 mutant 已写 `certified.jsonl`（含 `new_feedback`）、`ablation.rs:472` 的 record 含 `parent_entry`、`parent_sample_id`、`parent_identity`、`target_identity`、`operator`（A/B）。进入 corpus 时 `entries.push`（约 :518，:586）。已有真实二代例：STORE/T 的 `3474 → 3565`。缺口：没有一条稳定、可验收的链路记录把"父 ID、mutant ID、目标类、认证结论、硬件观察、入 corpus 原因、下一代父 ID"串起来，要看 corpus 数变大难以确认真的被再次选作父。

## 要实现
1. 在 campaign 里为每个有效 mutant 追加 `lineage.jsonl` 一行：`{mutant_sample_id, parent_entry, parent_sample_id, parent_generation, operator, target_identity, actual_identity, certified:{guard_unique, post_unique, l1}, observation:{agree, bucket, mismatch_signature}, feedback:{arm, new_signal, signal_kind}, admitted: bool, admitted_reason: "new_perf_signature"|"new_model_coverage"|"new_mismatch"|null, new_entry_index: Option<usize>}`。`parent_generation` 用 entry 的代数（初始 corpus=0，由 admitted entry 产生的 mutant 对应 entry 代数=父代数+1；在 `Entry` 加字段，序列化兼容旧缓存缺省 0）。
2. 基础设施失败（超时、缺完整观察）：写一行 `{"infrastructure_failure":...}` 到同一文件，**不占有效 mutant 预算、不产生反馈、不入 corpus**（核对现有逻辑已如此，补记录和断言）。
3. B0 对照：B0 臂 `admitted` 恒为 false、corpus 增量 0；在测试里断言。
4. 新增只读入口 `ablation-case lineage <run-dir>`（沿用现有 `ablation-case` 子命令风格，不启动 emu）：读 `lineage.jsonl` 并输出汇总 JSON：各代 mutant 数、admitted 数、"以本轮新增 entry 为父"的 mutant 数、最长祖先链（`mutant → parent → ... → 初始 corpus entry`），并列出至少一条完整链 `new feedback → admitted → selected as parent → child certified & observed`；若不存在，输出 `witness_found=false` 及原因。
5. 一个有真实邻类的 B fixture：单测用最小人工 `Sample`/类目录 fixture，验证 B 形态的 mutant 命中目标邻类并写出 `operator=B`、`actual_identity==target_identity` 的 lineage 行（若现有测试设施不便构造完整求解，只用 `neighbors()`+记录构造层的纯函数测试，并在 result 里写明没有端到端覆盖）。

## 不变量与禁止
- 不改选父、打分、反馈判定逻辑本身（只记录）；不改 `certified.jsonl` 现有字段（只新增）；默认行为不变。不用环境变量。不为"核对"算哈希。

## 测试（`cargo test --release --lib fuzz::ablation`；构建环境按 `exp/fuzz-loop/raw/initobs/code-done.md`，target 目录 `../target-fuzz-witness-20261119`）
覆盖：lineage 行字段完整；admitted 与 corpus 变化一一对应；二代父标记与代数；基础设施失败不入预算；B0 恒不入；`ablation-case lineage` 在 fixture 目录上找到完整链，在无链目录上 `witness_found=false`；对已有归档 `exp/fuzz-loop/raw/scheduler/fetched/` 里 STORE/T 的 `certified.jsonl` 做兼容性读取，确认能还原 `3474 → 3565`（若旧归档缺 lineage，则从 `certified.jsonl` 的 `parent_sample_id` 推链，写明这是回填而非新记录）。本机只做构建与单测，不跑 emu。不要过度测试。

## 交付
未提交改动 + `exp/pagetable-loop/result-block4.md`（结论先行：做了什么、lineage 字段说明、测试结果、`3474→3565` 回填结果、未验证项）。
