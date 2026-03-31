#!/usr/bin/env python3
"""
Session Start Memory Loader
At the start of each session, checks if saved memory exists
and injects it as context so Claude picks up where it left off.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

MEMORY_FILE = ".claude/session-memory.md"
MAX_STDIN_BYTES = 1024 * 1024  # 1 MB

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
}


def color(text, *codes):
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def _validate_cwd(cwd):
    """Validate that cwd is a real, existing directory."""
    try:
        p = Path(cwd).resolve()
        if p.is_dir():
            return str(p)
    except (ValueError, OSError):
        pass
    return None


def main():
    raw = sys.stdin.read(MAX_STDIN_BYTES)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    cwd = _validate_cwd(data.get("cwd", os.getcwd()))
    if not cwd:
        sys.exit(0)

    memory_path = Path(cwd) / MEMORY_FILE

    if not memory_path.exists():
        sys.exit(0)

    # Ignore memory older than 7 days
    age_days = (datetime.now().timestamp() - memory_path.stat().st_mtime) / 86400
    if age_days > 7:
        sys.exit(0)

    memory_content = memory_path.read_text(encoding="utf-8")

    # Display a summary in the terminal
    lines = [l for l in memory_content.split('\n') if l.startswith('##')]
    sections_preview = ", ".join(l.replace('## ', '').strip() for l in lines[:3])

    print(color("\n[Memory] Session memory restored", "bold", "cyan"), file=sys.stderr)
    if sections_preview:
        print(color("   -> {}".format(sections_preview), "dim"), file=sys.stderr)
    print(color("   (saved {}h ago)\n".format(int(age_days * 24)), "dim"), file=sys.stderr)

    # Inject context for Claude
    print("[SESSION MEMORY] Here is the previous session context to read and integrate:\n\n{}".format(memory_content))


if __name__ == "__main__":
    main()
