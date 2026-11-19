# 同一条 PMA 查询：原进程里 34 秒，干净进程里 0.48 秒——差在哪里？

## 目标（围绕它）
前态全符号下 LOAD/STORE ≤2h 产出完整 DAG。上一轮「PMA 范围查询重放」（result.md，报告开头）结论：
- PMP 开启的 PMA 查询：完整离线 check 约 10–13 秒，CPU 采样 84–86% 在搜索；删掉 65 条 PMP 来源断言后降到 0.013 秒；按变量连通分量切片只快约 2 倍。
- **PMP=0 的同位置查询（n0 STORE query-010/019）：原进程里 34.054/10.838 秒，导出后在干净进程里只要 0.48/0.27 秒**（约 70 倍差距）。导出的完整公式（59/56 条前缀断言、共享 DAG 约 1500 节点）本身并不难。**原进程与离线的差额尚未归因。**
要回答：这 70 倍从哪来（进程内状态？32 线程争用？内存压力？solver 增量状态？），能否通用地消除。若能消除，PMP=0 时这类查询基本不是问题，PMP 开启时也可能同比下降。

## 工作树
继续使用 `.worktree/isla-pma-query-20261117`（分支 `fix/fullsym-pma-query-20261117`，已提交 ef1fc4e1，含慢查询导出）。在同一分支上追加诊断，不要另开分支。

## 步骤
1. **只读**：读上一轮报告与原始数据（`raw/pma-query-20261117/`，47 份导出的 `queries/`、`offline-*.json`、`inventory/`）。核对：原进程里这两次 check 用的是主 solver 还是独立 solver？独立 solver 与主 solver 是否共享同一个 Z3 `Context`、是否复用了该 Context 里的内部化/lemma 缓存、是否带有此前增量检查留下的状态（Isla 以前发现"原区域 solver 增量/搜索状态是主要放大器"，见 result.md 2026-11-17 全符号合并话题）。导出里已有 solver/Context 地址与线程，用它们回答。
2. **加诊断（默认关闭，flag/TOML，不用环境变量）**：在慢查询导出记录里增加 **该 check 的线程 CPU 时间**（`clock_gettime(CLOCK_THREAD_CPUTIME_ID)` 前后）、线程被抢占/上下文切换次数（getrusage RUSAGE_THREAD 的 ru_nvcsw/ru_nivcsw、ru_majflt/ru_minflt）、该 check 前后进程 RSS。判据：墙钟≫线程 CPU 时间 = 在等（锁/内存回收/调度）；墙钟≈CPU 时间但仍远大于离线 = 真在算，差异来自 solver 状态。TDD：先写失败测试；`cargo fmt`；区域 116 项、去重/义务 14 项不退化。
3. **离线并发重放**（只重放已导出的 SMT-LIB，Python ctypes 调用同一官方 Z3 d6c9b4fbb/5.4.0，沿用上轮脚本；走 scheduler，不重跑 isarch）。对 n0 STORE 的 query-010、019 与 1–2 份 PMP 开启代表：
   a. 单进程单线程（基线 0.48 秒量级）；
   b. N=8/16/32 个独立进程同时各解同一公式（看机器级内存带宽/调度争用）；
   c. **单进程内 32 个线程，每线程各自 Z3 Context 同时解**（贴近 Isla 的结构）；再对照 32 线程**共享同一 Context**（若能做）；
   d. 对 (c) 加外部内存压力（另起进程占住几十 GiB 并持续分配，模拟 RSS 50 GiB 的整机状态），看是否变慢；
   e. 在 (c) 上对照 `MALLOC_ARENA_MAX=1/默认`、tcmalloc/jemalloc（若系统已安装；这些是 glibc/分配器的诊断环境变量，仅用于本诊断实验，不进 Isla 配置）。
   f. 把原进程里"之前已有的增量断言/lemma 状态"重现：同一 solver 里先按原顺序 push 原前缀（用导出的逐条断言），再 check，对照"一次性新建 solver 加全部断言"。
   每组至少 5 次取中位，记录墙钟与线程 CPU 时间；预算：每组 30 秒起步，不够 1–2 分钟。
4. **若定位到原因**（例如：独立 solver 复用了带增量状态的 Context、或 32 线程争用分配器/锁、或内存压力下回收风暴），给出通用修正方向（Isla 代码不含 RISC-V/模型名/函数名/位置特判）并**小实验验证一个最小修正**（在本工作树默认关闭、flag/TOML 开启；例如 check 前用 fresh solver/清空 lemma/换分配器），在整条 clause 配置下 LOAD 3 分钟对照：同二进制开/关，看 `range_subset` 等位置的已返回查询耗时与 RSS。节点：本机 `public-Super-Server`（64 GiB scope 写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`）或 4090，由 scheduler 调度，不指定 preston。
5. **结论**：70 倍的原因归类及占比；哪些修正有效；若无效，列已排除项。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树；Isla 代码通用、不写 fallback、不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限；实验只在一台机器跑一次。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「PMA 查询原进程与离线差距」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/pma-inprocess-gap-20261117/；中文，先结论后证据，写清未验证项。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。术语：fuzzing 语境写 corpus / corpus entry。
