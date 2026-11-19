"""用假 companion 验证监督器的公开命令与恢复路径。"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest


PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts/codex_supervisor.py"
FAKE_COMPANION = Path(__file__).with_name("fake_codex_companion.py")
THREAD = "ca334455-6677-4899-aabb-ccddeeff0011"


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "state"
        self.fake = self.root / "fake"
        self.fake.mkdir()
        self.brief = self.root / "brief.md"
        self.brief.write_text("测试简报\n")
        self.env = dict(os.environ, CODEX_SUPERVISOR_HOME=str(self.state),
                        FAKE_CODEX_STATE=str(self.fake))
        # 用模拟 systemd 启动服务，测试无需用户 systemd 会话。
        current = self.root / "systemd"
        current.mkdir()
        shim = Path(__file__).with_name("fake_systemd.py")
        for name in ("systemd-run", "systemctl"):
            (current / name).symlink_to(shim)
        self.env.update(PATH=f"{current}:{self.env['PATH']}", FAKE_SYSTEMD_STATE=str(current))

    def command(self, *args, **kwargs):
        return subprocess.run([sys.executable, SCRIPT, *args], env=self.env,
                              capture_output=True, text=True, timeout=8, **kwargs)

    def start(self, mode, *extra, expected=0):
        (self.fake / "mode").write_text(mode)
        result = self.command("start", "--name", "probe", "--brief", str(self.brief),
                              "--companion", str(FAKE_COMPANION), "--read-only",
                              "--poll-seconds", "0.1", "--cooldown-min", "0", *extra)
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected == 0:
            self.addCleanup(self.command, "stop", "probe")
        return result

    def record(self, path):
        return json.loads(path.read_text())

    def job(self):
        return self.record(self.state / "jobs/probe.json")

    def until(self, predicate):
        deadline = time.monotonic() + 7
        while time.monotonic() < deadline:
            result = predicate()
            if result:
                return result
            time.sleep(0.03)
        self.fail("等待状态变化超时")

    def companion_jobs(self):
        jobs = []
        for path in self.fake.glob("*.json"):
            try:
                jobs.append(self.record(path))
            except (FileNotFoundError, ValueError):
                continue
        return sorted(jobs, key=lambda job: "--resume-thread" in job["args"])

    def events(self):
        return [json.loads(line)["event"] for line in
                (self.state / "events.log").read_text().splitlines()]

    def done(self):
        result = self.command("wait", "probe")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("完成。提交 abc1234", result.stdout)
        return self.record(self.state / "done/probe.json")

    def assert_resumed(self):
        first, second = self.companion_jobs()
        self.assertIn("--fresh", first["args"])
        self.assertIn("--resume-thread", second["args"])
        self.assertIn(THREAD, second["args"])
        self.assertIn("gpt-6.2-sol", second["args"])
        self.assertIn("high", second["args"])
        self.assertNotIn("--write", second["args"])
        return second

    def test_missing_thread_cancel_and_resume(self):
        self.start("vanish")
        self.assertEqual(self.done()["resumes"], 1)
        second = self.assert_resumed()
        self.assertEqual(second["args"][-1], self.companion_jobs()[0]["args"][-1])
        self.assertEqual(len((self.fake / "cancels").read_text().splitlines()), 1)
        self.assertIn("stalled", self.events())

    def test_question_continues_and_keeps_parameters(self):
        self.start("question")
        self.assertEqual(self.done()["resumes"], 1)
        self.assertIn("不要向用户提问", self.assert_resumed()["args"][-1])

    def test_completion_event_and_wait_on_existing_marker(self):
        self.start("ok")
        done = self.done()
        self.assertEqual(done["status"], "completed")
        self.assertEqual(done["commits"], ["abc1234"])
        self.assertTrue(Path(done["log"]).is_file())
        self.assertEqual(self.events().count("completed"), 1)
        self.assertEqual(self.command("wait", "probe").returncode, 0)
        self.assertIn("完成。提交 abc1234", self.command("_session-start").stdout)
        self.assertEqual(self.command("_session-start").stdout, "")

    def test_kill_and_start_adopts_without_duplicate_fresh_task(self):
        self.start("takeover")
        self.until(self.companion_jobs)
        self.start("takeover")
        self.assertEqual(len(self.companion_jobs()), 1)
        pid_file = self.root / "systemd/codex-sup-probe.pid"
        os.kill(int(pid_file.read_text()), signal.SIGKILL)
        self.until(lambda: "stalled" in self.command("status").stdout)
        self.start("takeover")
        self.assertEqual(self.done()["resumes"], 1)
        self.assert_resumed()
        self.assertIn("recovered", self.events())

    def test_stale_limit_marks_failure_and_wakes_waiter(self):
        self.start("stale", "--stale-min", "0.01", "--max-resume", "0")
        result = self.command("wait", "probe")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(self.record(self.state / "done/probe.json")["status"], "failed")
        self.assertIn("stalled", self.events())
        self.assertIn("failed", self.events())

    def test_reconnect_exhausted_marks_failure_without_waiting_for_stale(self):
        self.start("exhausted", "--max-resume", "0")
        result = self.command("wait", "probe")
        self.assertEqual(result.returncode, 1)
        self.assertIn("断流重连已用尽（5/5）", result.stdout)

    def test_first_turn_can_be_steered_and_stopped(self):
        self.start("steer")
        self.until(self.companion_jobs)
        self.assertEqual(self.command("steer", "probe", "追加内容").returncode, 0)
        self.until(lambda: (self.fake / "steered").exists())
        self.assertEqual((self.fake / "steered").read_text(), "追加内容")
        self.assertEqual(self.command("stop", "probe").returncode, 0)
        self.assertEqual(self.record(self.state / "done/probe.json")["status"], "stopped")


    def test_steer_after_resume_restarts_with_instruction(self):
        self.start("steer-resumed", "--resume-thread", THREAD)
        self.until(self.companion_jobs)
        self.assertEqual(self.command("steer", "probe", "追加内容").returncode, 0)
        self.assertEqual(self.done()["resumes"], 1)
        self.assertFalse((self.fake / "steered").exists())
        first, second = sorted(self.companion_jobs(), key=lambda job: "追加内容" in job["args"][-1])
        self.assertEqual(first["status"], "cancelled")
        self.assertIn(THREAD, second["args"])
        self.assertIn("追加内容", second["args"][-1])


if __name__ == "__main__":
    unittest.main()
