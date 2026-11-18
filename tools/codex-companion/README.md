# tools/codex-companion

仓库自带的 Codex 调用工具：官方插件 `openai-codex/codex` 1.0.6 的脚本，加上本机补丁。官方插件已卸载，调用方法见 `.claude/skills/use-codex/SKILL.md`，依据与历史见根目录 `USE_CODEX.md`。

## 相对官方 1.0.6 的本机改动

| 文件 | 改动 |
| --- | --- |
| `scripts/codex-companion.mjs` | `task` 增加 `--resume-thread`、`--resume-job`；新增 `steer` 子命令 |
| `scripts/lib/codex.mjs` | 新增 `steerAppServerTurn`；线程启动/续接参数里设审批 never、关闭交互特性、写入“无人值守”约定（`CODEX_ALLOW_ASK=1` 取消） |
| `scripts/lib/app-server-ws-bridge.mjs`（新增）、`scripts/lib/app-server.mjs` | 连托管 app-server 的 WebSocket 桥接；`CODEX_COMPANION_SOCK` 可换套接字 |
| `scripts/lib/broker-lifecycle.mjs`、`scripts/app-server-broker.mjs` | 全机固定一个 broker；会话结束不关；broker 对 `turn/steer` 放行 |
| `scripts/lib/state.mjs` | 任务状态放 `~/.codex-companion/state`（`CODEX_COMPANION_DATA` 可覆盖），不依赖插件数据目录 |

已删除只给插件挂钩用的 `session-lifecycle-hook.mjs`、`stop-review-gate-hook.mjs`；`.claude-plugin/plugin.json` 保留，`app-server.mjs` 启动时要读它的版本号（不是插件安装文件）。`prompts/`、`schemas/` 供 `review` 子命令使用，保留。
