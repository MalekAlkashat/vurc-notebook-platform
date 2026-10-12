"""Download a pinned compiler into this project, without a system install."""

import hashlib
import json
from pathlib import Path
import platform
import shutil
import tarfile
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/tectonic-typesetting/tectonic/releases/download/tectonic%400.17.0/tectonic-0.17.0-aarch64-apple-darwin.tar.gz"
SHA = "a3f1cac7c5678f01661a92212f58480ae3b0634115d880dbc59e2953ded45667"


def main():
    binary = ROOT / ".runtime/bin/tectonic"
    if binary.exists():
        return
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise SystemExit("This bootstrap supports Apple Silicon macOS. Install Tectonic 0.17.0 locally and set NOTEBOOK_TECTONIC on other systems.")
    runtime = ROOT / ".runtime"; runtime.mkdir(exist_ok=True)
    archive = runtime / "tectonic-0.17.0.tar.gz"
    urllib.request.urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise SystemExit("Compiler archive checksum mismatch")
    with tarfile.open(archive) as package:
        member = next(m for m in package.getmembers() if Path(m.name).name == "tectonic" and m.isfile())
        binary.parent.mkdir(exist_ok=True)
        with package.extractfile(member) as source, binary.open("wb") as destination:
            shutil.copyfileobj(source, destination)
    binary.chmod(0o755)
    (runtime / "provenance.json").write_text(json.dumps({"version": "0.17.0", "url": URL, "sha256": SHA}, indent=2))
    archive.unlink()


if __name__ == "__main__":
    main()
