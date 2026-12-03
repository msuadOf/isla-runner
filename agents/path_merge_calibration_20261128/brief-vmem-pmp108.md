# 超时攻坚：访存译址和 PMP 组 vmem-pmp108（astra high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-vmem-pmp108-20261203`，分支 `perf/vmem-pmp108-20261203`，基于 isarch `5a8dc9db`。

依据：screen7 在 `76efeff7` 上的 120 秒分类（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203/codex-out/result-screen7-97.md`、`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203/codex-out/screen7/timeouts-by-function.tsv`（第 3 列 family 为“访存译址和 PMP”的 28 项）。这 28 项是：C_FLD VLSSEGTYPE VSXSEGTYPE C_FSD C_FSDSP C_LD C_LH C_SH VMTYPE AMO C_LDSP C_SW C_LW C_SD LOAD_FP VLRETYPE C_FLDSP C_LHU C_SDSP C_SWSP STORE_FP VLSEGFFTYPE VLSEGTYPE VLXSEGTYPE VSRETYPE VSSEGTYPE VSSSEGTYPE LOADRES。卡住的位置都在 `pt_walk`、`pmpCheck`、`pmpRangeMatch`、`pmpMatchAddr`、`pmaCheck` 等。其中 14 项（多是压缩访存 C_*）只剩 1 条路径没跑完；向量分段访存（VL*SEG*、VS*SEG*）剩几千条。**AMO 不在本任务范围**（另有 `amo-queries106` 在做），对照时可以带上，但不要为它专门优化。

奇怪的点：LOAD/SD 本身两小时能跑完（LOAD 约 1,130 秒），C_LW、C_SD 这类压缩版语义几乎一样，却在 120 秒档卡在最后一条路径。先弄清它们和 LOAD/SD 差在哪。

公共规则：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建、TMPDIR、日志都放本工作树内；共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `vmem108-` 开头，提交前先用 `scheduler/native/commands.py` 的 `validate` 校验任务清单；每作业 32 GiB；探针 `-T 32`，节点优先 4090，不指定 preston。

## 要做的

1. **复测分档**：在 `5a8dc9db` 上把 28 项按 600 秒跑一遍，看哪些能跑完。还没跑完的，记下卡住的位置、正在做什么（查询用途、汇合、导出）以及剩余路径数。
2. **定位**：
   - 先抓“只剩 1 条路径”的压缩访存代表（如 C_LW、C_SD），和 LOAD/SD 同机对照，找出最后那条路径慢在哪：某个查询、某次汇合、某个循环。探针从 1–2 分钟起步，看不到数据再放宽。
   - 再抓向量分段访存代表（如 VLSEGTYPE），弄清剩下几千条路径从哪里分出来（分段数 × 元素数 × 页表遍历），能不能合并。
3. **改进**：挑影响条数最多的原因，找能把计数或耗时降一个数量级的通用改法。复用已有机制（path merge、有限域前缀索引、见证、断言水位等），不硬编码 Sail 位置，不加开关，不加探索限制。如果原因是 Sail 模型本身的写法，报告清楚，不要改 Sail。
4. **验收**：先写红测再改；isla-lib 全库测试、`make -C isla test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD 600 秒同机对照没有明显、可重复的回退；28 项按 600 秒两版对照（isarch 与候选）。

## 停止条件与报告

- 总时长上限 5 小时；单步 30 分钟没有进展就停下汇报；提交作业后在回合内等结果。
- 按功能提交，提交说明格式为 `perf(模块): 中文描述`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push。
- 报告写到 `codex-out/result-vmem-pmp108.md`：先写结论（600 秒能跑完几项，卡在哪，改了什么，对照数字），再写细节。
