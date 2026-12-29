"""Local process recovery, independent of Internet and tunnel availability."""

import argparse
from contextlib import contextmanager
import http.client
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time

from .windows_job import Job


@contextmanager
def exclusive(path):
    """Hold an OS-released lock even if the supervisor is terminated."""
    with path.open("a+b") as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            if not stream.read(1):
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def port_busy(port):
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def healthy(port, timeout=5):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", "/", headers={"User-Agent": "Notebook-Local-Supervisor/1.0"})
        response = connection.getresponse()
        response.read(1024)
        return response.status == 200 and response.getheader("Server", "").startswith("NotebookWorkflow/")
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def write_status(directory, state, child=None, **values):
    payload = {"state": state, "supervisor_pid": os.getpid(),
               "child_pid": child.pid if child else None, "updated_at": time.time(), **values}
    temporary = directory / "status.tmp"
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    # A Windows status reader can briefly deny replacement while its handle is open.
    for attempt in range(10):
        try:
            os.replace(temporary, directory / "status.json")
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(.025)


def stop_child(child):
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=15)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=15)


def relay(stream, logger):
    with stream:
        while chunk := stream.readline(4096):
            logger.info("%s", chunk.decode("utf-8", errors="replace").rstrip())


def supervise(command, directory, data_dir, port, *, interval=15, grace=90, failures=3, retry=10, timeout=5):
    """Only terminate our own child, never an unrelated occupant of the port."""
    directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("notebook-supervisor")
    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(directory / "supervisor.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.addHandler(handler)
    child = None
    job = None
    try:
        with exclusive(directory / "supervisor.lock"):
            delay = retry
            while True:
                if (directory / "shutdown").exists():
                    write_status(directory, "stopped")
                    return
                if (directory / "maintenance").exists():
                    write_status(directory, "maintenance")
                    time.sleep(interval)
                    continue
                # Never create an empty replacement, even after a drive disappears.
                if not all((data_dir / name).is_file() for name in ("installation.json", "workflow.sqlite3")):
                    logger.error("Data directory, identity or database missing; startup refused.")
                    write_status(directory, "blocked", reason="Required data files missing")
                    time.sleep(min(delay, 60))
                    delay = min(delay * 2, 60)
                    continue
                if port_busy(port):
                    logger.error("Port occupied; refusing to start a second notebook or stop its owner.")
                    write_status(directory, "blocked", reason="Port occupied")
                    time.sleep(min(delay, 60))
                    delay = min(delay * 2, 60)
                    continue
                logger.info("Starting notebook.")
                job = Job()
                child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         creationflags=(subprocess.CREATE_NO_WINDOW | 4) if os.name == "nt" else 0)
                job.assign(child)
                job.resume(child)
                reader = threading.Thread(target=relay, args=(child.stdout, logger), daemon=True)
                reader.start()
                started = time.monotonic()
                bad = 0
                while child.poll() is None:
                    if any((directory / name).exists() for name in ("maintenance", "shutdown")):
                        logger.info("Maintenance or launcher shutdown requested; stopping notebook.")
                        break
                    ready = healthy(port, timeout=timeout)
                    if ready:
                        bad = 0
                        delay = retry
                    elif time.monotonic() - started >= grace:
                        bad += 1
                    write_status(directory, "running" if ready else "starting" if bad == 0 else "unresponsive",
                                 child, failed_checks=bad)
                    if bad >= failures:
                        logger.error("Local HTTP checks failed; restarting notebook.")
                        break
                    time.sleep(interval)
                stop_child(child)
                # The Windows venv launcher can exit before its Python descendant.
                # Closing this generation's job also releases those descendants and the port.
                job.close()
                job = None
                reader.join(timeout=5)
                logger.info("Notebook stopped (exit %s).", child.returncode)
                child = None
                if (directory / "shutdown").exists():
                    write_status(directory, "stopped")
                    return
                write_status(directory, "retrying")
                time.sleep(delay)
                delay = min(delay * 2, 60)
    finally:
        stop_child(child)
        if job:
            job.close()
        logger.removeHandler(handler)
        handler.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--port", type=int, default=6767)
    args = parser.parse_args()
    command = [sys.executable, "-u", "-m", "notebook_workflow", "--port", str(args.port),
               "--data-dir", str(args.data_dir.resolve())]
    supervise(command, args.state_dir.resolve(), args.data_dir.resolve(), args.port)


if __name__ == "__main__":
    main()
