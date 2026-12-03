# 简报：跑通 Rust fuzz loop 并拿到时间预算数据（fuzzrun116，gpt-5.6-terra high，2026-12-04）

## 目标

让现行 Rust `isarch fuzz`（campaign 模式 + Rust difftest 后端，本机 emu）在 /data2 新工作区端到端跑通，先 4 个 mutant 冒烟，再跑约 30 分钟，给出分阶段耗时、吞吐、判定分布和发现的问题。长档（2–3 小时）由 Claude 看完数据后决定，本任务不跑。

## 工作树与规则

- `/data2/baiyifan/workplace/isla-runner/.worktree/isla-fuzzrun116-20261204`，分支 `test/fuzzrun116-20261204`（基于当前 isarch）。公共规则 `agents/path_merge_calibration_20261128/brief-common-20261202.md`（构建与 TMPDIR 放工作树、不用 /tmp、不用 here-document、不 rebase 不合并、32 GiB 上限；吃内存的 isarch 运行交共享 scheduler `scheduler/runtime/shared-20261203`，节点钉 `public-Super-Server`，每次提交写明程序限时和外限）。
- 本机负载当前约 100/128（其他任务在跑）。短档 emu 并发先取 4（每个 emu 约 4 线程）。不占满机器。
- 只在 Rust isarch 路径上做；仓库里的 Python worker／`tools/fuzz/*.py` 是历史备份，不用、不扩展（读来对照可以）。

## 已知事实（先核对，不要重新踩）

- 迁移到 /data2 后没有香山 emu 与 NEMU 库。只读来源在旧目录：
  - 修复版 emu 候选 `/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/emu-baseline-bundle-3f20ac89e-20261112/`；
  - 未修复版（可复现 R-XS-001，做阳性对照）`.../difftest-xiangshan/emu-built-a-511ca530d-clang-unpatched-20261112/emu`；
  - NEMU 库 `.../difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so`。
  先查各目录 README／来源记录确认版本，需要的文件复制到本工作树 `codex-out/assets/`（/data1 是机械盘）。
- `isla/src/isarch/fuzz/options.rs` 约 144–250 行把默认资产目录写死在 `/data1/.../.worktree/replay-p0/...`（经 `DIFFTEST_XIANGSHAN_DIR` 推出 `output/ecfg4b`），这些大概率不存在。用 CLI 的 `--difftest-profile/-lock/-files/-observer` 显式给路径；`files.json`、`profile.json`、lock 格式照 `difftest.rs`／`difftest/` 与 `agents/rust_testcase_20261112/` 的记录重建；observer 由 `difftest/nemu_observer.c` 编译。把这处写死默认记为问题，改法写进报告（本任务可以顺手改成不写死的默认值并加测试，单独提交）。
- 编译器 `/usr/bin/riscv64-unknown-elf-gcc`（没有 linux-gnu-gcc；linux-gnu 的 as/ld/objdump/nm 在）。
- fuzz 要读与当前二进制兼容的路径缓存（schema 9）。LOAD 近期完整缓存示例：`.worktree/isla-vmem-pmp108-20261203/codex-out/vmem108r2/candidate-final-repeat-final-long/LOAD/`（含 rv64d.ir、scenario.toml、cache/）。STORE 缺兼容缓存就记录，先只做 LOAD。
- **主要风险**：完整全符号 LOAD 的守卫类是天文数字（M 态单次访问子集已约 10^48），“class_cap=1 每类一个 entry”的初始 corpus 在完整 DAG 上导不出；且从完整缓存 `Solver::from_checkpoint` 重放曾超过 45 分钟无进展（见 `agents/dag_path_count_20261203/report.md`）。先量清楚：(1) 当前二进制对完整 LOAD 缓存做一次 judge（`--check-samples` 单样本，或 fuzz judge-only）要多久、RSS 多少（限时先 10 分钟，不够再 30 分钟）；(2) 以往 campaign（`agents/rust_testcase_20261112/campaign-20261112/`、`agents/fuzz_strategy_20261112/`）用的是什么受限前态与缓存、corpus 怎么导出。若完整缓存跑不动，就按以往受限前态在当前 isarch 上生成缓存和 corpus 让 loop 先跑通，并把完整 DAG 的阻塞写清楚。
- 另有已知问题：循环记录压缩会让按守卫类导出的 corpus 少类；参照样本可能缺 `mip`／`mtime`。

## 步骤

1. 构建 release isarch；跑 fuzz 相关单测确认基线。
2. 资产与缓存就绪后，`--fuzz-budget 4`、程序限时 2 分钟级冒烟，确认每例有 agree／diverge／超时结论。
3. 约 30 分钟档（`--fuzz-budget` 设大、程序限时 30 分钟、外限 40 分钟），修复版 emu。记录分阶段耗时：初始 corpus 导出／认证、变异与 judge、ELF 生成、emu 单例墙钟与 CPU、批次等待（慢样本拖批）、调度更新；吞吐（例/小时）；agree/diverge/超时/生成失败计数与 cause 分布；新 corpus entry 数。
4. 并发与批大小：在 30 分钟数据基础上用 5 分钟级短测比较 emu 并发 4 与 8（负载允许时），以及 `--fuzz-batch-size` 默认 256 与一个小值，说明批屏障对利用率的影响。
5. 时间允许且前面通过时，同配置用未修复版 emu 跑 10 分钟阳性对照，记录是否及何时首次检出 R-XS-001。

## 交付

`codex-out/result-fuzzrun116.md`：中文，先结论（能否跑通、吞吐、最大瓶颈、2–3 小时大约能跑多少例、下一步优化建议按收益排序），再命令（可复现）、数据表、问题清单、提交号。总时长上限 5 小时；单步 30 分钟无进展停下汇报；回合结束前确认自己的队列项都已终结。
