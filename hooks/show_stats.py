#!/usr/bin/env python3
"""
/optimizer stats — affiche les statistiques du plugin
Usage : /optimizer stats  ou  python3 stats.py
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
    if not sys.stdout.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def bar(ratio, width=20):
    filled = int(ratio * width)
    return "█" * filled + "░" * (width - filled)


def main():
    cwd = os.getcwd()
    stats_path = Path(cwd) / STATS_FILE

    if not stats_path.exists():
        print(color("\n  ⚡ Prompt Optimizer — aucune stat encore.\n", "dim"))
        print("  Commence à utiliser le plugin et reviens ici !\n")
        return

    try:
        s = json.loads(stats_path.read_text(encoding="utf-8"))
    except Exception:
        print("  ❌ Impossible de lire les stats.")
        return

    total     = s.get("total_prompts", 0)
    optimized = s.get("optimized", 0)
    skipped   = s.get("skipped", 0)
    tok_in    = s.get("tokens_before_total", 0)
    tok_out   = s.get("tokens_after_total", 0)
    saved     = tok_in - tok_out
    rate      = (optimized / total * 100) if total > 0 else 0
    save_pct  = (saved / tok_in * 100) if tok_in > 0 else 0

    # Coût approximatif économisé (Haiku input ~$0.80/1M tokens)
    cost_saved = saved * 0.0000008

    sep = "─" * 50
    print(color(f"\n{sep}", "dim"))
    print(color("  ⚡ PROMPT OPTIMIZER — Statistiques", "bold", "cyan"))
    print(color(sep, "dim"))

    print(color("\n  📝 Prompts analysés  : ", "dim") + color(str(total), "bold"))
    print(color("  ✅ Optimisés         : ", "dim") + color(str(optimized), "green", "bold"))
    print(color("  ↩️  Conservés         : ", "dim") + color(str(skipped), "dim"))

    if total > 0:
        print(color(f"\n  Taux d'adoption      : ", "dim") +
              color(f"{rate:.0f}%  {bar(rate/100)}", "yellow"))

    print(color(f"\n  🪙 Tokens avant      : ", "dim") + str(tok_in))
    print(color(f"  🪙 Tokens après      : ", "dim") + str(tok_out))

    if saved > 0:
        print(color(f"  💰 Économisés        : ", "dim") +
              color(f"{saved:,} tokens  (−{save_pct:.0f}%)", "green", "bold"))
        print(color(f"  💵 Coût évité        : ", "dim") +
              color(f"~${cost_saved:.4f}", "green"))
    elif saved < 0:
        print(color(f"  📈 Tokens ajoutés    : ", "dim") +
              color(f"+{abs(saved):,} (contexte enrichi)", "blue"))

    print(color(f"\n{sep}\n", "dim"))


if __name__ == "__main__":
    main()
