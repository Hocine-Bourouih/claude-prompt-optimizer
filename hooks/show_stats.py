#!/usr/bin/env python3
"""
/optimizer stats -- displays plugin statistics
Usage: /optimizer stats  or  python3 show_stats.py
"""

import json
import sys
import os
from pathlib import Path

STATS_FILE = ".claude/optimizer-stats.json"
ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m", "blue": "\033[34m",
}


def color(text, *codes):
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def bar(ratio, width=20):
    filled = int(ratio * width)
    return "#" * filled + "-" * (width - filled)


def main():
    cwd = os.getcwd()
    stats_path = Path(cwd) / STATS_FILE

    if not stats_path.exists():
        print(color("\n  Prompt Optimizer -- no stats yet.\n", "dim"), file=sys.stderr)
        print("  Start using the plugin and come back here!\n", file=sys.stderr)
        return

    try:
        s = json.loads(stats_path.read_text(encoding="utf-8"))
    except Exception:
        print("  Unable to read stats.", file=sys.stderr)
        return

    total = s.get("total_prompts", 0)
    optimized = s.get("optimized", 0)
    skipped = s.get("skipped", 0)
    tok_in = s.get("tokens_before_total", 0)
    tok_out = s.get("tokens_after_total", 0)
    saved = tok_in - tok_out
    rate = (optimized / total * 100) if total > 0 else 0
    save_pct = (saved / tok_in * 100) if tok_in > 0 else 0

    # Approximate cost saved (Haiku input ~$0.80/1M tokens)
    cost_saved = saved * 0.0000008

    sep = "-" * 50
    print(color("\n{}".format(sep), "dim"), file=sys.stderr)
    print(color("  PROMPT OPTIMIZER -- Statistics", "bold", "cyan"), file=sys.stderr)
    print(color(sep, "dim"), file=sys.stderr)

    print(color("\n  Prompts analyzed  : ", "dim") + color(str(total), "bold"), file=sys.stderr)
    print(color("  Optimized         : ", "dim") + color(str(optimized), "green", "bold"), file=sys.stderr)
    print(color("  Kept original     : ", "dim") + color(str(skipped), "dim"), file=sys.stderr)

    if total > 0:
        print(color("\n  Adoption rate     : ", "dim") +
              color("{:.0f}%  {}".format(rate, bar(rate / 100)), "yellow"), file=sys.stderr)

    print(color("\n  Tokens before     : ", "dim") + str(tok_in), file=sys.stderr)
    print(color("  Tokens after      : ", "dim") + str(tok_out), file=sys.stderr)

    if saved > 0:
        print(color("  Saved             : ", "dim") +
              color("{:,} tokens  (-{:.0f}%)".format(saved, save_pct), "green", "bold"), file=sys.stderr)
        print(color("  Cost avoided      : ", "dim") +
              color("~${:.4f}".format(cost_saved), "green"), file=sys.stderr)
    elif saved < 0:
        print(color("  Tokens added      : ", "dim") +
              color("+{:,} (enriched context)".format(abs(saved)), "blue"), file=sys.stderr)

    print(color("\n{}\n".format(sep), "dim"), file=sys.stderr)


if __name__ == "__main__":
    main()
