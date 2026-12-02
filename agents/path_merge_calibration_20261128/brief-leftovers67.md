# 简报：把两个验证过但漏合的提交移到最新主线（sol high，2026-12-02）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-leftovers-20261202`，分支 `perf/leftovers-20261202`，基于 isarch `dbd933e4`，Claude 已建好。
- **可写范围**：只能写这个工作树、它的分支和 `scheduler/runtime/`。
- **报告和产物**：写在 `codex-out/`。
- **构建或运行前**：先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 here-document；rebase；合并到 isarch。

## 背景

清理分支时发现两个提交做过验证、但没有进主线。它们所在的分支还保留着，在提交目录（objects）里可以直接取到：

1. **`8c73001f`**，原在 `perf/join-relocate51-20261201`：`perf(merge): 分叉与汇合复用未变的寄存器读取计数`。
   - 改法：寄存器读取计数表改成写时复制（copy-on-write）共享；没有读过寄存器的帧不再分配计数表。语义规则不变：按寄存器及字段路径计数、每次加一、汇合时取最大值。
   - 当时的 600 秒对照：SD 五个根区域都略早完成，合并成功数 +1.36%；LOAD 合并成功数 +1.77%。见 `agents/path_merge_calibration_20261128/result-join-relocate51.md` 第 115–121 行。
   - 主线随后合入了其余 9 个提交，唯独这一个没有合入，很可能是遗漏。
2. **`c855e24e`**，原在 `perf/crypto-regress50-20261201`：`test(executor): 验证寄存器读下标只登记未证明的范围义务`。
   - 只有一个测试文件，`boundary_regression_tests.rs` 增加 55 行。
   - 该任务的报告（`result-crypto-regress50.md` 第 178 行）建议把它单独合入。

## 要做的

1. 把两个提交逐个 `cherry-pick` 到本分支。
   - 有冲突就按当前主线的结构适配，保持原语义，并在报告里写清改了什么。
   - 如果 `c855e24e` 依赖其父提交 `3a12268b` 的实现，只能在那个实现上转绿，就不要硬搬。写明依赖关系，跳过这一项。
2. **验证**：
   - `cargo fmt --check`；
   - isla-lib 库单测；
   - 路径合并全矩阵：从上层运行 `make -C <工作树> test-path-merge`，6–8 片并行、只构建一次，不得新增 FAIL；
   - 对 `8c73001f`：冻结 SD／LOAD 各跑 600 秒，与 isarch `dbd933e4` 同机同时对照。只需确认不变慢、无错误，不做长跑。冻结输入见 `output/formal-2h35-20261201/`。
3. **提交**：一个功能一个提交，说明沿用原提交的写法。不改 STATUS。

## 规则

- 长任务交给 scheduler，节点优先 4090，`-T 32`。不留脱离会话的进程；结束前确认 controller 都已退出。
- 单步 30 分钟没有进展就停下汇报。
- 报告写到 `codex-out/result-leftovers67.md`，中文，先写结论（两个提交各自能否合入），再写证据。
