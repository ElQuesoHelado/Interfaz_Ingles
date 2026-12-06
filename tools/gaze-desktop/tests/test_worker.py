"""Real worker protocol without opening or simulating a webcam."""
import json
import os
import select
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


class WorkerTests(unittest.TestCase):
    def test_startup_invalid_camera_and_clean_shutdown(self):
        read_fd, write_fd = os.pipe()
        with subprocess.Popen([str(HERE / ".venv/bin/python"), str(HERE / "engine.py"), "--events-fd", str(write_fd)],
                              stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              text=True, pass_fds=(write_fd,)) as process:
            os.close(write_fd)
            with os.fdopen(read_fd) as events:
                # Read buffered lines directly after ready (startup emits three).
                self.assertTrue(select.select([events], [], [], 15)[0], "Worker did not start")
                ready = json.loads(events.readline())
                self.assertEqual(ready["type"], "ready")
                self.assertEqual(json.loads(events.readline())["type"], "devices")
                self.assertEqual(json.loads(events.readline())["type"], "profiles")
                process.stdin.write(json.dumps(dict(command="start", camera_id="/not-a-camera", context={}, width=1280, height=720)) + "\n")
                process.stdin.flush()
                self.assertEqual(json.loads(events.readline())["type"], "stopped")
                error = json.loads(events.readline())
                self.assertEqual(error["type"], "error")
                process.stdin.write('{"command":"quit"}\n')
                process.stdin.flush()
                process.communicate(timeout=10)
                self.assertEqual(process.returncode, 0)


if __name__ == "__main__":
    unittest.main()
