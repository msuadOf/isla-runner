# 简报：LOAD 关 SMT（`--no-smt`）对照实验——长根的瓶颈是 Z3 求解还是表达式改写

## 用户假设
符号执行器本身有问题：把 SMT 关掉直接跑，这种负载也应该能跑，不会因 Z3 超时；只在关键节点或结尾用 Z3 过滤 UNSAT 路径即可。

## 我方已有证据（需用实验验证或证伪）
- LOAD 长根 `vmem_read_addr@149` 里原生 Z3 `check` 为 0 次；libz3 占 78–84%，主要是 `Z3_simplify`、`Z3_substitute`（调用方 `Rewrites::narrow`、`excludes_branch_candidate`、`Rewrites::simplified`、`AnchorProjection::project_assertion`、`structural_bool`），即 Z3 的 AST 改写，不是求解。
- 既有无 SMT 模式（`isla/specs/isarch-cli.md` 约 520–538 行）只关真实 check，仍用 Z3 AST 构造和化简；产物标 uncertified，partial。

## 实验（本机 `public-Super-Server`，`-T 64`，只读源码、不改代码）
工作树：`git -C isla worktree add ../.worktree/isla-nosmt-probe-20261124 -b perf/nosmt-probe-20261124 isarch`，用当前 `isarch` release 构建；命令、冻结 IR、`scenario-B-retry.toml` 沿用 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py` 的“关闭”组（P-G 关）。

四场，各 **600 秒**（外限 620 秒），顺序执行、同一 `-T 64`，每场记录前后 `uptime`：
1. 基线：默认 SMT。
2. `--no-smt`（全关，产物目录用新目录，`--path-cache-only --path-cache-write <新目录>`）。
3. `--no-smt --no-smt-keep-bool-proofs`。
4. 默认 SMT 加 `perf record -g`（`-F 99`，采样 60 秒窗口即可，取 300–360 秒）；若 `perf` 不可用则用现有每 10 分钟栈采样方式，并在报告说明。

每场报告：已结束根数／成功根数、`translateDataAddr@6` 与 `vmem_read_addr@149` 是否到达及到达时刻、真实 Z3 check 次数（`--memory-stats` 的 `no_smt_summary` 与默认场的 check 计数）、CPU 秒、峰值 RSS、候选总数（注意无 SMT 候选未认证，不能当覆盖）、libz3 占 CPU 的比例与其中 `Z3_simplify`／`Z3_substitute` 占比（从第 4 场与另两场各取同一窗口采样对比）。若 `--no-smt` 的 600 秒内长根推进速度明显更快，再放宽到 1800 秒复一次基线与 `--no-smt`。

## 判读（写进报告结论）
- 若关 SMT 后长根没有明显更快、libz3 仍占大头：说明瓶颈是 AST 改写而不是求解，关 SMT 不是出路；给出改写占比的数据。
- 若明显更快：给出加速倍数，并评估“结尾再认证、过滤 UNSAT 路径”的可行性（无 SMT 路径是否含大量不可达路径、认证成本估计）。不要在本任务里实现认证。

## 规矩
中文、先结论后例子；不改源码；不 git 提交，不改 STATUS.md；探索限制一律不限；输出放 /data1；Codex 不留脱离进程，每场前台跑完（600 秒级）；30 分钟无进展停下写报告。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nosmt-load-probe.md`。
