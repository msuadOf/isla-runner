# 合并后 fuzz loop 首轮：共同输入域 + 同类替代见证 + lineage

代码：分支 `fuzz/main`（2f63d914），已在工作树 `.worktree/fuzz-feat-witness-20261119` 检出（内容等于 fuzz/main）；构建环境见 `exp/fuzz-loop/raw/initobs/code-done.md`，target 目录 `../target-fuzz-witness-20261119`。先读 `exp/pagetable-loop/result-block2.md`、`result-block4.md`、`exp/fuzz-loop/raw/initobs/` 的任务模板（prepare 与单臂任务）和 `exp/fuzz-loop/result-initobs-long.md` 当对照。

## 目标
回答两个问题：
1. 开启 `domain_witness` 后，被共同输入域（整槽 8 字节、允许区间与保留区取自冻结平台 `exp/ablation/raw/v3/frozen-assets/platform.json` 和冻结输入域 `raw/v3/input-domain.json` 迁移到半开 `allowed_ranges`/`reserved_ranges`）过滤掉的守卫类救回多少：LOAD、STORE 各自的 `original_ok / replaced / empty_in_domain / budget_exhausted / classes_total`，以及耗时。
2. 在这批 corpus 上跑 B0/B1/B2/T 四臂，`ablation-case lineage` 能否找到完整链（新反馈 → 入 corpus → 被选作父 → 子输入认证并观察），各代 mutant 数与最长祖先链。

## 步骤（时限由小到大，数据够判断就提前结束）
1. 本机只做构建（`cargo build --release --bin isarch --bin ablation-case -j 12`）与小检查；**所有实验和 emu 只经 scheduler 放到 public-4090server 与 preston（显式 nodes），不在本机跑**。本机跑不到的检查就放远端。daemon 已在运行（`python3 scheduler/scripts/sched_ctl.py status` 查看）；若它崩溃，只记录 controller.log 末尾，用 `--continue-on-timeout --continue-on-error` 重启一次并写明，不要改 scheduler 代码。
2. 迁移输入域配置：把冻结输入域的 `memory_ranges`（闭区间）改成 `allowed_ranges`（上界加一的半开区间），加 `check_whole_slot=true`、`slot_width=8`，`reserved_ranges` 取平台里的保留区；写成新文件放 `raw/merged-run/`，不要改冻结原文件。
3. 小验证（远端，程序限时 120 秒/外限 150 秒，-T 32）：LOAD 与 STORE 各做一次 `export-corpus`，`domain_witness=true`、`domain_witness_attempts` 默认，抽样参数沿用 initobs 的 64 类设置；取回 `export-complete.json`/`sampling-summary.json` 看各计数；若超时则放宽到 5、10 分钟再试，仍不行记录卡在哪里。
4. 对导出的 corpus 做一次初始观察准备（`prepare_only`，同 initobs 的做法，LOAD→4090，STORE→preston，限时按 initobs 记录的 600/300 秒量级加余量），随后 B0/B1/B2/T 四臂单臂复用缓存，随机初值 314159，每臂程序限时 1200 秒、外限 1260 秒，-T 32；输出目录独立。
5. 取回数据（`manage_data.py fetch`，目的路径必须是新路径），对每个单臂跑 `ablation-case lineage <run-dir>`，汇总：有效 mutant 数、尝试数、留出签名数、corpus 新增、是否被限时截断、独立新分歧数（旧平台噪声口径单列：`isla_cause∈{5,7} 且 xs_cause=0`）、lineage 的 `witness_found` 与最长链。

## 约束
总时限 3 小时，超出就砍后面的步骤并写明；只放 4090 和 preston；不提交 Git、不合并；不起脱离进程；不删队列引用的文件；不轮询（后台等待）；输出放 `exp/pagetable-loop/raw/merged-run/`。
## 交付
`exp/pagetable-loop/result-merged-run.md`，结论先行：问题 1 的计数与耗时表，问题 2 的表和链示例（引用具体 mutant 编号），与 initobs 对照的差异，未完成项和异常（如 -r2 重跑）；只陈述数据，不对单个初值下反馈优劣结论。并在 `exp/pagetable-loop/status.md` 写一段摘要（没有则新建）。
