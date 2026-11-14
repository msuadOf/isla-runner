# scheduler 常驻 daemon 交付（2026-11-14）

## 目标、范围与实施

在 `.worktree/sched-daemon-20261114`，基于 `sched-daemon-20261114@8aa51af8` 补充共享队列的常驻封装。只修改该工作树的 `scheduler/` 与本报告，未作 Git 写操作。原工作区未提交内容、在途 controller、其他工作树均未修改。

实施顺序为：读取当前入口与队列／controller 源码，先编写本机替身测试并确认失败，再实现启停包装、追加入口默认目录和文档，最后按指定命令运行 scheduler 全套单测。新事实与实现取舍集中记在本报告，遵守简报限定的可写范围，未同步根状态表。

新增 `scheduler/scripts/sched_ctl.py`，支持 start／stop／status／restart；后台进程只监督既有 run_remote，不改变 controller、QoS、queue 或 nodes.conf。默认 home 为 `scheduler/runtime/daemon/`，其队列、run、pid、日志均落入已有 runtime 忽略规则。`append_queue.py` 增加默认队列与 `--home`，保留显式 `--queue-file` 用法。

## 行为与取舍

- daemon 用 `start_new_session=True` 执行 setsid；独立包装进程记录本身的 PID、`/proc` 启动时刻与 boot ID，并原样记录 run_remote 退出码。同时记录 runner 的启动身份，包装进程意外退出后仍可确认和收尾该实例。control 锁串行化启停操作，生命周期锁防并发启动。正常 stop 仅关闭队列；now 仅写本 home 的 run/stop，不使用按名称杀进程的操作。
- systemd transient service 以 home 路径摘要命名，Restart=no。打印的持久 unit 以内部 `_service` 入口开始新运行，独立于生成时是否已有启动记录；不依赖易失 token。持久服务重新启动时，只在 systemd MainPID 明确等于当前进程且旧包装／runner 都已退出时，允许忽略本服务刚进入 active 的状态；其他活动 unit 或身份不匹配仍拒绝。用户总线查询失败也拒绝启停，不猜测服务已退出。ExecStart 按 systemd 的转义规则处理空格、说明符和环境变量字符。两种模式均不修改 linger。
- 就绪沿用现有 ready/status 文件，默认等待 40 秒，可覆盖。ready 并不表示所有节点已通过资源报告或已经空闲；网络恢复模式继续按原逻辑等待。子进程真正退出 125 时，不重试、不绕过 owner；等待超时只返回未就绪并提示进程可能仍在启动。
- run_remote 要求全新 run，且完成 ID 仅本轮有效。因此再次 start 时，在共享队列原锁下移除旧 results.jsonl 已返回最终结果的 ID，保留其他条目与元数据、重新开放队列，旧 run 归档到 home/history。失败／取消但已有最终结果的任务也不自动重试。没有最终结果的条目可重新执行，不承诺跨崩溃恰好一次。首次启动的既有队列原样保留。
- restart 若优雅停止的等待时间到期而进程仍活动，返回 1，不启动新进程。默认 wait=0 避免死等；需要完整重启可显式增加等待。身份不匹配先拒绝，关闭队列和 stop 标志均不写入。
- status 展示两份原生快照、节点预约核数和运行数、队列计数、problem/ready/退出错误。退出后的计数是保留的最后快照。

## 验证记录

只运行指定的 scheduler 单测命令；不连远端，不启动真实 isarch，不实际调用 systemd-run。新增测试的 runner 为极简本机 Python 替身，测试结束定向回收本测试创建的进程。原有测试也使用已有本机／模拟节点夹具。

首次 red：215 项，183.988 秒，唯一错误是新测试导入尚未创建的 sched_ctl；214 项既有测试通过。日志 `scheduler/runtime/daemon-red.log`。

初版全套 226 项在 186.531 秒通过，日志 `scheduler/runtime/daemon-green-1.log`；随后补充持久服务自身启动、用户总线不可用、孤立 runner 与完整身份记录四项测试和对应处理，初版结果不替代最终验证。

受测命令（在指定工作树根目录，日志位于该工作树的 scheduler/runtime）：

```bash
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" python3 -m unittest discover -s scheduler/tests -v > scheduler/runtime/daemon-final.log 2>&1
```

实际重定向使用该日志的 `/data1` 绝对路径。`ISLA_SCHEDULER_SOURCE_ROOT` 指向现有根仓，原有夹具因此能找到监督器；新测试 runner 全为本机 Python 替身。systemd-run、systemctl 均在对应测试内 mock，没有创建真实服务。

最终 PASS：230 项，187.922 秒，全套通过（既有 214 项＋新增 16 项）。受测版本为 `8aa51af8` 加本工作树本轮未提交修改，日志 `scheduler/runtime/daemon-final.log`。新增项覆盖 setsid／完整启动身份、重复启动、优雅与立即停止、状态与最近错误、125 原样返回、队列沿用及重启归档、systemd 命令／unit 文本、持久服务自身重启、用户服务查询失败、孤立 runner 收尾。

末次检查只读扫描 `/proc`，按本任务包装脚本的完整路径及本工作树 runtime 下替身脚本路径筛选，未发现存活包装／替身进程。默认四个运行路径均被已有 `.gitignore` 覆盖；`git diff --check` 通过。审查仅针对本轮修改，未发现需阻断交付的问题；未扩大测试范围。

## 使用与未验证范围

完整例子见 `scheduler/README.md` 的常驻章节：start → append_queue --batch → status → stop --wait。systemd 需要可用的 user manager，4090／preston 的 Linger=no 限制已明确；要无人登录仍常驻／开机启动，需管理员先 enable-linger。未启动真实服务、未验证重登录或机器重启，也未运行真实 isarch／生产节点任务。默认目录外的多实例仍受原每节点单 controller 约束。
