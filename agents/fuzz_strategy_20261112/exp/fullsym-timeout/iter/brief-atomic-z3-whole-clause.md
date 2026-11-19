# 用"atomic getter"版 Z3 重跑整条 clause：进程级 Z3 内存统计锁争用是否就是主因之一

## 目标（围绕它）
前态全符号下 LOAD/STORE ≤2h 产出完整 DAG。PMA 查询进程内外差距诊断（result.md「PMA 查询原进程与离线差距」）定位到：**官方 Z3 5.4.0 的进程级内存统计锁（`memory::get_allocation_size` 等）被 32 个线程的独立 Context 争用**——单进程 32 线程时 n0 查询 96/96 次到 30 秒仍 Unknown，换成既有 atomic getter 候选库后 0.803/0.535 秒（160/160 SAT）；原进程补采 59 份慢 PMA 查询累计线程 CPU 的 83.2% 在内核态，010 的采样 86.3% 栈经过该 getter。**近期所有全符号整条运行（whole-clause、64GiB、无 SMT 等）都用的是官方未打补丁的 `libz3.so.5.4`（d6c9b4fbb），即带着这个争用。** 要回答：整条 clause 换成 atomic Z3 库后，PMA 范围查询耗时、终态吞吐、64 轮提交与内存是否明显改善——这决定是否把 atomic Z3 作为全符号运行的标准库。

## 受测对象
- 程序：用 isarch 主线现行代码（`isla@caa1b084`）新构建 release：工作树 `.worktree/isla-isarch-bench-20261118`（detached，无修改，已建好）。构建方式沿用此前做法（`RUST_MIN_STACK=67108864`、独立 `CARGO_TARGET_DIR`、官方 Z3 库路径同前；Z3 头/链接用官方库编译即可，运行时用 LD_LIBRARY_PATH 或输入布局替换成 atomic 库，ABI 须一致，先核对）。
- 两个 Z3 库：官方 `libz3.so.5.4`（d6c9b4fbb，仓库既有路径见上轮任务 JSON）与 atomic getter 候选库（上轮 `raw/pma-inprocess-gap-20261117/*-atomic-task.json` 的 `inputs` 里 `lib/libz3.so.5.4` 的来源；原路径以任务 JSON/`source.json` 为准，核对其来源提交与补丁内容——**只读，不重编、不改系统安装**；若找不到来源/补丁说明，写进报告并停下，不自行构造补丁）。
- 配置：完整 IR `exp/cache/inputs/rv64d.ir`、`raw/merge-iterate-20261116/inputs/current.toml`；区域选项用 TOML/flag（isarch 现行）：`[execution_limits.region_options] defer_exit_check=true、lazy_z3_scope=true、witness_eval=true`（与上轮 whole-clause 冻结配置等价；对照两个环境变量→TOML 名称见 result.md「分段去重线环境变量改配置」表）；`--memory-stats`、`--merge-diagnostics summary`、慢查询导出可选（`--slow-query-dump-dir` 等，阈值 20s、上限 5）；T32。

## 实验（走 scheduler；每个条件只跑一次）
节点：**4090**（`nodes:["public-4090server"]`；物理内存 62.46 GiB；本轮 RSS 预计远低于 62 GiB，若 RSS 触及 50 GiB 先取消，不要撑到 OOM）。同二进制、同配置，只换 Z3 库：
1. LOAD：官方库 vs atomic 库，**程序 120 秒、包装 130 秒、scheduler 外限 4 分钟**起步；
2. STORE：同上；
3. 若 atomic 侧明显更好且数据不够判断，再升 5 分钟（程序 300 秒，包装 310，外限 7 分钟）。
记录：PMP 64 轮提交次数与时间、`range_subset:22`/`matching_pma_bits_range:112` 已返回查询次数/中位/最大/线程 CPU 内核态占比、终态数/分钟、已结束根区域分布、RSS 曲线与斜率、是否出现完整结束的根尝试。两侧外部负载不同，写明本机/4090 当时的其它任务，不据一次样本算稳定加速比。

## 规则
- 只读运行：不改源码、配置、模型，不提交 git，不 push，不动共享 Z3 安装；只新建/追加报告与原始数据。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限；共享 daemon 必须带 `--continue-on-timeout --continue-on-error`。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「atomic Z3 整条 clause 对照」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/atomic-z3-whole-clause-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：atomic 库来源/补丁说明查不到、ABI 不一致、RSS ≥50 GiB、节点失联、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
