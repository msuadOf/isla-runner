# scheduler 单项执行错误后接续队列（2026-11-14）

结论：实现完成，全套247项单测通过。新增 `--continue-on-error` 默认关闭；开启后仅隔离已确认的任务自身错误，UNKNOWN 和全局保护仍全停。批次退出0仅代表调度完成，须逐项查看 results.jsonl。

工作树 `.worktree/sched-continue-error-20261114`，分支 `sched-continue-error-20261114`，基线 `e0b7a488`。只修改 `scheduler/` 和本报告；不改主工作区、nodes.conf 或生产运行目录，Git 写操作交给 Claude。

| 情况 | 开启 --continue-on-error 后 |
| --- | --- |
| 可信退出证据下的 SMT timeout、panic、Poison、unknown_extern、非零未完成路径统计、普通执行失败 | 该项 error，保留详情，继续队列；批次调度可退出0 |
| 纯外部墙钟 timeout／124 | 由独立的 --continue-on-timeout 控制 |
| UNKNOWN、缺少可信退出证据、基础设施错误 | 仍全停，不当作普通错误继续 |
| 磁盘不足、缓存／输出总量、日志停写等全局保护，或无法识别的 problem | 仍全停 |
| 纯单任务 RSS／scope OOM | 沿用原逐项停止、其他任务继续规则 |
| 显式整批取消、controller 自身异常 | 仍全停 |

以下仅为用法示例，本轮未执行启动／重启命令：

```bash
python3 scheduler/scripts/run_remote.py --batch tasks.json --continue-on-error --continue-on-timeout
python3 scheduler/scripts/sched_ctl.py start --continue-on-error --continue-on-timeout
python3 scheduler/scripts/sched_ctl.py restart --wait 60 --continue-on-error --continue-on-timeout
```

## 验证记录

受测版本为 `e0b7a488` 加本报告所述 scheduler 候选，不涉及 IR 或模型变化。各轮均仅运行指定 scheduler 全套单测，日志写入本工作树 scheduler/runtime/。测试用本机替身和模拟传输，systemd 调用不操作真实服务。

```bash
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" python3 -m unittest discover -s scheduler/tests -v
```

- 修改前：247项，231.417秒；3 failures、23 errors（包含 subTest），均属于新增测试，验证缺少选项和运行期错误全停问题。日志 `scheduler/runtime/continue-error-red.log`。
- 首次修改后：247项，264.733秒；1 failure。UNKNOWN 测试夹具删除尚不存在的 output/process 时提前异常，未制造出缺失退出凭据；已修为忽略不存在的目录，并增加 job 状态为 UNKNOWN 的断言。其余246项通过。日志 `scheduler/runtime/continue-error-green.log`。
- 修正夹具后：**PASS，247项，240.756秒，退出0，OK**。包含本轮新增11项。日志 `scheduler/runtime/continue-error-final.log`。
- 只检查本次改动：选项默认关闭、所有提前全停入口分类一致、可信退出证据优先、资源保护不被错误计数掩盖、热更不丢策略、各启动入口透传；未发现致命问题。`git diff --check` 通过。收尾检查未发现引用本工作树的遗留测试 Python 进程。未扩展到真实求解／远端验收。
- 本轮新增11项测试：已确认执行错误分类／UNKNOWN与全局保护／超时独立开关／远端运行中进度／迟到错误保留与计数／热更保留选项／start、restart和systemd透传，以及四项真实本机替身队列验证（错误后接续、默认全停、未完成路径、无退出凭据仍停止）。

## 对运行中 daemon 的影响

**运行中 daemon 不受影响**：已有运行使用启动时冻结的代码和参数。本轮未重启 daemon、未接触任何活动 controller、未启动真实 isarch、未连接远端、未修改 nodes.conf。候选只在指定工作树中，尚未提交／合并；Git 写操作由 Claude 执行。

## 实现与可复用发现

1. `scheduler/native/stop_policy.py` 集中判断任务自身错误。最终结果必须 `execution_confirmed=true`，且没有 `infrastructure_error`、`infrastructure_lost` 或 `remote_state=unknown`；未知 problem 不放行。磁盘／缓存／停写等资源错误优先，不能借同时存在的求解错误继续。
2. `run_remote.py` 透传选项并记录 invocation；`Controller.finish` 为已确认的任务错误记录 `task_error=true`，让 results.jsonl、逐项结果及批次 summary 的 outcome 同为 error，包括非零未完成路径统计。保留原始退出码、problem、errors 和 summary。默认关闭时不加标记，旧 partial／error／停止行为不变。
3. controller 的普通远端回调、断线恢复回调、迟到 attempt 和本地执行器各有独立的提前全停入口，均使用同一分类。运行中日志只有任务错误时不写全局 stop，但仍由原监督器取消本任务；最终缺少退出证据仍 UNKNOWN，不能因此释放不明执行状态或接续队列。
4. 新开关加入 `RUNTIME_NATIVE`：nodes.conf 热更不会抹掉本轮 CLI 选择，也不能通过配置热更切换本轮策略。本地执行策略通过 local.json 显式传给 proxy；远端 worker 保持原取消和取证行为。
5. sched_ctl 的 start／restart／_service、runner command 和 systemd unit 全链透传。沿用现有机制，不增加 daemon 配置文件；选择保存在 `<home>/daemon.pid` 的 command，重启时仍显式传参，默认关闭。

小歧义处理：没有错误计数且没有明确错误文本的缺失／partial summary，或 sample-error，不凭猜测放行。纯外部墙钟超时单独由 `--continue-on-timeout` 控制。已确认的迟到错误保留在原 attempt 结果，solver_errors 按 job 去重；沿用原设计，不覆盖当前 attempt 的最终结果，results.jsonl 不新增重复 job 行，核查时同时看 summary 和对应 attempt。运行目录只读取证，未写入生产 daemon 的任何文件。

## 事故只读取证

主工作区 `scheduler/runtime/daemon/run/summary.json`：return_code=130，outcomes 为 error 1／interrupted 17，solver_errors=1，resource_problems=0，unresolved_attempts=[]。`ended.json`：controller_return_code=0。`results.jsonl` 中 `float18-F_BIN_RM_TYPE_D-r1` 在 preston 执行66.573776秒，return_code=143、cancelled=true、execution_confirmed=true、error_count=1；错误为 fdext_regs.sail:523 的 SMT timeout。该 cancelled 是检测到错误后监督器取消任务的结果，不能先于真实错误将其判为普通 interrupted。

## 目标与实施顺序

新增默认关闭的 `--continue-on-error`，贯通 run_remote、controller、本地执行器及 sched_ctl 的 start/restart/systemd 入口。仅确认已经结束的任务自身错误可继续；运行期发现该项求解错误仍取消该项并收取退出证据。UNKNOWN、基础设施、磁盘／停写等全局保护及显式停止仍全停。复用 daemon 命令行透传和 daemon.pid 的 command 记录，不引入运行目录配置写入。

按 TDD 先补队列接续、默认全停、UNKNOWN／磁盘保护、远端进度／迟到错误及 CLI 透传测试，再实现。运行指定 scheduler 全套单测，输出位于工作树 scheduler/runtime/，检查本次差异后记录结果。未决的小歧义及可复用发现统一写本报告；按任务限定，不修改范围外的状态文件。
