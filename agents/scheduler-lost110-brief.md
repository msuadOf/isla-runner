# 调度器：LOST attempt 的清理确认永远等不到，4090 被一直隔离（scheduler-lost110，sol high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/scheduler-lost110-20261203`（父仓库 isla-runner 的 worktree），分支 `fix/scheduler-lost110-20261203`，基于父仓库 master。只改本工作树里的 `scheduler/`。

## 现象（已核实）

- 共享 daemon（home `/data2/baiyifan/workplace/isla-runner/scheduler/runtime/shared-20261203`，代码快照在 `run/code/scheduler`）的 `run/status.json` 里，`public-4090server` 显示 `online=false`、`execution_paused=true`、`dispatch_unreachable=true`、`infrastructure_error="旧 attempt 仍未确认清理完成"`。4090 的 `reserved` 为 0，几个小时没有派发；所有作业都挤在本机。
- `run/recovery-checkpoint.json` 的 `retired` 里有一条 LOST attempt：job `d08b48f641f2497498ac03c82ffb2948`，attempt `f989be5df5044dd8b64d30579f9480b1`，entry `screen7-roll006-120-C_LH`，节点 4090，提交时间约为 12-03 05:08 UTC。
- 在 4090（`ssh baiyifan@192.168.221.161`，可以登录）上，`~/isla-runner/scheduler/runtime` 下找不到这个 job 或 attempt 的目录，也没有相关进程。
- 相关代码：`native/controller.py` 中的 `reconcile_node`（约第 312 行）对每条 retired attempt 调 `transport.observe(...)`；只要 `result is None` 就返回 False，节点保持隔离，然后在约第 582 行抛出“旧 attempt 仍未确认清理完成”。README 第 70、74、551 行描述了 LOST／UNKNOWN 的隔离设计。

## 要做的

1. **查根因**：弄清 observe 对这条 attempt 返回了什么（无 result、报错，还是路径不对）。远端 worker 是在哪个目录、按什么键查 attempt 的？这条 attempt 当时是从未被远端接纳，还是已经执行完并被清掉了？对照远端 worker 侧的代码和 `infrastructure-events.jsonl`、daemon 日志里与这个 job/attempt 有关的记录。只读查看运行中的 daemon 和 4090，**不要改运行中的 daemon 的任何文件，不要在 4090 上删改东西**。
2. **修机制**（通用，不针对这一条）：远端能明确证明“这个 attempt 从未被接纳”，或者“已经结束并清理”（目录不存在、owner 代次和租约都已过期、没有相关进程）时，observe 应该返回一个可信的终态（例如“确认不存在／已清理”），让 `reconcile_node` 把它移出 retired，并恢复节点。证据不足时仍要隔离，不能放宽成“查不到就当成清理完了”。要符合 README 里“只有确认原 attempt 从未接纳时才允许重新派发”的设计。
3. **测试**：先写红测，复现“远端没有该 attempt 的任何痕迹 → 节点被永久隔离”；修好后转绿。另外写一个反例测试：远端还有进程或租约未过期时，必须继续隔离。跑 `scheduler/tests` 下的相关测试套件，全部通过。
4. **上线方案**（只写，不执行）：写清楚我（Claude）在主工作区合入后，怎么用 `sched_ctl.py replace --home ... --source ...` 热替换运行中的 daemon；替换后 4090 是否会自动恢复；是否还需要额外一步处理这条已经存在的 retired 记录。在途作业不能丢。

## 不许做

- 不重启、不替换、不停止运行中的 daemon，不改 `scheduler/runtime/` 下的任何东西。
- 不改 isla 子模块，不合并、不 rebase、不改 STATUS.md、不 push。
- 不用环境变量做开关，不加“跳过校验”之类的后门。

## 停止条件与报告

- 总时长上限 2 小时；单步 30 分钟没有进展就停下汇报。
- 按功能提交，提交说明格式为 `fix(scheduler): 中文描述`。
- 报告写到工作树内的 `codex-out/result-scheduler-lost110.md`：先写结论（根因一句话、改了什么、测试结果），再写上线步骤。
