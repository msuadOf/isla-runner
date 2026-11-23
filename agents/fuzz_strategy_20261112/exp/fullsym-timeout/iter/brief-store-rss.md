# 简报：STORE 用新版本复测 + RSS 归因（堆采样与分配器实验）
背景：`result-fd-project.md`（有限域投影两轮优化，LOAD 长根推进变快，但 400/600 秒峰值 RSS 32.7/47.3 GiB 且随推进增长；2 小时整场旧版曾在 100 GiB 取消）。需要两件事，**按顺序串行提交 scheduler，不并行抢核**（本机 `public-Super-Server`，`-T 64`，daemon 已运行；另有 astra 的探针也会占节点，让 scheduler 排队，不要自己判断空闲）。
二进制：`/data1/baiyifan/workplace/isla-runner/isla/target/release/isarch`（主 isla 在 isarch 最新提交上构建，构建完成后开始；若文件不存在或比 `git -C isla log -1 --format=%ct` 旧，等待 `cargo build --release --bin isarch` 完成，不要自己改源码）。场景/IR/配置沿用 `.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600` 与 `load-600` 的 task/batch/scenario/run-diag.py，输出放 `.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/`；RSS 限额按需写入 `scheduler/runtime/daemon/run/resource-limits.json`（临时文件+rename 合并，STORE 64 GiB，LOAD 实验 96 GiB）。
## A. STORE 600 秒复测
同 `-T 64`、程序限时 600 秒、外限 720。对比 `result-ptwalk-probe.md` 里 STORE 600 秒基线（完成根 22、长根 4、已结束区域 20,590、RSS 13.98 GiB）：完成根数、长根数、各长根的 PMP 扫描次数（`loop_iteration_fold` 折叠记录推断）、已结束区域、RSS 峰值、`active`。
## B. RSS 归因（LOAD 600 秒，先小后大）
目标：说明 RSS 几十 GiB 里堆在哪。**不改 Isla 源码**（除非必须加诊断，则只改本 worktree 的诊断开关并说明）。依次尝试，每一步数据足够判断就提前停：
1. 在已有 `--memory-stats` 基础上，用外部采样在约 150、300、450、580 秒各记录一次 `/proc/<pid>/smaps_rollup`、`/proc/<pid>/status`（VmRSS/RssAnon/RssFile）、`/proc/<pid>/smaps` 里最大的若干映射、以及 `gdb -p <pid> -batch -ex 'call (void)malloc_stats()'` 或 `-ex 'call (int)malloc_info(0, stderr)'` 的输出（glibc 的 arena 数、各 arena 的 system/in-use 字节）。判断：RSS 里有多少是 glibc 多 arena 的碎片/未归还（in-use 远小于 system），有多少是真实存活对象。gdb 附加会暂停进程，采样稀疏。`ptrace_scope=1` 沿父进程授权已验证可用。
2. 若碎片/未归还占比大：同配置同 `-T 64` 600 秒再跑两次对照——(a) `MALLOC_ARENA_MAX=4`（仅作为实验用环境变量，通过 run-diag 包装器传入任务环境）；(b) 若机器上有 libjemalloc（`ldconfig -p | grep jemalloc` 或 `find / -name 'libjemalloc*'` 限 /usr /home/baiyifan），用 `LD_PRELOAD` 预载。比较 RSS 峰值、已结束区域、完成速率（别因分配器变化而假设同一时刻对应同一工作量，按已结束区域归一化）。不要把环境变量写成项目配置。
3. 若真实存活对象占大头：用 `jeprof`/`heaptrack`/`valgrind --tool=massif` 是否可用（`which heaptrack jeprof valgrind`）；不可用则不要装系统软件，改用 Isla 已有的 `memory_stats` 容量分账（帧/checkpoint/Solver 容器、事件缓冲）与存活区域数对账，给出缺口，并写明最小的诊断埋点方案（只写意见）。
## 交付
`result-store-rss.md`（本目录）：先结论（STORE 新旧对比数字；RSS 构成：碎片/未归还 vs 存活，分配器对照的 RSS 差异），再给表与证据行号。
## 规则
中文；不删文件；不算哈希；不留脱离进程（采样随任务退出，gdb 附加后必须 detach）；探针走 scheduler 本回合内等结果；不产生二级子代理；不要用 sudo 改系统设置；git 写操作由 Claude 做；30 分钟无进展停下写明卡点。
