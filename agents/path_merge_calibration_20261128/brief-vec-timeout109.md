# 超时攻坚：向量组 vec-timeout109（astra high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-timeout109-20261203`，分支 `perf/vec-timeout109-20261203`，基于 isarch `5a8dc9db`，已含向量写回第三轮（`9b5e1ea2`）。

依据：screen7 在 `76efeff7` 上的 120 秒分类（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203/codex-out/result-screen7-97.md`、`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203/codex-out/screen7/timeouts-by-function.tsv`。**screen7 跑的版本早于向量写回第三轮**，所以先复测。前三轮向量写回的报告（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-writeback93-r3-20261203/codex-out/result-vec-writeback93-r3.md`。

本任务范围是向量相关的到限和 OOM（访存译址和 PMP 组另有 `vmem-pmp108` 在做，不要碰）：
- 卡在 `execute` 的向量 crypto：VAESEF、VAESEM、VAESDF、VAESDM、VAESKF1_VI、VAESKF2_VI、VGMUL_VV、ZVKSHA2TYPE、VSM4K_VI、ZVKSM4RTYPE、VSM3C_VI（多数只剩 1–8 条路径）；
- 卡在 `execute` 的向量算术和浮点：VVTYPE、VITYPE、NITYPE、NVTYPE、NXTYPE、VXSG、MASKTYPEX、WMVVTYPE、FVVMATYPE、VFUNARY0、FVFTYPE、RFVVTYPE、RFWVVTYPE、BF16 三项；
- 卡在 `csr_name_map_backwards` 的 8 项：FVVTYPE、MASKTYPEI、VCPOP_V、VVCMPTYPE、VXCMPTYPE、WVTYPE、WVVTYPE、WVXTYPE；
- `write_vreg_extra`／`write_single_element`／`write_vreg`：VXTYPE、VFNUNARY0、MVVTYPE、VGHSH_VV、VFWUNARY0；
- 32 GiB OOM 3 项：FWVFMATYPE、FWVVMATYPE、VFUNARY1。

公共规则：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建、TMPDIR、日志都放本工作树内；共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `vec109-` 开头，提交前先用 `scheduler/native/commands.py` 的 `validate` 校验任务清单；每作业 32 GiB；探针 `-T 32`，节点优先 4090，不指定 preston。

## 要做的

1. **复测**：在 `5a8dc9db` 上把上面各项按 120 秒跑一遍，再把仍到限的按 600 秒跑一遍，确认现在的分类。
2. **按问题聚类**：把仍到限的项按“卡住的根因”聚类（不是按 Sail 函数名），例如：`csr_name_map_backwards` 为什么会在向量指令里成为热点（CSR 名映射被符号化？）；crypto 只剩几条路径慢在哪个查询；OOM 的内存涨在哪。每类都给条数和代表 clause。
3. **改进**：先攻条数最多、或者最可能一个改动解决一批的那一类，找能把计数或耗时降一个数量级的通用改法。复用已有机制，不硬编码 Sail 位置，不加开关，不加探索限制。原因在 Sail 模型写法的，报告清楚，不要改 Sail。
4. **验收**：先写红测再改；isla-lib 全库测试、`make -C isla test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD 600 秒同机对照没有明显、可重复的回退；目标项两版对照（isarch 与候选），报完成数、CPU、RSS。

## 停止条件与报告

- 总时长上限 5 小时；单步 30 分钟没有进展就停下汇报；提交作业后在回合内等结果。
- 按功能提交，提交说明格式为 `perf(模块): 中文描述`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push。
- 报告写到 `codex-out/result-vec-timeout109.md`：先写结论（复测分类、聚类表、改了什么、对照数字），再写细节。
