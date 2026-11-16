#!/usr/bin/env bash
# 启动专用的 app-server（与 Codex 桌面应用共用的托管守护进程分开），幂等。
# 这样 skill 开出的会话不会出现在桌面应用里，也不会给它发通知。
set -euo pipefail
sock="${CODEX_COMPANION_SOCK:-$HOME/.codex-companion/app-server.sock}"
mkdir -p "$(dirname "$sock")" && chmod 700 "$(dirname "$sock")"
if [ -S "$sock" ] && systemctl --user is-active --quiet codex-companion-app-server.service 2>/dev/null; then
  exit 0
fi
rm -f "$sock"
systemd-run --user --quiet --unit=codex-companion-app-server --collect \
  -p Restart=on-failure \
  codex app-server --listen "unix://$sock" >/dev/null
for _ in $(seq 1 50); do
  [ -S "$sock" ] && exit 0
  sleep 0.2
done
echo "专用 app-server 未能在 10 秒内就绪：$sock" >&2
exit 1
