# Codex 插件本机补丁

针对 `openai-codex/codex 1.0.6`（Claude Code 插件）的本机改动，作为本仓库资产由 git 保管；插件升级会覆盖这些文件，重新运行 `./apply.sh` 即可。

## 解决的问题
以前每个工作目录各起一个 broker 和 `codex app-server`，连接检查偶发超时又会另起，旧的成为孤儿（一度积到 24 个）；续接已结束的会话还碰到过 `already has an active writer`。

## 改动（详见 `changes.diff`）
- `files/lib/app-server-ws-bridge.mjs`（新增）：本机常驻的托管 app-server（`codex app-server --managed-daemon`）的 unix 套接字讲 WebSocket，`codex app-server proxy` 只转发原始字节；此脚本自己完成握手与分帧，对外仍是按行 JSON。
- `files/lib/app-server.mjs`：不再运行 `codex app-server`，改为启动上述桥接脚本，接入已有守护进程。
- `files/lib/broker-lifecycle.mjs`：全机固定一个 broker（状态放 `state/_shared-broker/`）；复用检查放宽（进程还活着最多等 5×2 秒）；创建时加互斥锁。
- `files/session-lifecycle-hook.mjs`：会话结束不再关闭共享 broker，只清理本会话任务记录。

## 验证（2026-11-16）
只读小任务返回正常，且没有新增 `codex app-server` 进程。长任务、续接已结束会话、写文件任务尚未在新链路上验证。

## 使用
```bash
tools/codex-plugin-patch/apply.sh
```
注意：`codex-companion.mjs` 里另有 2026-11-12 的本机改动（备份 `codex-companion.mjs.orig-20261112`），不在本目录，重装插件时需另行处理。
