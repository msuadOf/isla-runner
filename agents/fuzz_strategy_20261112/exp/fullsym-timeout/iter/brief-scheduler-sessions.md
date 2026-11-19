# scheduler：按会话（session）配置可用节点，多个会话共用同一份公共配置

## 需求（用户 2026-11-19）
T1 会话（Claude 调度 isarch 路径合并）和 T2 会话（fuzzing，subagent）要能各自使用不同的服务器分配：例如 T1 只在本机跑，T2 在 4090 + preston 上跑；同时共用同一份公共配置（节点地址、核数、reserved_cores、优先级、权重、资源限制、QoS 等都只写一份，不复制）。

## 现状（读 `scheduler/README.md` 第 86–110 行、`scheduler/native/controller.py`、`scheduler/native/common.py`）
一个 daemon 加一个 owner 锁（同一节点不能被多个 controller 占用，**不得绕过 owner 锁，不得起第二个 daemon 抢节点**）。队列项可选 `"nodes":[...]` 白名单，全局 `--node` 缩小候选；`nodes.conf` 热重载；`queue.json`、`control.json` 热重载。T2 会话刚把 daemon 重启过（`--continue-on-timeout --continue-on-error`）。

## 方案（共用 daemon，会话配置文件 + 队列项带会话名）
1. 新增会话配置文件 `scheduler/sessions.toml`（TOML、热重载、解析失败保留上一次接受的配置并写 `reload-events.jsonl`），内容例：
   ```toml
   [sessions.default]          # 未声明会话的队列项
   nodes = ["public-Super-Server", "public-4090server", "preston"]
   [sessions.t1]
   nodes = ["public-Super-Server"]
   [sessions.t2]
   nodes = ["public-4090server", "preston"]
   # 可选：priority_boost / max_running 等，仅在需要时实现，不要凭空加数量上限
   ```
   节点名必须与 `nodes.conf` 的 `name` 完全一致，不一致则配置被拒绝并写事件。节点本身的属性只在 `nodes.conf` 写一份，会话配置只引用名字。无环境变量配置；CLI 入口可有 `--sessions-config`。
2. 队列项新增可选字段 `"session":"t2"`；提交助手（`scheduler/scripts/` 下现有提交入口与 Python 提交 API）加 `--session NAME` 参数。省略则用 `default`（旧行为不变）。
3. 派发规则：有效候选节点 = 队列项 `nodes`（若有）∩ 会话 `nodes`；队列项 `nodes` 与会话 `nodes` 无交集时**该项直接标为配置错误**（写明原因，不无限排队）；全局 `--node` 继续进一步缩小。沿用既有节点优先级、权重、核数/资源准入、冷却、skip_blocked_head 规则；不同会话之间互不阻塞（队首阻塞只在同一会话内计算，否则 T2 的 4090 排队会堵住 T1 的本机任务）——这是本任务的关键点，要写测试。
4. 状态与结果里记录 `session` 与实际 `node`；`status` 子命令可按 `--session` 过滤；提交时若会话名不在 `sessions.toml` 里：报错（不静默落入 default）。
5. 不要求取消、重启已有任务；已在队列里的旧项无 `session` 字段，视为 `default`。热重载生效，无需重启 daemon；若某处必须重启才生效，写明原因（daemon 使用启动时冻结的代码，新代码需热交接或重启，参照已合入的 hot handover 提交 `62408cf5`）。

## 验收
- TDD：先写失败测试（`scheduler/tests/`）：①会话 t1 的项只会派到本机；②会话 t2 的项只在 4090/preston 间选择，4090 优先；③项 `nodes` 与会话 `nodes` 无交集→配置错误；④T2 项在 4090 全满时不阻塞 T1 的本机项；⑤`sessions.toml` 热重载与非法配置保留旧值；⑥旧项无 session 视为 default；⑦会话里写了不存在的节点名→拒绝。
- `python3 -m pytest scheduler/tests -q` 全过。
- 文档：`scheduler/README.md` 新增「会话与节点分配」一节（含上面的例子与"为什么共用 daemon 而不是各起一个"）；`AGENTS.md` 不改（含用户未提交改动），把应加的一句话写在报告里由 Claude 处理。
- 不碰 `scheduler/nodes.conf`（用户的未提交改动）、不碰正在运行的 daemon 与 `scheduler/runtime/`；测试用临时目录。

## 约束
工作树 `.worktree/parent-sched-sessions-20261119`（父仓分支 `feat/scheduler-sessions-20261119`，基于 master）。Codex 实验一律本机直接运行、不用 scheduler。中文、先结论后例子汇报。单步 30 分钟无进展停下。提交到分支，不合入主线。
