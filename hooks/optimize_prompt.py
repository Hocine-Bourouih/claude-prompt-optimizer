#!/usr/bin/env python3
"""
claude-prompt-optimizer -- UserPromptSubmit hook
Intercepts prompts, proposes an optimized version,
shows a token diff, and asks for confirmation.
Compatible with Python 3.8+
"""

import json
import sys
import os
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional

# ──────────────────────────────────────────────
# CONFIG DEFAULTS
# ──────────────────────────────────────────────
DEFAULT_CONFIG = {
    "enabled": True,
    "model": "claude-haiku-4-5-20251001",
    "min_prompt_length": 15,
    "auto_apply": False,
    "bypass_prefixes": ["/", "#", "*", "!"],
    "timeout_seconds": 15,
}

CONFIG_FILE = ".claude/prompt-optimizer.json"
STATS_FILE = ".claude/optimizer-stats.json"

# Maximum bytes we'll read from stdin to prevent memory exhaustion
MAX_STDIN_BYTES = 1024 * 1024  # 1 MB

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
    "red": "\033[31m", "blue": "\033[34m",
}

OPTIMIZER_SYSTEM_BASE = """You are an expert prompt engineer for Claude Code.
Your role: rewrite the user's prompt to make it more effective and consume fewer tokens.

Optimization rules:
1. Remove unnecessary pleasantries ("please", "thank you", "could you")
2. Remove repetitions and redundancies
3. Add a role if relevant ("As a senior developer...")
4. Structure with XML tags if the prompt is complex (<task>, <context>, <constraints>)
5. Specify the expected output format if missing
6. Replace vague descriptions with precise technical terms
7. Include important constraints (language, framework, coding style)
8. If the prompt is already very good, return it as-is
{dna_section}
Respond ONLY with the optimized prompt, no explanation, no quotes, no preamble.
Do not start with "Here is" or "The optimized prompt is"."""


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def color(text, *codes):
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def count_tokens_approx(text):
    return max(1, len(text) // 4)


def _safe_resolve_path(base, relative):
    """Resolve a path safely, ensuring it stays within the base directory.
    Returns None if the path escapes the base directory (path traversal)."""
    try:
        base_resolved = Path(base).resolve()
        target = (base_resolved / relative).resolve()
        # Ensure the resolved path is within the base directory
        if not str(target).startswith(str(base_resolved)):
            return None
        return target
    except (ValueError, OSError):
        return None


def _validate_cwd(cwd):
    """Validate that cwd is a real, existing directory."""
    try:
        p = Path(cwd).resolve()
        if p.is_dir():
            return str(p)
    except (ValueError, OSError):
        pass
    return None


def _write_file_secure(path, content, encoding="utf-8"):
    """Write a file with restrictive permissions (owner-only read/write)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass  # Windows may not support chmod


def load_config(cwd):
    cfg = dict(DEFAULT_CONFIG)
    config_path = _safe_resolve_path(cwd, CONFIG_FILE)
    if config_path and config_path.exists():
        try:
            user_cfg = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(user_cfg, dict):
                # Only allow known config keys to prevent injection
                for key in DEFAULT_CONFIG:
                    if key in user_cfg:
                        cfg[key] = user_cfg[key]
        except Exception:
            pass
    return cfg


def load_project_dna(cwd):
    cache_path = _safe_resolve_path(cwd, ".claude/prompt-dna.json")
    if not cache_path or not cache_path.exists():
        return ""
    if time.time() - cache_path.stat().st_mtime > 1800:
        return ""
    try:
        dna = json.loads(cache_path.read_text(encoding="utf-8"))
        summary = dna.get("summary", "")
        if summary:
            # Truncate summary to prevent prompt injection via overly long DNA
            summary = summary[:500]
            return (
                "\n9. IMPORTANT -- Project personalization:\n"
                "Context: " + summary + "\n"
                "Use this context to make the prompt precise and specific."
            )
    except Exception:
        pass
    return ""


def get_system_prompt(cwd):
    return OPTIMIZER_SYSTEM_BASE.format(dna_section=load_project_dna(cwd))


# ──────────────────────────────────────────────
# STATS
# ──────────────────────────────────────────────

def load_stats(cwd):
    stats_path = _safe_resolve_path(cwd, STATS_FILE)
    if stats_path and stats_path.exists():
        try:
            data = json.loads(stats_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {
        "total_prompts": 0,
        "optimized": 0,
        "skipped": 0,
        "tokens_before_total": 0,
        "tokens_after_total": 0,
    }


def save_stats(cwd, stats):
    stats_path = _safe_resolve_path(cwd, STATS_FILE)
    if not stats_path:
        return
    _write_file_secure(stats_path, json.dumps(stats, indent=2))


def record_stat(cwd, used_optimized, tok_before, tok_after):
    stats = load_stats(cwd)
    stats["total_prompts"] += 1
    stats["tokens_before_total"] += tok_before
    if used_optimized:
        stats["optimized"] += 1
        stats["tokens_after_total"] += tok_after
    else:
        stats["skipped"] += 1
        stats["tokens_after_total"] += tok_before
    save_stats(cwd, stats)


# ──────────────────────────────────────────────
# API
# ──────────────────────────────────────────────

def _validate_api_key(key):
    """Basic validation of API key format."""
    if not key or not isinstance(key, str):
        return False
    # Anthropic keys start with sk-ant-
    if not key.startswith("sk-ant-"):
        return False
    if len(key) < 20:
        return False
    return True


def call_api(prompt, cwd, model, timeout):
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not _validate_api_key(api_key):
        return None

    # Truncate excessively long prompts to avoid API abuse
    prompt_to_send = prompt[:10000]

    payload = json.dumps({
        "model": model,
        "max_tokens": 1024,
        "system": get_system_prompt(cwd),
        "messages": [{"role": "user", "content": "Optimize this prompt:\n\n" + prompt_to_send}],
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read())
            return body["content"][0]["text"].strip()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            print(color("\n  [!] API rate limit reached -- original prompt kept.\n", "yellow"), file=sys.stderr)
        elif e.code in (401, 403):
            print(color("\n  [!] Invalid API key -- check ANTHROPIC_API_KEY.\n", "red"), file=sys.stderr)
    except Exception:
        pass
    return None


# ──────────────────────────────────────────────
# UI
# ──────────────────────────────────────────────

def show_diff(original, optimized):
    tok_before = count_tokens_approx(original)
    tok_after = count_tokens_approx(optimized)
    saved = tok_before - tok_after
    pct = int((saved / tok_before) * 100) if tok_before > 0 else 0

    def preview(text, max_len=120):
        text = text.replace("\n", " ")
        return text if len(text) <= max_len else text[:max_len] + "..."

    sep = "-" * 62
    print(color("\n" + sep, "dim"), file=sys.stderr)
    print(color("  PROMPT OPTIMIZER", "bold", "cyan"), file=sys.stderr)
    print(color(sep, "dim"), file=sys.stderr)
    print(color("\n  Original  : ", "yellow") + color(preview(original), "dim"), file=sys.stderr)
    print(color("  Optimized : ", "green") + preview(optimized), file=sys.stderr)

    if saved > 0:
        delta = color("  (-{} tokens, -{}%)".format(saved, pct), "green", "bold")
    elif saved < 0:
        delta = color("  (+{} tokens, enriched context)".format(abs(saved)), "blue")
    else:
        delta = color("  (equivalent length)", "dim")

    print(color("\n  {} -> {} tokens".format(tok_before, tok_after), "dim") + delta, file=sys.stderr)
    print(color(sep + "\n", "dim"), file=sys.stderr)


def ask_choice(auto_apply):
    if auto_apply:
        print(color("  Auto-apply enabled -- sending automatically.\n", "dim"), file=sys.stderr)
        return "use"

    prompt_str = color("  [Enter] Use  [s] Skip  [e] Edit  -> ", "bold")
    try:
        raw = input(prompt_str).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return "skip"

    if raw in ("", "u", "use", "o", "oui", "y", "yes"):
        return "use"
    if raw in ("e", "edit"):
        return "edit"
    return "skip"


def get_edited_prompt():
    print(color("\n  Your prompt (empty line to confirm):\n", "bold", "cyan"), file=sys.stderr)
    lines = []
    try:
        while True:
            line = input("  ")
            if line == "" and lines:
                break
            lines.append(line)
    except (EOFError, KeyboardInterrupt):
        pass
    return "\n".join(lines).strip()


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def main():
    raw = sys.stdin.read(MAX_STDIN_BYTES)
    try:
        data = json.loads(raw)
        original = data.get("prompt", "").strip()
        cwd_raw = data.get("cwd", os.getcwd())
    except (json.JSONDecodeError, AttributeError):
        sys.exit(0)

    cwd = _validate_cwd(cwd_raw)
    if not cwd:
        sys.exit(0)

    cfg = load_config(cwd)
    prefixes = tuple(cfg["bypass_prefixes"])

    if not cfg["enabled"]:
        sys.exit(0)
    if len(original) < cfg["min_prompt_length"]:
        sys.exit(0)
    if original.startswith(prefixes):
        sys.exit(0)

    optimized = call_api(original, cwd, cfg["model"], cfg["timeout_seconds"])

    if not optimized or optimized == original:
        sys.exit(0)

    show_diff(original, optimized)
    choice = ask_choice(cfg["auto_apply"])

    tok_before = count_tokens_approx(original)
    tok_after = count_tokens_approx(optimized)

    if choice == "use":
        record_stat(cwd, True, tok_before, tok_after)
        print("[PROMPT OPTIMIZER] Use this optimized prompt instead of the original:\n\n" + optimized)
        print(color("  [ok] Optimized prompt sent!\n", "green", "bold"), file=sys.stderr)

    elif choice == "edit":
        edited = get_edited_prompt()
        if edited:
            record_stat(cwd, True, tok_before, count_tokens_approx(edited))
            print("[PROMPT OPTIMIZER] Use this custom prompt instead of the original:\n\n" + edited)
            print(color("  [ok] Custom prompt sent!\n", "green", "bold"), file=sys.stderr)
        else:
            sys.exit(0)

    else:
        record_stat(cwd, False, tok_before, tok_before)
        print(color("  Original prompt kept.\n", "dim"), file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
