# 简报（Astra）：LOAD／STORE 入口——有无符号双胞胎合并与完备正交分片（Carbon 点子 6）

用户的话：“LH 和 LHU、LW 和 LWU 译码前就按有无符号拆开，重复算同一个读——这个有点意思，可以做实验。”请先用实验验证，再做。

## 依据（先核实）
[agy/carbon-ideas-2.md](../agy/carbon-ideas-2.md) Insight 7 与「点子 6」（第 91–104、240–266 行）：
- `isla/src/isarch/exec.rs:1913` 在调 `zexecute` 前先跑 `encoding_paths`（不开路径合并），把 LOAD 按 `(width, is_unsigned)` 拆成 7 个独立根任务（LB、LBU、LH、LHU、LW、LWU、LD）。Sail 的 `base_insts.sail:291-294`（冻结 IR `rv64d.ir:292280-292292`）：`match vmem_read(rs1, offset, width, ...) { Ok(v) => { X(rd) = extend_value(is_unsigned, v); ... } }`，`is_unsigned` 只在最后写回时用，整个 `vmem_read` 期间不碰。所以 LH/LHU、LW/LWU 把同一个 `vmem_read` 各算了两遍。长根现状：LH、LHU、LW、LWU、LD 五个，LB、LBU 约 225 秒完成。
- `LD`/`SD` 的非对齐访问会按 `split_misaligned` 循环最多 8 轮；`n`、`bytes`、跨页轮次都是符号量。Carbon 提议把输入域按互斥且完备的谓词切成正交分片（对齐、各 `ctz` 档的页内、跨页的 7 个具体页内偏移 `0xff9..0xfff`），每片内循环次数与位宽都是具体常数，并行跑。
- 你要先核实这些是不是对的：入口分组在哪里、`is_unsigned` 来自哪里（译码字段）、保持它为符号布尔时 `encoding_paths` 与后续导出（缓存、样本、testcase 生成）是否仍然正确与完整。

## 实验（先做，短测；本机 `-T 64`，不限核）
冻结 RV64D IR 与 `scenario-B-retry.toml`（命令参考 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`；为了短，可钉 `satp.MODE = Sv39`、`pmp` 条目缩小，缩小项逐条写明，不改变被测逻辑）。
1. LH 单独、LHU 单独、LH+LHU 以符号 `is_unsigned` 一个根：到第一轮读长、到根结束的墙钟与 CPU；判断符号 `is_unsigned` 时是否真共享（耗时接近 LH 单独，而不是两倍）；同样做 LW／LWU。
2. LD：按 Carbon 的 11 片分别跑（对齐；`vaddr[2:0]==0b100` 页内；`vaddr[1:0]==0b10` 页内；`vaddr[0]==1` 页内；跨页每个具体偏移），记录每片耗时，对比整根；至少验证对齐片与某一跨页片、以及一个非对齐页内片的耗时数量级。
3. 同样检查 SD／STORE 一侧是否适用。

## 实现（实验有数量级收益才做）
- 入口层：符号 `is_unsigned` 合并双胞胎；分片（正交完备并集，必须证明并集等于原域，用 SMT 独立核对 `OR(各片) ⟺ 原域` 与片间互斥）；调度用现有 `SolveBatch`；`exec.rs:1540` 附近有 `assert!(!samples.path_cache.enabled() || batches.len() == 1)`：改成各分片独立子段并入同一 manifest（要读 `path_cache.rs` 与 `publish.rs` 的格式，保持缓存版本与读回器兼容；若必须变格式，停下写报告待我决定）。
- 不改变外部契约（样本、testcase、缓存读回、`--check-samples`）：每个分片的导出样本必须仍然是合法完整的 Sample。样本数、clause 覆盖不能少；与改前对比 corpus 导出的守卫类集合（`class_cap=1` 的代表）一致或更完整。
- 不加探索限制；不加开关（若是内部调度策略则原生；若影响 CLI 行为，写明理由）。TDD，红测先行；`cargo fmt`；isla-lib 全库（除已知 `i128_to_i64`）、isla 套件、Sail I1–I6、MRET、区域臂组；LOAD 与 STORE 本机 `-T 64` 600 秒各一场对比改前（根数、慢根耗时、CPU 占用核数；目标：长根数与最长根耗时降一个数量级，核利用率从 ~15% 升高）。

## 规矩
工作树 `.worktree/isla-entry-split-20261125`（分支 `perf/entry-split-20261125`，基于 isarch `e900dacf`）。改动集中在 `src/isarch/exec.rs`、`path_cache*.rs`，少碰 `isla-lib`。中文；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。被内容过滤误报打断时原样续跑，用尽就新开会话。报告 `result-entry-split.md`（先结论后例子）。
