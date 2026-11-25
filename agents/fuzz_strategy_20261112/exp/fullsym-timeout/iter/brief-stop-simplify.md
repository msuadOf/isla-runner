# 简报（Astra）：整场限时停止要能打断 Z3_simplify 与子图代入（让 LOAD 到限也能发布 partial 缓存）

## 依据
[result-long-1125b.md](result-long-1125b.md) LOAD：7200 秒整场限时到了，但 5 个长读根停在 `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`，线程在 `Rewrites::narrow → Ast::simplify_native → Z3_simplify`（及子图代入）里，没有进入 `solver_check`。当前停止的 Z3 中断线程只遍历 `isla-lib/src/smt/z3_timeout.rs` 里 `solver_check` 登记的活动上下文（约 68 行），`Ast::simplify_native`（`isla-lib/src/smt.rs` 约 1392 行）直接调 `Z3_simplify`，不在登记里，所以 600 秒收尾窗内停不下来，外限 SIGKILL，没有缓存。STORE 因线程都在 `solver_check` 里，28 秒就发布了 partial。

## 做法
1. 先读 `z3_timeout.rs`、`program_control.rs`、`smt.rs` 的 simplify_native 与 Z3_substitute 调用点，核实 Z3 5.4.0（`d6c9b4fbb`）下 `Z3_interrupt(ctx)` 能否让正在跑的 `Z3_simplify` / `Z3_substitute`（th_rewriter、expr_safe_replace）提前返回（rewriter 的 checkpoint 看 reslimit；若 Z3_simplify 对 cancel 抛 z3 异常，要确认 C API 层把它转成错误码而不是崩溃）。写小测试验证：线程里跑一个很大的化简，另一线程 interrupt，要在毫秒级返回。
2. 把所有长时间可能停留的 Z3 调用（simplify_native、子图代入等）纳入同一个活动上下文登记，整场停止时一并中断。被中断的化简必须返回“未完成”，而不是半截结果：调用方按现有整场停止语义把当前工作记为 ProgramStop 未完成项，不得把半化简的式子当结果使用，不得 panic。
3. 登记开销要低（热路径每次化简都登记）：用现有登记结构的 RAII 守卫，别加锁争用；报告里给出热点基准（化简调用的额外耗时）。
4. 不加开关，不放 execution_limits，不改外部契约（partial 缓存格式、退出码 124 不变）。
5. 其他仍可能不可打断的长调用（有限域化简、其他直接 Z3_* 调用）列表写进报告，能顺手纳入的纳入。

## 验收
- 红绿测试：整场限时到时，线程处于 simplify 的场景能在收尾窗内收口、写出 partial manifest。
- cargo fmt；isla-lib 全库测试（已知 i128_to_i64 除外）、Sail I1–I6 不退步。
- 实测：用 LOAD 场景（`.worktree/isla-long-1125b-20261125/artifacts/load/` 的 argv、ir、配置）`--program-timeout 600s`（外限 700 秒），本机 -T 64，经 scheduler 提交；期望 700 秒内发布 partial 缓存、退出 124。若 600 秒时恰好不在 simplify 中，可放到 900 秒，数据够判断就提前取消。

## 规则
中文；TDD；遵循 isla/AGENTS.md；不提交 git，不编辑 STATUS.md；输出放 /data1；长任务交 scheduler 并在回合内等结果；不删 scheduler 队列引用的文件。报告写到 result-stop-simplify.md，先结论后例子。
