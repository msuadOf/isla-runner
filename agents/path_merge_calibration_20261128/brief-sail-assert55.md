# 简报：7 项 clause 的 Sail 断言出错（sol high，2026-12-01）

## 现象

[clause-screen3](result-clause-screen3.md) 中有 7 项 clause 报 Assertion failure。上一轮也是这 7 项，不是这一轮新出现的回退。

| clause | 首个出错位置 |
| --- | --- |
| VLSEGTYPE | `execute`，`extensions/V/vext_mem_insts.sail:96:2` |
| VLSEGFFTYPE | `execute`，`vext_mem_insts.sail:177:2` |
| VSSEGTYPE | `execute`，`vext_mem_insts.sail:238:2` |
| VLSSEGTYPE | `execute`，`vext_mem_insts.sail:303:2` |
| VSSSEGTYPE | `execute`，`vext_mem_insts.sail:365:2` |
| VFWMACCBF16_VF | `execute`，`extensions/bfloat16/zvfbfwma_insts.sail:80:2` |
| VVTYPE | `read_vreg_extra`，`extensions/V/vext_control.sail:353:2` |

复现命令：`python3 output/clause-screen3-20261201/resume-home/scripts/repro.py <clause> 120`

## 要回答

对每一项，先读 Sail 源码，弄清断言在检查什么（例如 `nf * EMUL <= 8`、寄存器组对齐、SEW 与 LMUL 的组合），再判断属于下面哪一类：

1. **正当的错误叶**：在全符号前态下，模型确实允许走到断言失败，比如 vtype 取了非法组合，而模型在 `execute` 里用 assert 而不是用异常拒绝。这时 Isla 应把它作为错误叶交付，其余路径正常完成，clause 不应算"出错"。需要核对：
   - 当前 isarch 是把整条 clause 判为出错，还是已经交付了错误叶、只是筛查脚本把它归到了"出错"；
   - 有没有正常路径因此丢失。
2. **缺前态约束**：真实硬件或 XiangShan 的配置下，这种状态不可能出现，例如 `vill`、`vtype` 合法性已经由别处保证。这时按项目原则处理：
   - 能用配置表达的（全符号 TOML 的 `[constraints]`、`const_primops`），给出配置改法，并说明依据；
   - 不改 Sail 模型。
3. **Isla 缺陷**：断言条件本应恒真，但 Isla 证不出来，或者合并、拆片之后条件求值错了。这时定位到文件和行号并修复：先写红绿测试和最小 Sail 场景。

## 验收

- 每项写清分类和依据，引用 Sail 行和 Isla 的处理位置。
- 属于第 1 类的：确认错误叶已交付、正常路径完整，并在报告里给出筛查口径的修正建议（错误叶 ≠ clause 出错）。
- 属于第 2、3 类的：修好后，7 项跑 600 秒档，报告结果变化；全矩阵和库测试通过；冻结 SD／LOAD 跑 600 秒不变慢（仅当改了 Isla 代码时需要）。

## 规则

- **工作树**：`.worktree/isla-sail-assert55-20261201`，分支 `perf/sail-assert55-20261201`，基于 isarch 最新头。用 git worktree，不复制源码；cargo target 只保留一份。
- **提交**：一个功能一个提交，说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。配置改动单独提交，说明依据。
- **禁止事项**：
  - 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；
  - 不加开关、环境变量；不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- **长任务**：交给 scheduler，节点优先 4090，不指定 preston，`-T 32`。不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- **磁盘**：`/data1` 有用户配额，探针输出写完即压缩或清理。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-sail-assert55.md`，中文，专业词汇保留英文。先写结论（7 项各属哪一类），再写依据、实现（文件:行号）、测试和提交号。
