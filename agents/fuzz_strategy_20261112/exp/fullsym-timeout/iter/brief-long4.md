# 简报：最新 isarch 上 LOAD 的两小时长跑：带 SMT 与不带 SMT 同时各一条

## 目标
用户要求：只跑 **LOAD**（不跑 STORE），2 小时预算，**同时跑两条**：A=带 SMT，B=不带 SMT（`no_smt`）。要看新头（含范围义务缺省开、错误叶 head 共享与分批、枚举计数修复、路径超时记账诊断）下两种形态各自的进展、问题和差异，以及 DAG 能否完整生成。**重点是暴露问题**：任何 panic、`smt_error`、退出码 66、OOM、停滞都如实记录，不规避、不改配置让它“跑完”。

## 配置
1. 工作树 `.worktree/isla-long4-20261121`（分支 `perf/long4-20261121`，只放脚本与记录，不改源码），基于 isla 当前 `isarch` 头（先 `git -C isla rev-parse isarch` 记录）；release 构建，`--features smt-thread-interrupt`，官方 Z3 5.4（`ldd` 核对 `libz3.so.5.4`）。
2. IR：沿用 smt-long3 的还原版 IR（`.worktree/isla-smt-long3-20261121/artifacts/rv64d.ir`，SHA-256 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，复制一份到本工作树的 artifacts）。
3. 配置 A（带 SMT）：沿用 smt-long3 的 `scenario.toml` 与 `argv`（`.worktree/isla-smt-long3-20261121/artifacts/{scenario.toml,load/argv.txt}`），其余缺省；**新增的缺省（defer_range_proofs、defer_ctor_checks、arm_error_batch_size=64）不要关闭**，也不要显式开启已是缺省的项以外的开关；记录 effective config。配置 B（不带 SMT）：沿用 `.worktree/isla-nosmt-long3-20261119/artifacts/scenario.toml` 的开启方式（`[execution_limits.solver] no_smt=true`），除 SMT 开关外与 A 同口径（全符号前态、PMP 64/可写 32、两类模型异常和 match failure 过滤、有限域枚举、路径合并等）；若 B 因 IR/版本差异无法照搬，以 A 的 TOML 仅加 `no_smt=true` 为准并说明。两条均 `-T 32`，逐路径 `--timeout 1200s`，程序限时 7200 秒、外限 7800 秒；Z3 超时语义沿用现行（路径 dead + 退出码 66）。
4. 两条**同时**启动（本机，各 `-T 32`，不用 flock，不用 scheduler）。记录每个采样点主机 load1、可用内存。可用内存 <16 GiB 时先停下该进程并记录，不要拖垮共享负载。
5. 每 15 分钟记录到 `artifacts/progress.tsv`（A、B 各一份）：墙钟、RSS（匿名/文件）、区域根成功、在途区域、排队任务、已检查/未认证正常终态数、错误叶数、拒绝分布（标签与前 10 站点）、逐路径到限数及站点；A 另记 SMT 指标（check 次数、累计 Z3 秒、p50/p95/最大、超时数、枚举/候选重试查询、`smt_error` 分类、Z3 分配估计、存活 context）；开启路径超时记账诊断（默认关闭，TOML 或 CLI 开关名见 `perf/timeout-account-20261121` 的说明），到限路径给出 SMT/非求解占比。
6. 若某条提前正常结束（生成完整 DAG）：记录墙钟、终态数、manifest、`complete`，做 `--check-samples`/judge 抽样确认有效；另一条继续跑完。异常提前退出：保留日志与退出码，不重跑掩盖，先分析原因，必要时 120 秒小窗口复现定位。

## 结果
写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节"LOAD 两小时长跑：带 SMT 与不带 SMT（新头）"：先结论（各自是否完成、终态数、错误/panic/超时、RSS）；与 smt-long3 LOAD 同时刻对比（正常终态、队列、RSS、NA4 与 PMP/PMA 分派的 Z3 秒、逐路径到限数与站点）；A 与 B 的同时刻对比；问题清单（按严重度，日志位置、频次、因果推断，指向 `merge-principle-audit.md` 或新缺口）；新头各改动的效果（`core/regs.sail:280:24` 回退是否为 0、错误叶 head 堆量、枚举计数是否不再回绕、到限路径 SMT 占比）。

## 规矩
中文；本机运行；git 只在该工作树分支；不留脱离会话的进程（长跑在本回合内等到结束，每 15 分钟轮询进度文件一次，不要更密）；别碰其他任务的进程和文件；单次 30 分钟无进展且 RSS 无增长则停下写报告。汇报先结论后例子。
