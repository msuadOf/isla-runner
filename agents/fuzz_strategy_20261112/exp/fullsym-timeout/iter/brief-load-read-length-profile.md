# 简报：LOAD 长根后段（RAM 读长有限域）的 CPU 采样

背景：2 小时 LOAD（`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/`，结论见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-vmem-read-roots-analysis.md`）里，`vmem_read_addr@149` 的五个根各耗约 5100 秒；根内原生 Z3 分支查询与错误叶认证为 0 秒，约 2800 秒花在 `checked_mem_read@13` 下的 `sail_mem_read@78` 前后（RAM 读长有限域：65 个上界候选、36 个越界、暂留 4 个），之后超过逐路径 3600 秒预算。缺的是这 2800 秒里有限域投影、定义链处理、嵌套汇合、原生 Z3 各占多少。要拿到带调用栈的 CPU 采样。

目标：重现该阶段并采样，得出时间在哪些函数里。不改源码。

做法：
1. 复制 `.worktree/isla-load2h-20261124/artifacts/load2h-defchain/` 的 `isarch`（Isla `33d18fcc`）、`rv64d.ir`、`scenario-B-retry.toml`、`argv.json`、`run-load.py`、`task.json`、`batch.json` 到 `.worktree/isla-load2h-20261124/artifacts/load-profile/`。程序限时 3300 秒，外限 3400 秒，`-T 64`，磁盘上限 60 GB；不要缓存写出（去掉 `--path-cache-write` 与 `--path-cache-only` 的缓存部分不行就保留，别的开关不动）。
2. 采样方法照抄 `.worktree/isla-load2h-20261124/artifacts/store600/` 里 `perf-*` 与 `perf-summary.json` 的做法（看那里的 `run-store.py`、`collect-results.py`）。采样窗口：2300–2400、2600–2700、2900–3000、3200–3300 秒（以 isarch 进程启动起算），每窗 60 秒；窗口位置依据：这些根大约在启动后 620–730 秒入场，进入读长阶段约在逐路径累计 2863 秒之后。若日志显示根已提前或延后进入该阶段，按 `merge_inflight` 位置更新调整窗口并记下。
3. scheduler 提交，节点优先 `public-4090server`，其次 `public-Super-Server`，不用 preston；若两台被 P-F/P-G 对照占用，让 scheduler 排队，不抢占。本回合内等到结果再结束，不留脱离进程。
4. 汇总（先结论后表）：每个窗口的样本数；按函数聚合的占比，至少回答：`project_finite_definition`（含迭代版）、有限域投影/切片、`translate_exp`、`Z3_simplify`、原生 `Z3_solver_check*`、嵌套汇合 `finish_arrivals`、`resolve_scalar`、内存读长 `sail_mem_read` 一带各占多少；有没有单个函数占 >30%；窗口间占比变化。采样不到的地方写明。

规则：中文；不编辑 STATUS.md；不 git 提交；不删 scheduler 队列引用的文件；输出放 /data1；单步 30 分钟无进展停下并报告。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-read-length-profile.md`。
