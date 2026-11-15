#!/usr/bin/env bash
# 把本目录 files/ 里的 Codex 插件补丁装进本机插件目录（先备份原文件为 *.orig-<日期>）。
# 适用插件版本：openai-codex/codex 1.0.6。插件升级后会被覆盖，重新运行本脚本即可。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:-$HOME/.claude/plugins/cache/openai-codex/codex/1.0.6/scripts}"
stamp="$(date +%Y%m%d)"
[ -d "$dest" ] || { echo "插件目录不存在：$dest" >&2; exit 1; }
cd "$here/files"
find . -type f | while read -r f; do
  if [ -f "$dest/$f" ] && [ ! -f "$dest/$f.orig-$stamp" ] && ! cmp -s "$f" "$dest/$f"; then
    cp "$dest/$f" "$dest/$f.orig-$stamp"
  fi
  install -D -m 644 "$f" "$dest/$f"
  echo "已安装 $f"
done
for f in lib/broker-lifecycle.mjs lib/app-server.mjs lib/app-server-ws-bridge.mjs session-lifecycle-hook.mjs; do node --check "$dest/$f"; done
echo "完成；新启动的 Codex 任务才会走新链路，已在运行的不受影响。"
