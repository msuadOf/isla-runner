# 简报：拆片在循环内被提前汇合与 `Variable $42 not found` 修复（sol high，2026-11-29）

## 背景

[长测结果](result-loop-split-long.md)：真实 SD 写根按 `n=1,2,4,8` 拆片后，每片进入 `@72` 循环、在首段译址 `@106`（`translateDataAddr` 成败分支，目标 `@119`）把分支登记为 `pending_branch` 后挂起交回。拆片走的是 `execute_region` 通用组织者，它把挂起帧送进汇合规划器；规划器在两侧 PC 相同、调用帧一致时就配对（`region_engine.rs` ~L793），即使 PC 还在区域内部；随后按区域汇合点 `@298` 的活跃性裁剪局部变量（~L883/L901），删掉了 `@106` 还要读的 `$42`（IR 中 `zz442`，`@94` 的译址结果），首档在 889 秒报 `Variable $42 not found` 退出 1。同时提前汇合把各片具体的 `zz418 = 1/2/4/8` 重新合成了 `Val::Guarded`，拆片效果在循环内就丢了。

`pending_branch` 只在 `execute_loop_region`（普通有环组织者，`region_merge.rs` ~L1483、~L2263）中有消费者；拆片入口 `concrete_consumer → execute_region`（~L2603）没有。

## 目标

拆出的各片在循环区域内不得被提前汇合；只在区域真实汇合点（这里 `@298`）或已认证切点合并；不得出现未绑定变量；各片段数保持具体值直到汇合。

## 技术路径

1. 工作树 `.worktree/isla-loop-split-20261128`、分支 `perf/loop-split-20261128`；先 `git merge isarch` 合入最新主线（含 L14 修复、选边、B15、I8、C17、随机填值），冲突按两边语义保留。
2. 修复（照报告“修复和并行方案”第 1 点）：
   - 汇合规划器只在本区域的真实汇合点（或已认证切点）配对；在区域内部、带 `pending_branch` 的挂起帧不进汇合规划器。
   - 拆片片内遇到内层有环分支（`pending_branch`）时：若调用方能消费（有环组织者），交回它；否则用普通的嵌套区域入口在片内继续推进，而不是交给通用组织者配对。
   - 局部变量裁剪只在真正到达汇合点时按该汇合点活跃性做。
   - 不新增开关，不改交付语义，不拒绝整个区域来绕过。
3. 先红后绿定向测试：用小 IR／Sail 场景复现“拆片 + 循环体内有带异常出口的子区域分支 + 跨段 RAM 读写”，修复前出现提前汇合或未绑定变量，修复后：每片具体段数、回边、写后读、汇合后返回值及事件顺序逐输入正确。若可以，把它做成 `test/path-merge/scenarios/` 的 L15 场景（逐输入规格写全）。
4. 真实 SD 复验：同报告冻结输入（`--instruction-bits=0x0020b023`，`public-4090server`、`-T 32`，走 scheduler），程序限时 1200 秒／外限 1260 秒。看：不再报未绑定变量；各片在 `@106` 后继续走到 `Store`、`@231`、回边 `292→72`；第二段 PTE 读用首段实际写版本；同片后续段写侧 PMP；是否在 `@298` 汇合。数据够判断即取消。接着 LOAD（`.worktree/isla-stop-simplify-20261125/artifacts/stop-rebase/load/scenario-B-retry.toml`，`ld x2,0(x1)` = `0x0000b103`）600／630 秒，看 `vmem_read_addr@94` 是否拆片及首段耗时。
5. 回归：全矩阵 `make -C isla test-path-merge`（从上层运行；构建与输出可放内存盘）与 isarch 基点逐格一致或仅新增场景 PASS；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 不做

- 片间并行（报告第 2 点）另由 Astra 出方案，本任务不做。
- 不改 Sail 模型，不加白名单、开关、环境变量或探索限制。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push；只在本分支提交（中文，按功能拆）。
- 判据不看成功根、路径、终态、叶的数量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。
- 发现符号次数、无界的循环，立即写进报告首段并结束。

## 汇报

`agents/path_merge_calibration_20261128/result-loop-split-pending.md`，中文：先结论（是否修好、SD 后续段 PMP 与汇合、LOAD 是否拆开），再写根因、修复（文件:行号）、测试、提交号。
