"""Recovery tests use a disposable HTTP child, never real notebook records."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from notebook_workflow.backup import BackupManager
from notebook_workflow.supervisor import exclusive


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        self.data = self.root / "data"
        self.data.mkdir()
        for name in ("installation.json", "workflow.sqlite3"):
            (self.data / name).write_bytes(b"fictional-preserved-bytes")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.fixture = self.root / "child.py"
        self.fixture.write_text('''import http.server, pathlib, sys, time
class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "NotebookWorkflow/fixture"
    def do_GET(self):
        if pathlib.Path(sys.argv[2]).exists(): time.sleep(10)
        self.send_response(200)
        self.end_headers()
    def log_message(self, *args): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
''', encoding="utf-8")
        self.process = None

    def start(self, delay_assignment=False):
        command = [sys.executable, str(self.fixture), str(self.port), str(self.root / "hang")]
        source = ("from pathlib import Path; from notebook_workflow.supervisor import supervise; "
                  f"supervise({command!r}, Path({str(self.state)!r}), Path({str(self.data)!r}), "
                  f"{self.port}, interval=.1, grace=2, failures=2, retry=.1, timeout=.2)")
        if delay_assignment:
            # Force the old race: a running venv launcher could spawn Python before
            # job assignment. Suspended creation must keep descendants owned.
            source = ("import time; from notebook_workflow.windows_job import Job; original = Job.assign; "
                      "Job.assign = lambda job, process: (time.sleep(.5), original(job, process))[-1]; " + source)
        self.process = subprocess.Popen([sys.executable, "-c", source], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def wait_status(self, state, different_pid=None):
        states = (state,) if isinstance(state, str) else state
        end = time.monotonic() + 12
        while time.monotonic() < end:
            try:
                value = json.loads((self.state / "status.json").read_text())
                if value["state"] in states and (different_pid is None or value["child_pid"] is not None and value["child_pid"] != different_pid):
                    return value
            except (OSError, ValueError):
                pass
            time.sleep(.05)
        self.fail(f"Supervisor did not reach {state}")

    def tearDown(self):
        if self.process:
            # Wait for the supervisor itself to release its lock. On Windows
            # terminating only the venv launcher can leave the child running.
            if self.process.poll() is None:
                (self.state / "shutdown").touch()
                self.wait_status("stopped")
            self.process.wait(timeout=10)
        self.temp.cleanup()

    @unittest.skipUnless(os.name == "nt", "Windows status publication")
    def test_status_writer_retries_transient_reader_lock(self):
        from notebook_workflow.supervisor import write_status
        replace = os.replace
        with patch("notebook_workflow.supervisor.os.replace", side_effect=[PermissionError(), None]) as move:
            write_status(self.state, "running")
            self.assertEqual(move.call_count, 2)
        replace(self.state / "status.tmp", self.state / "status.json")
        self.assertEqual(json.loads((self.state / "status.json").read_text())["state"], "running")

    def test_crash_restarts_child_and_preserves_data(self):
        self.start(delay_assignment=True)
        first = self.wait_status("running")["child_pid"]
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(first), "/F"], check=True, stdout=subprocess.DEVNULL)
        else:
            import signal
            os.kill(first, signal.SIGTERM)
        self.wait_status("running", different_pid=first)
        self.assertEqual((self.data / "workflow.sqlite3").read_bytes(), b"fictional-preserved-bytes")

    def test_unresponsive_child_restarts_and_recovers(self):
        self.start()
        first = self.wait_status("running")["child_pid"]
        (self.root / "hang").touch()
        self.wait_status("unresponsive")
        self.wait_status(("starting", "unresponsive"), different_pid=first)
        (self.root / "hang").unlink()
        self.wait_status("running", different_pid=first)

    def test_maintenance_pauses_until_removed(self):
        self.start()
        first = self.wait_status("running")["child_pid"]
        (self.state / "maintenance").touch()
        self.wait_status("maintenance")
        (self.state / "maintenance").unlink()
        self.wait_status("running", different_pid=first)

    def test_missing_data_never_initializes_replacement(self):
        (self.data / "workflow.sqlite3").unlink()
        self.start()
        self.wait_status("blocked")
        self.assertFalse((self.data / "workflow.sqlite3").exists())

    def test_requested_shutdown_releases_child_and_exits_launcher(self):
        from notebook_workflow.supervisor import port_busy
        self.start()
        self.wait_status("running")
        (self.state / "shutdown").touch()
        self.wait_status("stopped")
        self.assertEqual(self.process.wait(timeout=10), 0)
        self.assertFalse(port_busy(self.port))

    def test_occupied_port_is_not_stopped(self):
        with socket.socket() as occupant:
            occupant.bind(("127.0.0.1", self.port))
            occupant.listen()
            self.start()
            self.assertEqual(self.wait_status("blocked")["reason"], "Port occupied")

    def test_duplicate_supervisor_cannot_acquire_lock(self):
        with exclusive(self.state / "supervisor.lock"):
            self.start()
            self.assertNotEqual(self.process.wait(timeout=10), 0)

    @unittest.skipUnless(os.name == "nt", "Windows job ownership")
    def test_supervisor_death_also_stops_owned_child(self):
        from notebook_workflow.supervisor import port_busy
        self.start()
        self.wait_status("running")
        self.process.kill()
        self.process.wait(timeout=10)
        end = time.monotonic() + 5
        while port_busy(self.port) and time.monotonic() < end:
            time.sleep(.1)
        self.assertFalse(port_busy(self.port))

    def test_backup_failure_retries_without_waiting_an_hour(self):
        manager = object.__new__(BackupManager)
        manager.stop_event = Mock()
        manager.stop_event.is_set.side_effect = [False, False, True]
        manager.run = Mock()
        manager.status = Mock(return_value={"error": "unavailable"})
        with patch("notebook_workflow.backup.time.monotonic", return_value=0):
            manager._schedule()
        self.assertEqual(manager.run.call_count, 2)
        self.assertEqual([call.args[0] for call in manager.stop_event.wait.call_args_list], [60, 60])

    def test_successful_backups_remain_hourly(self):
        manager = object.__new__(BackupManager)
        manager.stop_event = Mock()
        manager.stop_event.is_set.side_effect = [False, False, True]
        manager.run = Mock()
        manager.status = Mock(return_value={"error": None})
        with patch("notebook_workflow.backup.time.monotonic", return_value=0):
            manager._schedule()
        self.assertEqual(manager.run.call_count, 1)

    @unittest.skipUnless(os.name == "nt", "OneDrive Windows read-only attributes")
    def test_backup_retention_handles_readonly_directories(self):
        import stat
        from notebook_workflow.backup import remove_tree
        snapshot = self.root / "old-snapshot"
        folder = snapshot / "assets"
        folder.mkdir(parents=True)
        original = folder / "fixture.txt"
        original.write_bytes(b"fictional attachment")
        os.chmod(original, stat.S_IREAD)
        os.chmod(folder, stat.S_IREAD)
        remove_tree(snapshot, self.root)
        self.assertFalse(snapshot.exists())
