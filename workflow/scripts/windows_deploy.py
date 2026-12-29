"""Pinned Windows pull deployer. Install a copy outside the release and data trees."""
import contextlib
import datetime
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request

HERE = Path(__file__).resolve().parent
REPO = "MalekAlkashat/vurc-notebook-platform"
REPO_ID = 1415615993
WORKFLOW = 390495503
BRANCH = "refs/heads/main"
URL = f"https://github.com/{REPO}.git"
API = f"https://api.github.com/repos/{REPO}/actions"
LOCK = "notebook-renderer-poc/requirements.lock.txt"


def require(value, error):
    if not value:
        raise RuntimeError(error)


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")
    for attempt in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.1)


def run(args, *, cwd=HERE, timeout=120):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("NOTEBOOK_", "GH_", "GITHUB_", "GIT_", "PYTHON", "NODE_"))}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                            timeout=timeout, check=True)
    return result.stdout


def api(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "Notebook-Release-Check",
                                                      "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def approved(sha):
    runs = api(f"/workflows/{WORKFLOW}/runs?branch=main&event=push&head_sha={sha}&per_page=1")["workflow_runs"]
    if not runs:
        return False
    r = runs[0]
    if not (r["event"] == "push" and r["head_branch"] == "main" and r["head_sha"] == sha
            and r["workflow_id"] == WORKFLOW and r["head_repository"]["id"] == REPO_ID
            and r["repository"]["id"] == REPO_ID and r["status"] == "completed"
            and r["conclusion"] == "success"):
        return False
    jobs = api(f"/runs/{int(r['id'])}/attempts/{int(r['run_attempt'])}/jobs")["jobs"]
    return any(job["name"] == "Unit tests and JavaScript syntax" and job["conclusion"] == "success"
               and any(s["name"] == "Run quick checks" and s["conclusion"] == "success"
                       for s in job["steps"]) for job in jobs)


def call(port, path, data=None, cookie="", expected=200):
    origin = f"http://127.0.0.1:{port}"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        body = json.dumps(data).encode() if data is not None else None
        conn.request("POST" if body else "GET", path, body,
                     {"Cookie": cookie, "Origin": origin, "Content-Type": "application/json"})
        response = conn.getresponse()
        payload = response.read()
        require(response.status == expected and response.getheader("Server", "").startswith("NotebookWorkflow/"),
                "unexpected HTTP response at " + path)
        return payload, response.getheader("Set-Cookie", "").split(";")[0]
    finally:
        conn.close()


def probe(port, backup=False):
    call(port, "/")
    call(port, "/admin")
    call(port, "/api/board", expected=401)
    call(port, "/api/agent-index", expected=401)
    _, cookie = call(port, "/api/admin/login", {"username": os.environ["NOTEBOOK_ADMIN_USERNAME"],
                                                "password": os.environ["NOTEBOOK_ADMIN_PASSWORD"]})
    require(cookie, "missing admin session")

    def get(path):
        return json.loads(call(port, path, cookie=cookie)[0])

    try:
        require(get("/api/health")["ok"], "health probe failed")
        require(isinstance(get("/api/board")["board"]["logs"], list), "board unavailable")
        if backup:
            prior = get("/api/backups")
            require(prior["enabled"] and not prior["busy"], "backup unavailable or busy")
            call(port, "/api/backups", {}, cookie, 202)
            for _ in range(180):
                time.sleep(1)
                result = get("/api/backups")
                if not result["busy"]:
                    require(not result["error"] and result["snapshot"] and result["snapshot"] != prior["snapshot"],
                            "no new verified backup")
                    print(result["snapshot"])
                    return
            raise RuntimeError("backup timed out")
    finally:
        call(port, "/api/admin/logout", {}, cookie)


def smoke(root, node):
    sys.path[:0] = [str(root / "workflow"), str(root / "notebook-renderer-poc")]
    os.environ.update(NOTEBOOK_NODE=str(node), NOTEBOOK_DEVICE_ACCESS="1",
                      NOTEBOOK_ADMIN_USERNAME="test", NOTEBOOK_ADMIN_PASSWORD=secrets.token_hex(24))
    from notebook_workflow.server import WorkflowServer
    with tempfile.TemporaryDirectory() as tmp:
        with WorkflowServer(("127.0.0.1", 0), Path(tmp) / "test-data", mode="test") as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                probe(server.server_port)
            finally:
                server.shutdown()
                thread.join()


class Deployment:
    def __init__(self):
        self.cfg = read(HERE / "config.json")
        self.local = HERE.parent
        self.service = self.local / "service"
        self.active = HERE / "active.json"
        self.pending = HERE / "pending.json"
        self.rejected = HERE / "rejected.json"
        self.cache = HERE / "source.git"
        self.state = {}
        self.py = Path(sys.executable).with_name("python.exe")
        self.ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"

    def status(self, phase, **values):
        self.state.update(values, phase=phase, checked=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          active=read(self.active)["sha"])
        write(HERE / "status.json", self.state)
        if phase != "current":
            with (HERE / "events.jsonl").open("a", encoding="utf8") as stream:
                stream.write(json.dumps(self.state) + "\n")

    def git(self, *args):
        return run([self.cfg["git"], "--git-dir", self.cache, *args])

    def head(self):
        sha, ref = self.git("ls-remote", "--exit-code", URL, BRANCH).decode().split()
        require(ref == BRANCH and re.fullmatch("[0-9a-f]{40}", sha), "invalid main ref")
        return sha

    def stage(self, sha, prior):
        self.git("fetch", "--no-tags", URL, BRANCH + ":refs/heads/main")
        require(self.git("rev-parse", BRANCH).decode().strip() == sha, "main moved")
        self.git("merge-base", "--is-ancestor", prior, sha)
        protected = self.git("diff", "--name-only", self.cfg["baseline"], sha, "--",
                             LOCK, ".github/workflows/checks.yml", "scripts/check.sh")
        require(not protected, "CI definition or dependency lock changed. Review the server baseline.")
        raw = self.git("archive", "--format=tar", sha, "pitboard", "workflow", "notebook-renderer-poc")
        target = HERE / "releases" / sha[:16]
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            release = Path(tmp) / "app"
            with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
                require(all(m.isfile() or m.isdir() for m in archive), "links in release")
                archive.extractall(release, filter="data")
            node = self.cfg["node"]
            require(run([node, "--version"]).startswith(b"v24."), "expected Node 24")
            run([node, "scripts/assemble.mjs"], cwd=release / "pitboard")
            run([self.py, "-I", "-B", __file__, "smoke", release, node])
            if target.exists():
                require(tree_digest(release) == tree_digest(target), "release collision")
            else:
                release.rename(target)
        return {"sha": sha, "path": str(target)}

    def powershell(self, script, *args, timeout=150):
        return run([self.ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                    HERE / script, *args], timeout=timeout)

    def check(self, mode):
        return self.powershell("probe.ps1", mode, timeout=260).decode().strip()

    def available(self):
        if any(p.exists() for p in (HERE / "pause", self.service / "shutdown", self.service / "maintenance")):
            return False
        service = read(self.service / "status.json")
        if service["state"] != "running" or abs(time.time() - service["updated_at"]) > 60:
            return False
        db = self.local / "data-pitboard/workflow.sqlite3"
        with contextlib.closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            return not conn.execute("SELECT 1 FROM jobs WHERE status IN ('queued','running')").fetchone()

    def switch(self, release, *, recovering=False):
        old = read(self.service / "status.json")["supervisor_pid"]
        write(self.active, release)
        self.powershell("resume.ps1" if recovering else "restart.ps1", "-StateDir", self.service)
        for _ in range(90):
            time.sleep(1)
            state = read(self.service / "status.json")
            if state["state"] == "running" and state["supervisor_pid"] != old:
                require((HERE / "launched.txt").read_text().strip() == release["sha"], "wrong launcher release")
                self.check("health")
                return
        raise RuntimeError("new supervisor unhealthy")

    def recover(self):
        record = read(self.pending)
        prior = record["prior"]
        write(self.active, prior)
        write(self.rejected, record["candidate"])
        self.status("recovering", candidate=record["candidate"]["sha"])
        self.switch(prior, recovering=True)
        self.pending.unlink()
        self.status("rolled-back")

    def deploy(self, prior, candidate):
        write(self.pending, {"prior": prior, "candidate": candidate})
        try:
            self.switch(candidate)
        except Exception as error:
            self.state["failure"] = type(error).__name__ + " line " + str(last_line(error))
            self.recover()
            return
        write(HERE / "previous.json", prior)
        self.pending.unlink()
        self.status("deployed")
        write(HERE / "last-success.json", self.state)

    def poll(self):
        if (HERE / "pause").exists() or (self.service / "maintenance").exists():
            return self.status("paused")
        if self.pending.exists():
            return self.recover()
        prior = read(self.active)
        if not self.cache.exists():
            run([self.cfg["git"], "init", "--bare", self.cache])
        sha = self.head()
        self.state["candidate"] = sha
        if sha == prior["sha"]:
            return self.status("current")
        if self.rejected.exists() and read(self.rejected)["sha"] == sha:
            return self.status("quarantined")
        if not approved(sha):
            return self.status("waiting-for-green-ci")
        if not self.available():
            return self.status("deferred")
        self.status("staging")
        candidate = self.stage(sha, prior["sha"])
        if (HERE / "dry-run").exists():
            return self.status("rehearsed")
        self.status("backing-up")
        self.state["snapshot"] = self.check("backup")
        if not self.available() or self.head() != sha or not approved(sha) or not self.available():
            return self.status("deferred")
        self.status("deploying")
        self.deploy(prior, candidate)


def tree_digest(path):
    return {p.relative_to(path): hashlib.sha256(p.read_bytes()).digest()
            for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def main():
    if sys.argv[1:2] == ["smoke"]:
        return smoke(Path(sys.argv[2]), sys.argv[3])
    if sys.argv[1:2] == ["probe"]:
        return probe(6767, sys.argv[2] == "backup")
    import msvcrt
    with (HERE / "deploy.lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return
        deploy = Deployment()
        try:
            deploy.poll()
        except Exception as exc:
            step = deploy.state.get("phase", "poll")
            deploy.status("error", step=step, reason=str(exc)[:350] if type(exc) == RuntimeError
                          else type(exc).__name__ + " line " + str(last_line(exc)))
            raise


def last_line(error):
    import traceback
    return traceback.extract_tb(error.__traceback__)[-1].lineno


if __name__ == "__main__":
    main()
