"""为本机监督脚本启动和检查 systemd 用户服务。"""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def launch_unit(unit, command, *, cwd, env, properties):
    args = ["systemd-run", "--user", f"--unit={unit}", "--collect", "--quiet",
            "--service-type=exec", "--expand-environment=no", f"--working-directory={cwd}"]
    args.extend(f"--setenv={key}={value}" for key, value in env.items())
    args.extend(f"--property={part}" for part in properties)
    result = subprocess.run([*args, "--", *command], capture_output=True, text=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"systemd-run 退出码 {result.returncode}")


def unit_state(unit, owner=None):
    result = subprocess.run(["systemctl", "--user", "show", "--property=ActiveState,Description",
                             f"{unit}.service"], capture_output=True, text=True, timeout=8)
    if result.returncode and not result.stdout.strip():
        raise RuntimeError(result.stderr.strip() or f"systemctl 退出码 {result.returncode}")
    properties = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    state = properties.get("ActiveState", "inactive")
    if owner and state not in {"inactive", "failed"} and properties.get("Description") != owner:
        raise RuntimeError(f"{unit}.service 属于另一任务登记")
    return state


def iso(timestamp=None):
    return datetime.fromtimestamp(timestamp if timestamp is not None else time.time(),
                                  timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def write_json(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        temp = Path(handle.name)
        try:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


@contextmanager
def lock(path, blocking=True):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("a") as handle:
        mode = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(handle, mode)
        yield


def stop_unit(unit):
    result = subprocess.run(["systemctl", "--user", "stop", f"{unit}.service"],
                            capture_output=True, text=True, timeout=40)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"systemctl stop 退出码 {result.returncode}")


def exec_property(command):
    # systemd 单独解析 Exec* 属性，":" 禁用美元变量替换，"%%" 保留百分号。
    words = [json.dumps(str(arg).replace("%", "%%"), ensure_ascii=False) for arg in command]
    return ":" + " ".join(words)
