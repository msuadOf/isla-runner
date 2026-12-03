# 路径数统计收尾：isarch path-count、计数丢守卫修复与回归 pathcount120（sol high，2026-12-04）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-pathcount120-20261204`，分支 `test/pathcount120-20261204`，基于 isarch `394bbf5d`。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志放工作树内，不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。`codex-out/` 不进提交。共享 scheduler daemon home `scheduler/runtime/shared-20261203`，条目 id 前缀 `pc120-`，提交前 `validate`，每作业 32 GiB，`-T 32`，节点优先 4090，不指定 preston；调度器停摆超过 15 分钟就停下汇报。中文。

议题背景（只读）：`/data2/baiyifan/workplace/isla-runner/agents/dag_path_count_20261203/status.md`、`report.md`。规则：根 `AGENTS.md`“回归测试期望一律写死”。

## 用户 12-04 的决定（必须遵守）

- 不再登记“合并路径数”“不合并路径数”这类数：多级串联合并时含义模糊，路径数由 `.shape.kdl` 叶子树判定（path-merge 运行器已删掉 `expect_paths_*`，见 isarch `394bbf5d`）。
- 保留没有歧义的数：**按守卫结构展开的语义路径数**（即每个终态的守卫按析取展开后的完整路径数），以及 isarch 摘要里的终态路径数。

## 要接手的未合入工作

1. 本地分支 `test/loopcount107-20261203`（含 `test/isarchpaths106-20261203` 全部提交）：
   - `9e06d018` isarch 摘要输出 `path-count`（终态路径数与按守卫结构展开数，读 DAG 缓存也可用）；
   - `f61f58e8`、`9e7d923c`、`fdb0e5b1` 回归 `make test-isarch-path-count`（登记不合并／合并／展开三个数）；
   - `d2f74915`、`84c4c171`、`d461a288` 沿守卫树递推路径数上界（`mode = "bound"`），211 个场景上界都与完整守卫类数相等。
2. 已删分支的提交 `fbd1b54f`（`fix(merge): 循环记录压缩保留守卫骨架`）：修 `compact_loop_suffix` 丢已完成轮次的守卫记录导致计数少算（M 态对齐 Load、PMP 放开 2 项应为 1,361，现为 661；DAG 本身不丢路径）。原报告：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-reccompact104-20261203/codex-out/result-reccompact104.md`（若不存在就看 `git show fbd1b54f`）。原记录：600 秒窗口峰值内存高于基线，完整 SD／LOAD 对照未完成。

## 要做的

1. 把上面两部分合到本分支（merge 或 cherry-pick 均可，保持提交清晰），解决与当前 isarch 的冲突。`fbd1b54f` 里改的 `.shape.kdl`／场景要按当前 path-merge 测试（已删除 `expect_paths_*`，有 `ite-depth`）重新核对。
2. 按用户决定改回归：`make test-isarch-path-count` 只登记并精确核对**展开语义路径数**（以及 `bound` 模式与之相等的确切值），删掉不合并／合并两个数；场景文件或期望表里再出现这两项就报错。所有期望写确切值。
3. 计数修复的回归：M 态对齐 Load、PMP 放开 2 项写死 1,361（若重新核实得到别的确切值，写清依据）。
4. `fbd1b54f` 的内存问题：在冻结 SD、LOAD 上做 600 秒同机对照（基线 `394bbf5d`），报告墙钟、CPU、RSS 峰值、剩余路径。若 RSS 峰值一致地超过基线 1.5 倍，查原因并尝试修；修不了就把计数修复做成只影响计数路径、不影响执行的形式，或停下汇报。
5. 全库测试、path-merge 全矩阵、`make test-isarch-path-count` 全部 0 FAIL，`cargo fmt --all --check`。

## 停止条件与报告

- 总时长上限 4 小时；单步 30 分钟没有进展就停下汇报。
- 提交格式 `feat(isarch)/fix(merge)/test(isarch): 中文描述`。不合并到 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告 `codex-out/result-pathcount120.md`：先结论（合入了哪些、回归登记了什么、1,361 是否对上、SD／LOAD 对照数字），再细节。
