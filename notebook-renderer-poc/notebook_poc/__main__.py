import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Local fictional notebook POC")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("input", type=Path); validate.add_argument("--edition")
    validate.add_argument("--publication", action="store_true")
    render = sub.add_parser("build")
    render.add_argument("input", type=Path); render.add_argument("--edition", required=True)
    render.add_argument("--output", type=Path, required=True)
    render.add_argument("--compiler"); render.add_argument("--warm-cache", action="store_true")
    inspect = sub.add_parser("verify"); inspect.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "validate":
        from .contracts import validate_bundle, validate_edition
        bundle = json.loads(args.input.read_text(encoding="utf-8"))
        if args.edition:
            report = validate_edition(bundle, args.edition, args.input.parent, publication=args.publication)
        else:
            report = validate_bundle(bundle, args.input.parent, publication=args.publication)
        print(json.dumps(report, indent=2)); return 0 if report["ok"] else 1
    if args.command == "build":
        from .build import build
        result = build(args.input, args.edition, args.output, compiler=args.compiler, offline=not args.warm_cache)
        print(result); return 0
    from .verify import verify_edition
    report = verify_edition(args.directory)
    print(json.dumps(report, indent=2)); return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
