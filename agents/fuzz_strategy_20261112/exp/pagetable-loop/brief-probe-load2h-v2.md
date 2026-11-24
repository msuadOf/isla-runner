# 探针：用 T1 的 2 小时 LOAD bincode 缓存做 export-corpus（2 分钟起步）

缓存：`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/cache/LOAD`（manifest.json、paths.bin、segments.bin）；同目录上一级有生成它的 `rv64d.ir`、`scenario-B-retry.toml`、`isarch`（Isla 33d18fcc）。缓存 partial：6 条正常终态路径、21 个片段，10 条路径因超时被丢；没做 `--check-samples`；只对这份 IR 与配置有效。读回命令示例见 `exp/fullsym-timeout/iter/result-load-2h-bincode.md` “第三次”一节（需 `LD_LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`，远端用官方 Z3 5.4）。**这个缓存只读，不要改、不要移动。**

目标：看这份缓存能不能被 `fuzz/main` 的二进制读回并导出 corpus，以及 `domain_witness` 的计数。**用 `fuzz/main` 的 isarch（构建在 `.worktree/target-fuzz-witness-20261119/release/isarch`，没有就在 `.worktree/fuzz-feat-witness-20261119` 里 `cargo build --release --bin isarch -j 12`）读 T1 的缓存**，IR 和场景用缓存同目录的 `rv64d.ir` 与 `scenario-B-retry.toml`（不要用 ablation 冻结 IR，二者不一致会读不通）。因为 `fuzz/main` 的 Isla 基版可能与 33d18fcc 不同，先看读回能否成功；若缓存版本不兼容，记录报错原文即止，不去改缓存、不改代码。

步骤（时限由小到大）：
1. 远端经 scheduler 放 public-4090server（显式 nodes，不放 preston，不在本机跑；本机只做构建）。先 120 秒程序限时/150 秒外限，-T 32，`export-corpus`，`class_cap=1`，`path_cap` 不限（缓存只有 6 条路径），抽样 JSON 沿用 `exp/pagetable-loop/raw/merged-run/` 里 LOAD 的 `export` 配置，但改成指向这份缓存、IR、场景；`domain_witness=true`，输入域沿用 merged-run 的迁移版（半开区间、8 字节整槽）。同时跑一次 `domain_witness=false` 作对照（同样 120 秒），看原本能导出多少类。
2. 若 120 秒超时但有进展，放宽到 5、10 分钟；仍不行写明卡点。数据够判断就提前结束。
3. 取回 `export-complete.json`、`sampling-summary.json`，汇总：读回是否成功、路径数/守卫类数（`classes_total`）、`original_ok/replaced/empty_in_domain/budget_exhausted`、corpus entry 数、耗时；与 merged-run 的 LOAD（64 类抽样 → 6 个 corpus entry）对照，说明新缓存给出的守卫类有无现有缓存没有的。

约束：总时限 1 小时；只放 4090；不提交 Git；不起脱离进程；不轮询（后台等待）；daemon 若崩溃只记录 controller.log 末尾并按 `--continue-on-timeout --continue-on-error` 重启一次并写明，不改 scheduler 代码；不要删队列引用的文件。输出放 `exp/pagetable-loop/raw/probe-load2h/`。
交付：`exp/pagetable-loop/result-probe-load2h.md`，结论先行（能否读回、类数、替代见证计数、对比现有缓存、是否值得接进四臂实验），只陈述数据。

## 第二轮补充（2026-11-24，覆盖上文冲突处）
- 上一轮失败：旧 `fuzz/main` 不认 `senvcfg="symbolic"`。现已把 isarch 主线（含 33d18fcc）合入 `fuzz/main`（`b73f8539`），`.worktree/target-fuzz-witness-20261119/release/isarch` 已是新二进制，**直接用，不需重建**。
- 本机冒烟已证明缓存可读回：6 条路径、21 段，缓存读取 12.6 秒；导出在 90 秒内未跑完，所以需要远端跑完整导出。冒烟输出见 `raw/probe-load2h-smoke/`（只读参考）。
- 命令形态以 `raw/probe-load2h/task-domain-witness.json` 为模板，改动：①不要 `--symbolic-scalar-resolver`；②`enumeration.toml` 表头必须是 `[execution_limits.path_merge.enumeration]`（旧 `merge_enumeration` 已被删，报错）——用 `raw/probe-load2h-smoke/enumeration.toml`；③`--fuzz-output`、`--fuzz-inputs` 用 `@/` 占位照旧即可（若报“必须是绝对路径”，参照 task 模板里的写法排查）；④新任务 id 加 `-v2`；⑤时限仍从 120/150 秒起，超时则 5、10、20 分钟逐级放宽，总时限 1 小时。
- 结果写入新文件 `result-probe-load2h-v2.md`，原始数据放 `raw/probe-load2h-v2/`；不改旧 result 文件。
