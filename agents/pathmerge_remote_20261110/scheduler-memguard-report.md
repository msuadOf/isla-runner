# scheduler 单任务内存保护（2026-11-13）

**已取消节点20GiB（或其他旧阈值）／全机OOM计数触发整批停止。纯RSS超限和本任务scope OOM只结束该job，结果为rss_resource_terminated，其他任务继续。** 4090、preston的用户scope实测可用，nodes.conf均已启用。真正的执行错误、panic、Poison、unknown_extern、未完成路径，以及磁盘／缓存／停写保护仍按原规则停止。

## 配置与生效范围

```toml
memory_guard = "systemd-run"  # 可选；缺省none，保持RSS轮询启动方式
rss_limit_bytes = 34359738368 # 节点默认每任务32GiB
```

两项均可在nodes.conf按节点热更。mode切换只影响新attempt，不移动／重启已有进程；已有scope的正RSS上限通过systemctl --user set-property更新。节点RSS覆盖native默认值；clause／job和run资源配置仍可进一步覆盖，例如VVMTYPE96GiB。systemd-run要求正上限；none模式的0为明确关闭RSS轮询。旧min_available_memory_bytes／stop_on_oom仅保留诊断，不再作为内存保护或终止依据。

scope包裹在原timeout内部，包含isarch或缓存loader，原solve_process监督器留在外面记录退出证据。使用 `systemd-run --user --scope -p MemoryMax=<bytes> -p MemorySwapMax=0`；只读取本scope的memory.events或Result=oom-kill确认OOM，并定向kill本scope剩余进程，不以全机计数、任意137退出推断RSS。支持直接isarch和启用scope的Make/isarch；通用command_task保持原启动方式。Make或历史外层driver可以自行决定recipe失败后的调度，本次不改历史实测脚本。

纯RSS不会写全局problem／stop，队列继续；批次退出0表示调度完成，需看逐项outcome。RSS与真实错误同时出现时，真实错误优先；未确认退出证据仍按未知状态处理，不能借RSS标记释放不明进程或忽略错误。

## 真实节点检查

只运行短Python／true并读取cgroup文件，**没有真实OOM压测、没有启动isarch大任务、没有修改linger或安装软件**。

| 节点 | scope结果 | 实际memory.max | memory.swap.max | user session |
| --- | --- | ---: | ---: | --- |
| public-4090server | 退出0，memory控制器有效 | 67108864 | 0 | active，Linger=no |
| preston | 退出0，memory控制器有效 | 67108864 | 0 | active，Linger=no |

探针为64MiB用户scope内读取 `/proc/self/cgroup` 对应的memory.max、memory.swap.max和memory.events；两节点events中的max／oom／oom_kill／oom_group_kill均为0。通过显式设置XDG_RUNTIME_DIR=/run/user/<uid>及用户bus地址检查，运行实现也补齐缺省环境。两节点systemd不支持MemoryOOMGroup属性，因此不传该属性，改为scope专属证据与定向清理。

**Linger=no是生命周期限制**：当前有多个有效登录会话，scope可运行；无人登录的长期任务应先由管理员设置 `loginctl enable-linger <用户>`，否则最后一个会话结束可能终止user manager及其scope。新节点user bus或memory委派不可用时应保持none；启用后启动失败不会静默退回无界执行。

## 验证与检查

新增5项必要单测覆盖：配置及热更、坏配置回退、正上限校验、scope位于timeout内／监督器外、scope OOM证据与上限更新、节点低内存仅诊断、纯RSS接续与真实错误优先。旧内存底线／全机OOM、无界RSS配置和RSS全停测试仅按本轮明确的新语义更新。

- 根仓 `python3 -m pytest -q scheduler/tests`：**193 passed，138 subtests passed，128.01秒**。日志：scheduler/runtime/memguard-pytest.log。
- 收尾把相同scope保护接至启用该模式的Make入口后，相关5项核心单测复验：**5 passed，0.36秒**，包含Make入口配置冻结、memory.events识别及controller不写全局stop。日志：scheduler/runtime/memguard-final-unit.log；未再次全量重跑。
- 最终py_compile与git diff --check通过。仅作本次致命问题检查：监督器不进受限scope、scope身份唯一、退出证明不伪造、RSS标记不覆盖真实错误、热更配置验证先于发布、无silent fallback。

未执行真实scope OOM，以免现有共享机监控因全机OOM计数变化误杀在途实验；超限识别使用模拟memory.events及systemd Result单测。运行期bus故障可能使上限更新延迟，结果记录memory_guard.error，RSS轮询仍使用新阈值；并不声称绝对实时更新。当前已启动的旧快照仍执行其旧规则，历史第83轮外层策略不会被追溯改写。

## earlyoom

仅作为可选系统级兜底，调度器不依赖、不安装、不启动。README给出管理员安装／审核阈值／启用服务与查看日志方法。它可能杀机器上内存大或oom_score高的进程，包括其他使用者，不能替代单任务隔离。没有本scope OOM证据的外部SIGKILL不冒充RSS，仍按既有错误／未知规则处理。

MemoryMax不预留内存，多任务／多人总用量仍可能超过物理内存；不能把单任务scope上限当作整机绝不OOM的保证。

## 提交

提交到master，仅包含本轮scheduler/文件；报告和计划位于agents/，不纳入该提交。Isla、Sail、历史实测工作区及其他已有未提交内容均保留。提交SHA：fdfbf6ca（master）。
