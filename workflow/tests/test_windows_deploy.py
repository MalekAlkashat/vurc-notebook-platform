"""Release gate and rollback tests with synthetic pointers and no network."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location("deploy", Path(__file__).parents[1] / "scripts/windows_deploy.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        here = Path(self.tmp.name)
        self.enterContext(patch.object(cd, "HERE", here))
        cd.write(here / "config.json", {})
        with patch.dict("os.environ", SystemRoot=str(here)):
            self.deploy = cd.Deployment()
        d = self.deploy
        d.cache.mkdir()
        self.old = {"sha": "a" * 40, "path": "release-a"}
        self.new = {"sha": "b" * 40, "path": "release-b"}
        cd.write(d.active, self.old)
        d.head = Mock(return_value=self.new["sha"])
        d.stage = Mock(return_value=self.new)
        d.available = Mock(return_value=True)
        d.check = Mock(return_value="backup")
        d.switch = Mock(side_effect=lambda release, **kw: cd.write(d.active, release))

    def test_run_and_job_must_match(self):
        sha = self.new["sha"]
        job = dict(name="Unit tests and JavaScript syntax", conclusion="success",
                   steps=[dict(name="Run quick checks", conclusion="success")])
        run = dict(id=1, run_attempt=1, workflow_id=cd.WORKFLOW, head_sha=sha,
                   head_repository=dict(id=cd.REPO_ID), repository=dict(id=cd.REPO_ID),
                   event="push", head_branch="main", status="completed", conclusion="success")
        with patch.object(cd, "api", side_effect=lambda path: dict(workflow_runs=[run], jobs=[job])):
            self.assertTrue(cd.approved(sha))
            self.assertFalse(cd.approved(self.old["sha"]))
            for key, value in (("head_branch", "dev"), ("event", "pull_request"),
                               ("status", "queued"), ("conclusion", "failure"),
                               ("head_repository", {"id": 1}), ("workflow_id", 2)):
                with patch.dict(run, {key: value}):
                    self.assertFalse(cd.approved(sha))
            job["steps"][0]["conclusion"] = "skipped"
            self.assertFalse(cd.approved(sha))

    def test_no_change_skips_build(self):
        self.deploy.head.return_value = self.old["sha"]
        self.deploy.poll()
        self.deploy.stage.assert_not_called()

    @patch.object(cd, "approved", return_value=False)
    def test_no_deployment_without_success(self, _):
        self.deploy.poll()
        self.deploy.stage.assert_not_called()
        self.deploy.switch.assert_not_called()

    @patch.object(cd, "approved", return_value=True)
    def test_pause_busy_dry_run(self, _):
        d = self.deploy
        pause = cd.HERE / "pause"
        pause.touch()
        d.poll()
        d.head.assert_not_called()
        pause.unlink()
        d.available.return_value = False
        d.poll()
        d.stage.assert_not_called()
        d.available.return_value = True
        (cd.HERE / "dry-run").touch()
        d.poll()
        d.stage.assert_called_once()
        d.check.assert_not_called()
        d.switch.assert_not_called()

    @patch.object(cd, "approved", return_value=True)
    def test_head_changed_during_build(self, _):
        d = self.deploy
        d.head.side_effect = [self.new["sha"], "c" * 40]
        d.poll()
        d.switch.assert_not_called()

    @patch.object(cd, "approved", return_value=True)
    def test_failed_backup_keeps_old_release(self, _):
        self.deploy.check.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            self.deploy.poll()
        self.deploy.switch.assert_not_called()
        self.assertEqual(cd.read(self.deploy.active), self.old)

    @patch.object(cd, "approved", return_value=True)
    def test_healthy_deployment_keeps_previous(self, _):
        self.deploy.poll()
        self.assertEqual(cd.read(self.deploy.active), self.new)
        self.assertEqual(cd.read(cd.HERE / "previous.json"), self.old)
        self.assertFalse(self.deploy.pending.exists())

    @patch.object(cd, "approved", return_value=True)
    def test_failed_launch_rolls_back_once(self, _):
        d = self.deploy
        def launch(release, **kw):
            cd.write(d.active, release)
            if release == self.new:
                raise RuntimeError("unhealthy")
        d.switch.side_effect = launch
        d.poll()
        self.assertEqual(cd.read(d.active), self.old)
        self.assertEqual(cd.read(d.rejected), self.new)
        self.assertFalse(d.pending.exists())
        d.poll()
        self.assertEqual(d.switch.call_count, 2)
        self.assertEqual(d.state["phase"], "quarantined")

    def test_interruption_recovery_precedes_network(self):
        d = self.deploy
        cd.write(d.pending, {"prior": self.old, "candidate": self.new})
        cd.write(d.active, self.new)
        d.poll()
        self.assertEqual(cd.read(d.active), self.old)
        d.head.assert_not_called()
