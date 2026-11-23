"""Run a team notebook, initialize an identity, or verify and restore a backup."""

import argparse
import json
import os
from pathlib import Path

from .server import WorkflowServer


def main():
    parser = argparse.ArgumentParser(description="Engineering notebook server and recovery")
    parser.add_argument("--data-dir", type=Path, default=os.environ.get("NOTEBOOK_DATA_DIR", Path(__file__).resolve().parents[1] / ".data"),
                        help="Private source and rendering data directory (default: workflow/.data)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mode", choices=("test", "team"), default=os.environ.get("NOTEBOOK_MODE"))
    parser.add_argument("--team-id", default=os.environ.get("NOTEBOOK_TEAM_ID"))
    parser.add_argument("--team-name", default=os.environ.get("NOTEBOOK_TEAM_NAME"))
    parser.add_argument("--backup-dir", type=Path, default=os.environ.get("NOTEBOOK_BACKUP_DIR"))
    parser.add_argument("--initialize", action="store_true", help="Explicitly initialize an empty installation; does not start the server")
    parser.add_argument("--verify-backup", type=Path, help="Verify a completed snapshot; does not start the server")
    parser.add_argument("--restore-backup", type=Path, help="Restore a verified snapshot; requires --restore-to")
    parser.add_argument("--restore-to", type=Path)
    args = parser.parse_args()
    if sum(bool(value) for value in (args.initialize, args.verify_backup, args.restore_backup)) > 1:
        parser.error("Choose one initialization or recovery operation.")
    if args.restore_to and not args.restore_backup:
        parser.error("--restore-to requires --restore-backup")
    if args.verify_backup or args.restore_backup:
        from .backup import verify_snapshot, restore_snapshot
        if args.restore_backup:
            if not args.restore_to:
                parser.error("--restore-backup requires a new --restore-to directory")
            print(json.dumps(restore_snapshot(args.restore_backup, args.restore_to, active_dir=args.data_dir)))
        else:
            result = verify_snapshot(args.verify_backup)
            print(json.dumps({"verified": True, "created_at": result["created_at"], "files": len(result["files"])}))
        return
    if args.initialize:
        from .identity import initialize
        from .store import Store
        initialize(args.data_dir, args.mode or "test", args.team_id, args.team_name)
        Store(args.data_dir, mode=args.mode, team_id=args.team_id, team_name=args.team_name)
        print("Notebook installation initialized. Start the server with the same data directory.")
        return
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    server = WorkflowServer(("127.0.0.1", args.port), args.data_dir, mode=args.mode, team_id=args.team_id,
                            team_name=args.team_name, backup_dir=args.backup_dir)
    port = server.server_address[1]
    print(f"{server.store.team['name']} notebook: http://127.0.0.1:{port}", flush=True)
    print("Students select their own names. Publishing requires admin sign-in.", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
