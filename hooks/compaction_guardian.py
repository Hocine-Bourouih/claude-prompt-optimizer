#!/usr/bin/env python3
"""
Anti-Compaction Guardian
Intercepts the PreCompact hook, extracts important decisions
from the session, and saves them before Claude forgets everything.
"""

import json
import sys
import os
import urllib.request
from datetime import datetime
from pathlib import Path

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
MEMORY_FILE = ".claude/session-memory.md"
MAX_TOKENS = 1500
MODEL = "claude-haiku-4-5-20251001"
MAX_STDIN_BYTES = 1024 * 1024  # 1 MB
MAX_TRANSCRIPT_BYTES = 5 * 1024 * 1024  # 5 MB

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
    "red": "\033[31m", "blue": "\033[34m",
}

EXTRACTOR_SYSTEM = """You are an assistant that extracts critical information from a development session.
Analyze the conversation and return ONLY a structured markdown summary with these sections (if relevant):

## Stack & Architecture
- Technologies and versions used
- Architectural patterns decided

## Conventions
- Naming conventions, code style
- Project-specific rules

## Decisions Made
- Important technical choices and their rationale

## Work In Progress
- Current task, modified files, progress status

## Watch Out
- Known bugs, constraints, things not to forget

Be concise. Keep only what is ESSENTIAL to continue work after compaction.
If a section is empty, omit it entirely."""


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


def _validate_transcript_path(transcript_path, cwd):
    """Validate transcript path to prevent arbitrary file reads.
    Only allow paths within the cwd or known Claude data directories."""
    try:
        resolved = Path(transcript_path).resolve()
        cwd_resolved = Path(cwd).resolve()

        # Allow paths within the project directory
        if str(resolved).startswith(str(cwd_resolved)):
            return str(resolved)

        # Allow paths in ~/.claude/ (where Claude stores transcripts)
        home = Path.home()
        claude_dir = (home / ".claude").resolve()
        if str(resolved).startswith(str(claude_dir)):
            return str(resolved)

        # Allow paths in standard temp directories
        import tempfile
        tmp = Path(tempfile.gettempdir()).resolve()
        if str(resolved).startswith(str(tmp)):
            return str(resolved)

        return None
    except (ValueError, OSError):
        return None


def _write_file_secure(path, content, encoding="utf-8"):
    """Write a file with restrictive permissions."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def read_transcript(transcript_path):
    """Read the JSONL session transcript."""
    try:
        path = Path(transcript_path)
        if not path.exists():
            return None

        # Check file size to prevent reading huge files
        if path.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return None

        messages = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if not isinstance(entry, dict):
                        continue
                    role = entry.get("role", "")
                    content = entry.get("content", "")
                    if isinstance(content, list):
                        text_parts = [
                            c.get("text", "") for c in content
                            if isinstance(c, dict) and c.get("type") == "text"
                        ]
                        content = " ".join(text_parts)
                    if not isinstance(content, str):
                        continue
                    if role and content:
                        # Truncate individual messages to prevent memory issues
                        messages.append("{}: {}".format(role.upper(), content[:500]))
                except json.JSONDecodeError:
                    continue

        return "\n\n".join(messages[-30:]) if messages else None
    except Exception:
        return None


def extract_memory(transcript_text):
    """Call Claude Haiku to extract critical information."""
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key or not api_key.startswith("sk-ant-"):
        return None

    # Truncate transcript to avoid sending too much data
    transcript_text = transcript_text[:15000]

    payload = json.dumps({
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": EXTRACTOR_SYSTEM,
        "messages": [{
            "role": "user",
            "content": "Extract critical information from this session:\n\n{}".format(transcript_text)
        }]
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read())
            return data["content"][0]["text"].strip()
    except Exception:
        return None


def save_memory(memory, cwd):
    """Save memory to .claude/session-memory.md"""
    memory_path = Path(cwd) / MEMORY_FILE
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    content = """# Session Memory -- Saved on {timestamp}

> Auto-generated by **Claude Prompt Optimizer** before a compaction.
> Claude, read this file to restore the previous session context.

{memory}

---
*Last updated: {timestamp}*
""".format(timestamp=timestamp, memory=memory)
    _write_file_secure(memory_path, content)
    return memory_path


def main():
    raw = sys.stdin.read(MAX_STDIN_BYTES)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    cwd = _validate_cwd(data.get("cwd", os.getcwd()))
    if not cwd:
        sys.exit(0)

    transcript_path_raw = data.get("transcript_path", "")
    transcript_path = _validate_transcript_path(transcript_path_raw, cwd) if transcript_path_raw else None

    print(color("\n[Guardian] Anti-Compaction Guardian activated...", "bold", "yellow"), file=sys.stderr)

    if not transcript_path:
        print(color("   Empty transcript, nothing to save.", "dim"), file=sys.stderr)
        sys.exit(0)

    # Read the transcript
    transcript_text = read_transcript(transcript_path)
    if not transcript_text:
        print(color("   Empty transcript, nothing to save.", "dim"), file=sys.stderr)
        sys.exit(0)

    print(color("   Analyzing session...", "dim"), file=sys.stderr)

    # Extract memory with Claude Haiku
    memory = extract_memory(transcript_text)
    if not memory:
        print(color("   Extraction failed (API unavailable).", "dim"), file=sys.stderr)
        sys.exit(0)

    # Count saved sections
    sections = [l for l in memory.split('\n') if l.startswith('##')]

    # Save
    save_memory(memory, cwd)

    print(color("   {} sections saved to {}".format(len(sections), MEMORY_FILE), "green"), file=sys.stderr)
    print(color("   Context preserved! Claude will remember after compaction.\n", "green", "bold"), file=sys.stderr)

    # Inject into compaction context
    print("\n[COMPACTION GUARDIAN] Session memory saved to `{}`. "
          "After compaction, re-read this file to restore context: "
          "decisions, stack, conventions, work in progress.".format(MEMORY_FILE))


if __name__ == "__main__":
    main()
