# 简报：向量密码指令的寄存器组下标按值拆片（astra high，总时长上限 4 小时，不得产生二级子代理，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-crypto-index-split-20261202`，分支 `perf/crypto-index-split-20261202`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。
- 可以把实现、测试和长跑交给 sol subagent，但不得产生二级子代理。

## 背景

向量密码指令（VAESDM、VSHA2MS_VV 等）现在比 `d995a40c` 慢。原因是 `set_V_bits` 放行合并后，各轮把寄存器写回叠在上一轮的选择链上，形成上千层嵌套的 ITE。

第三轮尝试过"分层读取"：跨轮的 ITE 深度降下来了，但 RSS 上升，整项没有通过验收。详见 [result-crypto-regress50.md](result-crypto-regress50.md)，私有分支 `perf/crypto-regress50-20261201` 保留了这一实现，可以参考。

## 用户的原则

用户的原则是"循环展开的意识"：

- **控制量**：值域小、决定执行结构（例如读写的是哪个寄存器）的量，按值拆分；
- **数据**：照常合并。

向量寄存器组的下标（`vs1`、`vs2`、`vd`，以及由 LMUL 和 EGS 推出的组内偏移）决定了"访问哪个寄存器"，属于控制量；寄存器里的值属于数据。

## 要做的

1. **出设计**：定出下标作为控制量时，在哪里识别、按什么值域拆分。
   - 必须复用已有的"按值局部拆分"和"带守卫拆片"机制；参考 `loop_control.rs`、`concrete_values.rs` 和局部拆分的相关代码。
   - 拆片后，各片内的寄存器读写都是具体下标，ITE 链随之消失；数据仍按守卫合并。
   - 设计写在报告里，标出复用了哪些函数（文件:行号）。
   - 不在 Isla 里硬编码 `set_V_bits` 之类的模型函数名。识别依据是通用条件："下标的值域小且有限，并且用作寄存器选择"。
2. **先写回归**：用 Sail 写一个最小场景：
   - 符号下标从 4–8 个寄存器里选一个，循环几轮读写；
   - 写死逐输入结果和 `join_probes`，期望形状是按下标拆成 N 片、每片内的数据合并。
3. **实现并验收**：
   - 冻结的 5 项密码负载（VAESDM 等）在 300 秒档对照 isarch，比较完成性、耗时、RSS 和原生查询数；
   - 全矩阵不得新增 FAIL；
   - SD/LOAD 跑 600 秒，不得变慢。
4. 报告写到 `codex-out/result-crypto-index-split74.md`。
