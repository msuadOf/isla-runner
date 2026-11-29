# 简报：回归判据集成分支与 H5 修复 rebase 到最新 isarch，交付可直接快进合入的分支（sol high，2026-11-29）

## 要合入的内容

都在 isla 仓库里：

1. 集成分支 `perf/pin-integrate-20261129`，3 个提交：
   - `88822d27` 运行器写死划分与逐输入观测；
   - `25b6b5c3` 循环拆片出口跳过失活槽；
   - `b5f437cf` A–L 组期望。
2. `perf/h5-split20-20261129`，2 个提交：
   - `386edd4e` 按调用返回的循环控制量拆片；
   - `60500b2d` 在循环头按已求值的控制量组合拆片。
3. `perf/clint-load18-20261129` 的 `23b2a381`（`test(path-merge): 固定设备读写的逐输入宽度结果`，即 H7）。

目标基底：isarch 最新 `75fdeb2e`。它比集成分支多出这些已合入的提交：

- 路径合并完备化 7 项（`6dc9ab4d`…`bf1a85fa`），其中新增场景 `I7-top-level-dead-string-split`；
- 向量三项 `c1e042ae`、`c622a7df`、`f676ccf8`；
- PMP 上界索引 `75fdeb2e`。

## 步骤

1. 用 git worktree 新建 `.worktree/isla-pin-merge24-20261129`，分支 `perf/pin-merge24-20261129`，起点为 isarch `75fdeb2e`，不要复制源码。按上面的顺序 cherry-pick 这 6 个提交，并解决冲突：
   - 预计 `isla-lib/src/executor.rs` 冲突。h5-split20 的 `:585` 复用结构范围证明检查寄存器向量写入索引，isarch 的 `f676ccf8` 做了同一件事（由零扩展前的位宽证明写回下标）。两者只保留一份实现，优先保留 isarch 已有的；h5 新增的单测改为验证保留下来的那份。
   - 测试文件末尾两边都追加了用例的冲突，两边的用例都保留。
   - 每处冲突的处理方法写进报告。
2. 新运行器规定每个场景必须显式写出 off／合并路径数，条数定不出划分时必须有 `.shape`／`.off.shape`。isarch 新增的场景要按这个格式补齐：
   - 至少有 `I7-top-level-dead-string-split`；若 `vec-fp-fix22` 另加了场景，也一并补；
   - 期望从 Sail 语义推出，判据种类见 [metrics-per-scenario.md](metrics-per-scenario.md)：划分、逐输入结果、续接次数、分组粒度；
   - `merge-recheck17b` 可能已在它的分支上写了 I7 的形状，先查 `perf/merge-recheck17b-20261129`，有就复用。
3. H5 的 8 格应为 PASS，L16、L17 应为合并后 1 条路径。
4. 回归：
   - 从上层跑 `make -C isla test-path-merge`，输出放 `output/pin-merge24-20261129/`。要求全部 PASS／TODO，无 FAIL、无 XFAIL；30 秒外限导致的个别 FAIL 用同配置定向重跑确认。
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`）、`python3 -m unittest discover -s test/path-merge`、`cargo fmt`。
5. 交付一条能从 isarch `75fdeb2e` 快进的分支。提交按功能整理，粒度如下：
   - 运行器一个；
   - 出口失活槽修复连同其测试一个；
   - A–L 组期望（含 H7、I7 补齐）一个；
   - H5 拆片两个提交可以合成一个功能提交，连同其测试。

   提交说明用 `类型(范围): 中文描述`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；快进合入由 Claude 做。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型；场景 `.sail` 只改 TOML 头部。
- 并行任务：`exit-fix23`、`merge-recheck17b`、`seg-scope20b`、`native-share15`、`vec-errors18c`。短测注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-pin-merge24.md`，中文：先写结论（分支头、矩阵结果、冲突如何解决、补了哪些场景的期望），再写证据位置。
