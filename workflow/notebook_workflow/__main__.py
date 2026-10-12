"""Run the local TEST ONLY workflow server."""

import argparse
from pathlib import Path

from .server import WorkflowServer


def main():
    parser = argparse.ArgumentParser(description="Local TEST ONLY notebook workflow")
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / ".data",
                        help="Private source and rendering data directory (default: workflow/.data)")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    server = WorkflowServer(("127.0.0.1", args.port), args.data_dir)
    port = server.server_address[1]
    print(f"TEST ONLY notebook workbench: http://127.0.0.1:{port}", flush=True)
    print("Self-declared student names; no authentication. Keep this server on your own computer.", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
