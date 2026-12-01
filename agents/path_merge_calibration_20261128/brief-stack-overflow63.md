# 简报：向量密码指令栈溢出（astra high，总时长上限 4 小时，不得产生二级子代理，2026-12-01）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-stack-overflow-20261201`，分支 `fix/stack-overflow-20261201`，Claude 已建好，基于 isarch `e91f33ee`。
- **只能写**：这个工作树、它的分支，以及 `scheduler/runtime/`。主仓库和其他位置都是只读，不要想办法绕过。
- **报告与产物**：一律写进工作树的 `codex-out/`。
- **构建或运行前**：在同一条命令里先执行 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`（写入会丢失）；使用 shell 的 here-document（改用 `printf` 或直接编辑文件）；建工作树、rebase、合并。

## 背景

[clause-screen4](result-clause-screen4.md) 在最新主线上有 13 项 clause 栈溢出（`fatal runtime error: stack overflow, aborting`），全部是向量密码指令：VAESDF、VAESDM、VAESEF、VAESEM、VAESKF1_VI、VAESKF2_VI、VAESZ_VS、VGHSH_VV、VGMUL_VV、VSHA2MS_VV、VSM4K_VI、ZVKSHA2TYPE、ZVKSM4RTYPE。

- 上一轮 screen3 这些 clause 是到限，没有崩溃。
- 复现命令：`python3 output/clause-screen4-20261201/scripts/repro.py <clause> 120`，脚本在主仓库，可读；输出改写到 `codex-out/` 下。

已知线索（来自 [crypto-regress50 第三轮](result-crypto-regress50.md)）：`set_V_bits` 放行合并后，加密各轮的寄存器写回叠在上一轮的选择链上，ITE 嵌套深度达到上千层，完整 AST 深度 170 以上，而且随轮数增长。某处对表达式的递归遍历在这种深度上耗尽了线程栈。

## 要做的

1. **定位**：用 `RUST_BACKTRACE`、`gdb` 或 `ulimit -s` 等手段，在最小复现上找出溢出的递归函数和调用链（文件:行号），并统计溢出时的表达式深度。候选包括：SMT 翻译（translate_exp）、化简（simplify）、有限域构图、依赖收集、`merge_terms`、Exp 的 Drop、clone、hash 等。
2. **修复**：把相关遍历改为显式栈的迭代实现，或者在构造时避免深层嵌套，例如分层选择、共享中间定义。
   - 不允许用加大线程栈、限制深度、拒绝合并来规避；
   - 修复必须保持语义不变。
3. **测试**：
   - Rust 单测构造深度 10,000 以上的 ITE 链，覆盖修复的每个遍历，先红后绿；
   - 13 项 clause 跑 120 秒档：不再栈溢出，与 isarch 同机同时对照，按多指标比较（同工作量耗时、完成性、RSS、原生查询）。
4. **回归**：全矩阵（6–8 片并行，只构建一次）不得新增 FAIL；库测试通过；冻结 SD／LOAD 跑 600 秒不变慢。

## 规则

- 一个功能一个提交，实现和测试放在同一个提交里，说明用 `类型(范围): 中文描述`，范围用英文模块名。交付前把中间提交整理成按功能划分的提交。
- 不加开关、环境变量；不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- 长任务交给 scheduler，节点优先 4090，不指定 preston，`-T 32`。不留脱离会话的进程，在本回合内等到结果，结束前确认 controller 都已退出。单步 30 分钟没有进展就停下汇报。
- 报告写到 `codex-out/result-stack-overflow63.md`，中文，专业词汇保留英文。先写结论，再写根因（文件:行号）、修法、测试、证据和提交号。
