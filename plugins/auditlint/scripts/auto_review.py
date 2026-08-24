#!/usr/bin/env python3
"""PostToolUse hook. Reads the tool-call JSON Claude Code sends on
stdin, and if a Write, Edit, or MultiEdit touched a Python file, runs
design_scan.py against it.

The trigger is content. The scan reports relevant as
true when it found a recognised statistical test call or a
fit/eval pair on the same object.

A fingerprint of the finding set is cached per file under
~/.claude/auditlint_cache/, outside any project directory.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design_scan import scan


def cache_path_for(file_path):
    directory = os.path.join(os.path.expanduser("~"), ".claude", "auditlint_cache")
    os.makedirs(directory, exist_ok=True)
    key = hashlib.sha1(os.path.abspath(file_path).encode()).hexdigest()[:16]
    return os.path.join(directory, f"{key}.json")


def already_reported(file_path, findings):
    fingerprint = hashlib.sha1(json.dumps(findings, sort_keys=True).encode()).hexdigest()
    path = cache_path_for(file_path)
    previous = None
    if os.path.exists(path):
        try:
            with open(path) as f:
                previous = json.load(f).get("fingerprint")
        except (json.JSONDecodeError, OSError):
            previous = None
    with open(path, "w") as f:
        json.dump({"fingerprint": fingerprint}, f)
    return fingerprint == previous


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    if payload.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        sys.exit(0)

    file_path = payload.get("tool_input", {}).get("file_path", "")
    if not file_path.endswith(".py") or not os.path.exists(file_path):
        sys.exit(0)

    try:
        result = scan(file_path)
    except SyntaxError:
        sys.exit(0)

    if not result["relevant"] or not result["findings"]:
        sys.exit(0)

    if already_reported(file_path, result["findings"]):
        sys.exit(0)

    lines = [f"auditlint flagged {os.path.basename(file_path)} on save:"]
    for f in result["findings"]:
        lines.append(f"[{f['severity']}] line {f['line']} ({f['rule']}): {f['detail']}")
    context = "\n".join(lines)

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": context,
        }
    }))
    sys.exit(0)


if __name__ == "__main__":
    main()