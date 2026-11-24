# 简报：修 scheduler 的 sqlite 锁崩溃与陈旧 owner 占用

工作树：本目录（分支 `fix/sched-sqlite-lock-20261124`，从 master 切出）。只改 `scheduler/` 下代码与测试，加一份 `agents/sched_sqlite_lock_20261124/result.md`。不提交 Git；不碰 `scheduler/runtime/`（运行中的 daemon 在用，不得改、不得删）；不重启、不停止运行中的 daemon；不要 ssh 到远端杀进程。

## 现象（已确认）
2026-11-24 14:27 与 16:40 前后，controller 两次因 `sqlite3.OperationalError: database is locked` 崩溃，所有会话在跑的任务被记为 125“proxy 缺少最终证据”。daemon.log 里的回溯：
- `scheduler/scripts/run_remote.py:392 main` → `scheduler/native/handover.py:95 export_driver_result`（`db.execute('CREATE TABLE IF NOT EXISTS driver_results...')`，此处 `sqlite3.connect(run/'state.sqlite', timeout=30)`）。
- 另一次在 `scheduler/native/controller.py:376 finish`：`self.db.execute('SELECT ... FROM completions ...')`，该连接在 `controller.py:85` 以默认 5 秒超时、`check_same_thread=False` 建立，被多个线程共用；`jobs/events/attempts/completions` 的写入在 109-117、395-400 行，写事务期间 SELECT 可能被同库的另一个连接（driver 进程的 `handover.py:94/104`、`run_remote.py:282`）阻塞超时。
同一个 `state.sqlite` 同时被 controller 进程（长连接）和 driver 进程（`run_remote.py`/`handover.py` 的短连接）写，没有 WAL、没有统一的 busy_timeout，长事务（隐式事务未提交）阻塞别人。

崩溃后重启 daemon，4090 预检报 `native worker: 节点被其他 controller 占用`（`scheduler/native/worker.py` 约 480-495 行 `resilient_owner`，`fcntl.flock` 非阻塞失败后比较 `owner-session.json` 的 session）。远端有一个仍活着的 worker 进程持有 `owner.lock`，旧 controller 崩溃后没有回收。（该占用在这次复盘时可能是合法的另一个 controller，不要假设它是陈旧的。）

## 要做
1. 统一 sqlite 打开方式：在 `scheduler/native/` 新增（或放在已有公共模块，如 `common.py`）一个 `open_state(path, ...)`，所有对 `state.sqlite` 的连接都走它：`timeout` 至少 30 秒，`PRAGMA busy_timeout=30000`，`PRAGMA journal_mode=WAL`（已是 WAL 时不报错；若文件系统不支持 WAL，回退并记录一次告警），`PRAGMA synchronous=NORMAL`。替换 `controller.py:85`、`handover.py:94,104`、`run_remote.py:282`；只读的 `check_handover.py:29` 保持只读但加 busy_timeout。`cache.py` 的 index.sqlite 已有 60 秒，不动。
2. controller 的共享连接 `self.db`：所有读写都在 `self.lock`（或专用 `self.db_lock`）下进行，避免多线程同时用同一连接；写事务尽量短（读完立即结束，不让隐式事务跨越文件 IO 或 `export_finals` 的磁盘写）。查 `controller.py:376-400` 与 `export_finals` 的事务边界，修成“先 SELECT/INSERT 并 commit，再做文件导出”。
3. 对 `database is locked` 加有界重试：写一个小工具 `retry_locked(fn, attempts, base_delay)`，只重试 `sqlite3.OperationalError` 且消息含 `locked`/`busy`，指数退避，总等待不超过 60 秒；仍失败才抛出。关键路径（`finish`、`export_driver_result`、状态落盘）使用它。controller 不得因单次落盘失败直接退出：失败时记录基础设施事件（`infrastructure-events.jsonl` 已有写入入口，沿用）并让该作业按“证据缺失”处理，不拖垮整个 controller。
4. owner 占用诊断：`worker.py resilient_owner` 抛“节点被其他 controller 占用”时，错误信息里带上持有者信息（`owner-session.json` 的 session、generation、距上次心跳多久），让用户能区分“别人合法占用”与“陈旧 owner”。只加诊断，**不要**自动抢锁或杀进程；陈旧回收只在“持有进程已不存在”这种可验证条件下做，且本次不要求实现，若觉得安全可做则在 result.md 里说明，否则只提出建议。
5. 测试（放 `scheduler/tests/`，沿用现有测试风格，用 `python3 -m pytest scheduler/tests/<文件> -q` 或仓库现有方式运行）：
   - 两个连接，一个持写事务 sleep，另一个按新 `open_state` 写入：在 busy_timeout 内成功，不抛 locked。
   - `retry_locked` 对 locked 重试成功、对其他 sqlite 错误不重试、超时后抛出。
   - `export_driver_result` 在 controller 连接持有写锁几秒时仍成功。
   - 占用诊断消息包含 session 与心跳年龄。
   现有 `scheduler/tests/test_handover.py`、`test_durable.py`、`test_native_lifecycle.py`、`test_resilience.py` 必须仍通过。
6. 在 `scheduler/RESULTS.md` 或 `scheduler/README.md` 里按现有文风加一句运行约定：状态库统一 WAL + busy_timeout，不要直接 `sqlite3.connect(state.sqlite)`。

## 禁止
- 不要改调度语义、队列格式、`sessions.toml`、`nodes.conf`。
- 不要为“核对”到处算哈希；不要过度测试，上面几项测试通过且现有相关测试通过即可。
- 不写本机绝对路径进可提交文档。
- 不删除 `queue.json` 引用的文件。

## 交付
`agents/sched_sqlite_lock_20261124/result.md`：先写结论（改了什么、测试结果）、再写每处改动的文件:行号、再写未解决/建议项（例如陈旧 owner 回收）。中文，白话，先结论后细节。
