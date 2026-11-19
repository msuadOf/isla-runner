# 语义签收：终态保存共享合并历史（perf/nosmt-memory-20261118@6ff879d5）

## 目标
该提交把终态保存时的 `region_merge_records().to_vec()` 复制改成共享历史（result.md「无 SMT 内存归因（长测）」）。它是语义保持的内存表示优化，合并前需 judge 语义签收：PMP=2 两输入 judge 与已签收结果逐字段一致。

## 做法（只跑实验，不改源码）
- 受测：`.worktree/isla-nosmt-mem-20261118`，HEAD `6ff879d5`（已提交）；release 构建沿用该树独立 target（`target-nosmt-mem`，RUST_MIN_STACK=67108864、官方 Z3 5.4.0）。若 target 里的二进制不是 6ff879d5 构建，先重建。
- 任务写法完全沿用 raw/owed-verify-20261118/（本机任务与 scheduler.conf/batch.json 写法）：PMP=2、两份 r4 输入、defer/lazy/witness、**不开 no_smt**（签收默认语义路径）、T32、逐路径 30 秒、程序 900 秒、scheduler 外限 1000 秒、本机 `public-Super-Server`，scope 96 GiB；judge 默认分批恢复。
- 比对对象：raw/owed-verify-20261118 的本机结果（isarch@fe2c9e08）：sample0 未接纳、sample1 唯一接纳、guard_unique/post_unique、148 前态/147 后态寄存器、内存、终态、result、ret_val、isa_state 逐字段一致（语义，不是哈希；guard 记录全局编号不稳定，按顺序对齐比赋值；同口径复用其 analyse.py）。另做一次路径缓存读回（`--path-cache-write` 后读回，沿用现有缓存读回回归或同口径）确认缓存 DTO 往返后记录数不变——只做有限检查，不过度测试。
- 结论只写有限语义签收范围（窗口内探索、partial 不等于全域）。

## 规则
- 只读：不改源码/配置/模型，不提交 git；实验走 scheduler，不指定 preston，本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T。
- 报告追加到 iter/result.md 新章节「共享终态保存历史语义签收」，原始数据放 raw/nosmt-mem-signoff-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展、RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。
