# T3 testcase 生成与差分执行迁到 Rust：状态摘要

2026-11-29：随机填值已移植到私有分支 `perf/randfill-port-20261128@d094a531`，沿用 `--witness-randomization`。Sv39 STORE 的随机样本 1/1 通过 judge，定向单测、fuzz 回归和 release 构建通过，待主线审查。 [拆分与移植报告](result-randfill-split.md)

2026-11-28：原候选已保存，移植分支 `feat/rust-testcase-port-20261128@3d40c6e6` 通过 47 项定向测试与 release 构建。本机和 4090 各 5 份与原结果一致。实测基点为 `9b21fb84`，与主线 `77c628e2` 合并预演无冲突。 [审查及移植报告](report-review-port.md)

## 2026-11-12 的历史记录

2026-11-12：用户决定把"样本 → 汇编 → 编译 → 跑 emu → 三方判定"整条链从 Python worker 迁到 Rust isarch；方案见 [plan.md](plan.md)；只做了调研，没有改实现，没有提交。

- 已查清：现在 Rust 经 `difftest.rs` 拉起 `paging_worker.py`，值通过 `certified.jsonl`（`pre_registers.xN.bits` 为 64 位二进制串）传过去。
- 已查清：isla-testgen 不用模板文件，而是 Rust 逐行输出汇编加生成的链接脚本，内存和寄存器初值放数据段，不用 `li`/`sd`。
- 未做：步骤 0（emu 能否从 ELF 数据段装载样本地址）及其后全部步骤。

## 本地 XiangShan 更新（2026-11-12）

- 源码从 a13efc877 快进到上游 `kunminghu-v3` 的 511ca530d（137 个新提交），子模块已更新（`ready-to-run`/NEMU 动态库不变，仍为 4cf9983；新增 `OpenIOMMU`）。
- 旧 emu 与 NEMU 动态库备份在 `difftest-xiangshan/emu-baseline-a13efc877-20261112/`（本地数据，不入 Git）。
- 新 emu（MinimalConfig，EMU_THREADS=4）构建成功；构建过程的两处环境修正：① 旧 mill 缓存 `out/` 与新 `build.mill` 不匹配，已改名为 `xiangshan/out.stale-20261112`；② 新 `difftest/verilator.mk` 默认带 clang 专用选项 `-fno-slp-vectorize`，gcc 不认，命令行传 `OPT_FAST="-O3"` 覆盖。构建命令：`NOOP_HOME=$(pwd) make emu CONFIG=MinimalConfig EMU_THREADS=4 OPT_FAST="-O3" -j16`。日志 `difftest-xiangshan/work/xs-build-20261112-{,2-,3-}.log`。
- 冒烟：3 个 L1 GOOD 样本新旧 emu 均 GOOD TRAP（退休指令数略有差异，如 36→38，疑为新版复位代码）；3 个历史 R-XS-001 样本新旧 emu 均仍是 cause 7 对 15，即该问题在 511ca530d 上仍复现。样本数少，只作冒烟。
- 此前所有 emu 数据适用于 a13efc877，不自动适用于新版。

## 修复版 emu（2026-11-12）

- 主 XiangShan 目录为游离 HEAD 3f20ac89e（用户 fork `msuadOf/XiangShan` 的分支 `fix-tlb-pf-over-ppn-af`，PR #6903 对 511ca530d 的移植）；clang 构建 `EMU_THREADS=4`，emu 在 `difftest-xiangshan/xiangshan/build/emu`。
- 有 bug 的基线版 emu 备份：`difftest-xiangshan/emu-built-a-511ca530d-clang-unpatched-20261112/`；a13efc877 旧版备份：`emu-baseline-a13efc877-20261112/`。
- 验证（备份里 step7 样本，并发 4）：已知问题样本 12 个，修复版 12/12 GOOD TRAP，基线版 12/12 ABORT（cause 15/7 九个、13/5 三个）；正常样本 8 个新旧都是 GOOD。样本数少，作冒烟。
- 本地 `verilator.mk` 加了 `VERILATE_JOBS ?= 16`（补丁 `difftest-xiangshan/work/verilate-jobs.patch`），下次重建生效。

## 修复版大规模 campaign（2026-11-12）

四场景各 1000 mutant 已完成：前三项各 1000 agree，Sv48 STORE 998 agree、2 次远端超时；独立本机重放 2/2 agree。正式分歧、新分歧、R-XS-001 均为 0，完整认证 4000/4000。明确 U/S 的两组冒烟各 50/50，public-4090server 等价性 20/20，未跨机器重复验证。

详细计数、cause 分布、超时输入、节点分担、耗时及历史失败见 [报告](campaign-20261112/report.md)；十分钟进度见 [campaign-progress.md](campaign-progress.md)。原 LOAD 被接管而未重启，退出码未知如实保留。模型探索 partial 与早期短时五路偏差单列；不改迁移中的 L1/L2/L3。
