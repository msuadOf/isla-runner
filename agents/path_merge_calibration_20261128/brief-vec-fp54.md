# 简报：浮点向量类 clause 到限（sol high，2026-12-01）

## 背景

在 [clause-screen3](result-clause-screen3.md) 中，浮点向量类大多在 600 秒档到限。下表每类给一个代表 clause，"位置"是到限时卡住的地方：

| 类 | 代表 clause | 位置 |
| --- | --- | --- |
| `fp_ge` | FVFMTYPE | `vext_fp_utils_insts.sail:270` |
| `riscv_f32_symbolic_bits` | FVFMATYPE | `softfloat_symbolic_f32.sail:12` |
| `accrue_fflags` | FVFTYPE | `fdext_regs.sail:522` |
| `riscv_f64_result_bits` | FVVTYPE | `fp_max@67`，`vext_fp_utils_insts.sail:229` |
| `bf16_to_f32` | VFWCVTBF16_F_F_V | `zfbfmin_utils.sail:20` |
| `_get_Fcsr_FFLAGS` | FVVMATYPE | |
| `canonical_NaN` | RFVVTYPE | `f_is_NaN@43` |
| `ieee_has_overflow` | VFUNARY0 | |
| `ieee_operand_invalid` | FWVVMATYPE | |
| `ieee_pack_shared_flags` | VFWUNARY0 | |
| `riscv_f16ToF32` | RFWVVTYPE | |
| `riscv_pack_ieee_flags` | FVVMTYPE | |

[retest42](result-retest42.md) 对 FVFMATYPE、FVFMTYPE 的判断是"逐元素浮点区域"。复现命令：`python3 output/clause-screen3-20261201/resume-home/scripts/repro.py <clause> <秒>`。

## 要做的

1. **采样找热点**
   - 代表 clause：FVFMTYPE、FVFMATYPE、FVVTYPE、FVFTYPE、VFUNARY0。
   - 在 isarch 最新头（`d77c384c` 或之后）上，用 30 秒、120 秒档采样。
   - 给出：热点函数和 Sail 行号、原生查询次数与耗时、区域拒绝统计（`[SPECULATION_REJECT_STATS]`）、循环拆片情况。
2. **判断原因**
   - 候选原因：逐元素循环没有按控制量拆片、浮点标志累积导致 ITE 增长、softfloat 符号函数的查询、重复证明，或其他。
   - 按类聚合，找出能覆盖多个 clause 的通用原因。
3. **实施**
   - 选能降一个数量级的通用改法实施；先写红绿测试和最小 Sail 场景。
   - 可参考已合入的做法：复用已证的范围反例（`e2362199`）、按轮数拆片（`9a5aebd3`）、`accrue_fflags` 慢查询修复。
   - 若浮点相关原语属于"循环模拟的运算"，按项目惯例作为原生运算符处理（参照 clmul）。
4. **复测**
   - 上表全部 clause 跑 600 秒档，报告完成和到限的变化。
   - 冻结 SD／LOAD 跑 600 秒，不变慢。
   - 全矩阵和库测试通过。

## 规则

- **工作树**：`.worktree/isla-vec-fp54-20261201`，分支 `perf/vec-fp54-20261201`，基于 isarch 最新头。用 git worktree，不复制源码，cargo target 放在 worktree 内。
- **提交**：一个功能一个提交，说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。
- **禁止事项**：
  - 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；
  - 不加开关、白名单、探索限制、环境变量；
  - 不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- **资源**：`/data1` 有用户磁盘配额，`target` 只留一份，探针输出写完就压缩或清理；交付前 rebase 到 isarch 最新头。
- **长任务**：交给 scheduler，优先 4090，不指定 preston，`-T 32`。不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-vec-fp54.md`，中文，专业词汇保留英文。先写结论，再写实现（文件:行号）、测试、证据和提交号。
