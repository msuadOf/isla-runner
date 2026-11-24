# scheduler 状态库锁修复

已在 `fix/sched-sqlite-lock-20261124` 工作树修复 controller 和 driver 的状态库锁竞争。写连接统一启用 WAL，默认等待写锁 30 秒。一个作业的数据库写入重试耗尽时，登记基础设施事件并把该作业记为证据缺失（125）。其余作业可以继续，原有的执行错误停批规则仍适用。owner 占用错误现在给出持有者的 session、generation 和心跳年龄。

## 验证

测试基于父仓库 `84f83b4c` 加本次工作树修改，使用 Python 3.13.9、pytest 9.0.2、SQLite 3.50.2。最终为 **68 项通过，5 个子测试通过**，耗时 87.37 秒。

首版在数据盘跑定向测试时 6 项通过。首轮回归有两项交接测试在 `RESERVED` 超过夹具时限。最终版的原盘尝试也遇到 btrfs 写入等待，已中止。最终验证从指定工作树运行，测试代码及夹具用同一份候选源码复制到本机 ext4 临时目录，沿用现有测试限时。四个规定的回归文件和新增定向测试在这次运行中全部通过。

```sh
ISLA_SCHEDULER_SOURCE_ROOT="$fixture" PYTHONPATH="$fixture" python3 -P -m pytest \
  "$fixture/scheduler/tests/test_state_sqlite.py" \
  "$fixture/scheduler/tests/test_handover.py" \
  "$fixture/scheduler/tests/test_durable.py" \
  "$fixture/scheduler/tests/test_native_lifecycle.py" \
  "$fixture/scheduler/tests/test_resilience.py" \
  -o cache_dir="$fixture/.pytest_cache" -q --durations=8
```

`$fixture` 下放有 `scheduler/` 源码副本、`isla/scripts/solve_process.py` 夹具和空的 `output/`。

## 改动位置

| 位置 | 改动 |
| --- | --- |
| [scheduler/native/state.py:12](../../scheduler/native/state.py#L12)、[state.py:61](../../scheduler/native/state.py#L61) | 统一打开 `state.sqlite`。写连接设置 WAL 和 `synchronous=NORMAL`，只读连接使用 SQLite 的只读模式。WAL 不可用时保留原日志模式，每个进程对同一个库告警一次。仅重试 SQLite 的 `locked` 和 `busy`，按指数退避，单次重试预算最多 60 秒。 |
| [scheduler/native/controller.py:113](../../scheduler/native/controller.py#L113)、[controller.py:403](../../scheduler/native/controller.py#L403) | 共享连接的查询、事务和关闭均由 controller 锁保护。先提交任务终态和唯一结果，再写 JSON。重试耗尽时写该作业的备份记录并发布 125。启动前登记失败的作业直接以 125 结束，在途作业仍按原 attempt 收取退出证据。只有确认退出或确认未启动才释放预约。 |
| [scheduler/native/controller.py:160](../../scheduler/native/controller.py#L160)、[controller_handover.py:21](../../scheduler/native/controller_handover.py#L21)、[controller_handover.py:177](../../scheduler/native/controller_handover.py#L177)、[recovery.py:46](../../scheduler/native/recovery.py#L46) | 恢复时把终态备份补入 SQLite 后再读取作业，避免按旧状态重新派发。交接检查点仍受原认领期限约束。读取结果时先取完查询行，再访问文件。 |
| [scheduler/native/handover.py:96](../../scheduler/native/handover.py#L96)、[run_remote.py:108](../../scheduler/scripts/run_remote.py#L108)、[run_remote.py:305](../../scheduler/scripts/run_remote.py#L305) | driver 的结果登记、重建和恢复使用统一的连接。单项登记失败后，备份保留在该轮目录，汇总和恢复时按队列项 ID 补入；实际执行结果仍用于原有的停批判断。 |
| [scheduler/scripts/check_handover.py:30](../../scheduler/scripts/check_handover.py#L30)、[README.md:310](../../scheduler/README.md#L310) | 只读检查复用统一入口，README 记录状态库连接约定。 |
| [scheduler/native/worker.py:478](../../scheduler/native/worker.py#L478) | 原有互斥锁冲突消息增加 owner 信息。心跳年龄取 worker 本机单调时钟，缺少心跳时显示“未知”。 |
| [scheduler/tests/test_state_sqlite.py:28](../../scheduler/tests/test_state_sqlite.py#L28) | 定向测试覆盖两连接写竞争、driver 与 controller 争用写锁、重试边界、只读与 WAL 回退、单项故障、恢复补录和 owner 诊断。生命周期和网络恢复测试的临时文件放在隔离的 `output/`。 |

## 未验证与后续

- 陈旧 owner 回收留给后续。心跳年龄只能说明多久未续租。若要实现回收，应先取得可核对的持锁进程身份，确认该进程已退出。
- 状态库与 JSON 备份都无法写入时，作业终态仍缺少持久来源。本次覆盖 SQLite 锁竞争及数据库写入失败后仍能写备份的场景。
- 这次验证使用本机隔离夹具。生产 daemon 和共享 `scheduler/runtime/` 未操作，远端 owner 未处理，改动未提交。
