#!/bin/sh
# Claude Code SessionStart 入口。读取本机事件，并记住本次已展示的位置。
set -eu
script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$script_dir/codex_supervisor.py" _session-start
