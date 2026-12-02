# 简报：超时攻坚之一——向量写回到达帧整理（astra high，2026-12-03）

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-writeback93-20261203`，分支 `perf/vec-writeback93-20261203`，基于 isarch `dff5b8c7`（已建好）。
- **公共规则**：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。尤其：构建产物、临时文件、日志一律放本工作树内（`CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`），不用 `/tmp`、`/var/tmp`；共享 daemon home `scheduler/runtime/shared-20261203`，条目 id 以 `vwb93-` 开头；32 GiB 上限。
- **总时长上限**：6 小时，到时没有结论就停，写报告。

## 背景

排期 6（超时攻坚）里最大的一组是向量写回：screen6 已分类的到限项中，9 项停在 `write_single_element`（VAESDF、VAESEF、VAESKF1_VI、VAESKF2_VI、VAESZ_VS、VGMUL_VV、VSHA2MS_VV、VSM3ME_VV、ZVKSHA2TYPE），3 项停在 `write_velem_quad`（VAESDM、VAESEM、VGHSH_VV），另有 VMVRTYPE、MASKTYPEX 停在 `vext_arith_insts.sail`。screen6 还在跑（另一会话），最新分组见 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen6-20261202/codex-out/screen6/timeouts-by-function.tsv`，只读。

已有结论（先读）：

- screen4 回退复测：`/data1/baiyifan/workplace/isla-runner/output/screen4-regress72-20261202/result-screen4-regress72.md`（只读）。VMVRTYPE、VSM3ME_VV 的完成性回退从 `41c59495`（“用有效元素数和守卫位宽表示向量寄存器布局”，`isla-lib/src/primop/vector_bits.rs`、`vector_prefix.rs`）开始：父提交 `c3267045` 分别 19.65 秒、47.33 秒完成，`41c59495` 到限；原生查询反而从 791→103、647→72 次，说明慢在解释执行与到达帧整理，不在 Z3。VSM3ME_VV 最后停在 `write_single_element@104` 整理到达帧。守卫共享、向量槽裁剪两个试验语义通过但性能不达标。
- 向量密码第三轮：`agents/path_merge_calibration_20261128/result-crypto-regress50.md`。根因是 `set_V_bits` 放行合并后，每一轮写回都叠在上一轮的选择链上，ITE 嵌套上千层。之后已合入寄存器组下标按值拆片（`0d327ebf`）和深层表达式迭代化（`d3b1ea71`），栈溢出已消失，但仍到限。
- 相关代码：`isla-lib/src/primop/vector_bits.rs`、`isla-lib/src/primop/vector_prefix.rs`、`isla-lib/src/executor/region_merge/loop_control.rs`、`isla-lib/src/executor/region_merge/normal_continuation.rs`。

## 要做的

1. **定位**（探针从 1–2 分钟起步，`-T 32`，冻结 IR `output/frozen-v3-atomic-20261202/rv64d.ir` 加全符号模板 `rmvvtype-fullsym.toml`，clause 用 `solve-state --clause` 选）：
   - 选 VSM3ME_VV、VMVRTYPE、VAESDM 三个代表。用 `c3267045` 与 `41c59495` 的同机对照（需要时在本工作树之外再 `git -C isla worktree add` 到 `.worktree/` 下，不复制源码），量出同一工作量上时间花在哪：到达帧整理的步数、每步表达式节点数、选择链深度、原生化简次数。
   - 回答：`41c59495` 的向量布局为什么让写回变慢？是写回表达式不再化简成具体槽位，还是到达帧整理在每轮重复处理整条链？
2. **实现**：找能让写回或到达帧整理的计数降一个数量级的通用改法。可选方向（不限于此）：
   - 写回时按有效元素数和守卫位宽把只改一个元素的写回保持为“按槽位更新”，不叠成整寄存器的选择链；
   - 到达帧整理只处理本轮新增的写，不重扫上一轮已固化的部分。
   方案必须通用：不硬编码 Sail 函数名或位置，不加开关和环境变量；控制量（值域小、决定执行结构的量，如寄存器组下标、元素下标）可以按值拆分，数据照常合并。
3. **验收**：先写红测再改实现；isla-lib 库单测、`make -C <工作树> test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD 600 秒与 isarch 同机同时对照，不得变慢；上面 14 项向量 clause 在 120 秒档两版对照，报完成性、墙钟、CPU、RSS。目标是恢复 VMVRTYPE、VSM3ME_VV 的完成，并让向量密码组有项完成。

## 报告

写到 `codex-out/result-vec-writeback93.md`，中文，先写结论，再写依据（文件:行号）、实现、测试、证据和提交号。一个功能一个提交，`类型(英文模块): 中文描述`。单步 30 分钟没有进展就停下汇报；结束前确认队列项全部终结。
