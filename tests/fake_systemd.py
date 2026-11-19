#!/usr/bin/env python3
"""在单元测试中启动进程组并模拟 systemd 用户服务的生命周期。"""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def active(pid):
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
        return stat.rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def main():
    args = sys.argv[1:]
    root = Path(os.environ["FAKE_SYSTEMD_STATE"])
    if Path(sys.argv[0]).name == "systemd-run":
        unit = next(arg.split("=", 1)[1] for arg in args if arg.startswith("--unit="))
        marker = root / f"{unit}.pid"
        command = args[args.index("--") + 1:]
        with (root / f"{unit}.log").open("ab") as log:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                     stderr=log, start_new_session=True)
        marker.write_text(str(child.pid))
        description = next(arg.split("=", 2)[2] for arg in args if arg.startswith("--property=Description="))
        marker.with_suffix(".description").write_text(description)
        return 0

    unit = args[-1].removesuffix(".service")
    marker = root / f"{unit}.pid"
    pid = int(marker.read_text()) if marker.exists() else 0
    running = pid and active(pid)
    if "show" in args:
        print(f"ActiveState={'active' if running else 'inactive'}")
        if running:
            print(f"Description={marker.with_suffix('.description').read_text()}")
    if "stop" in args and running:
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + 4
        while active(pid) and time.monotonic() < deadline:
            time.sleep(0.02)
        if active(pid):
            os.killpg(pid, signal.SIGKILL)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
