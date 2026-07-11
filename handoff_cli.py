"""Command-line tools for Session Handoff documents."""
import argparse
import json
from pathlib import Path
from handoff import integrity_digest, merge_documents, migrate, redact, verify_integrity


def read(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def write(data, path):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    Path(path).write_text(text, encoding="utf-8") if path else print(text, end="")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="handoff", description="Validate and transform session handoffs")
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "redact", "migrate"):
        p = subs.add_parser(name); p.add_argument("input")
        if name != "validate": p.add_argument("-o", "--output")
    p = subs.add_parser("merge"); p.add_argument("inputs", nargs="+"); p.add_argument("-o", "--output")
    args = parser.parse_args(argv)
    if args.command == "validate":
        data = read(args.input); migrate(data)
        if "integrity" in data and not verify_integrity(data):
            parser.error("integrity verification failed")
        for key in ("version", "generated_at", "agent", "session"):
            if key not in data: parser.error(f"missing required property: {key}")
        print("valid"); return 0
    if args.command == "redact":
        data = redact(read(args.input)); data["integrity"] = integrity_digest(data); write(data, args.output)
    elif args.command == "migrate":
        data = migrate(read(args.input)); data["integrity"] = integrity_digest(data); write(data, args.output)
    else: write(merge_documents(*(read(p) for p in args.inputs)), args.output)
    return 0


if __name__ == "__main__": raise SystemExit(main())
