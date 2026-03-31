#!/usr/bin/env python3
"""
Session Start Memory Loader
Au démarrage de chaque session, vérifie si une mémoire sauvegardée existe
et l'injecte comme contexte pour que Claude retrouve où il en était.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

MEMORY_FILE = ".claude/session-memory.md"
ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
}


def color(text: str, *codes: str) -> str:
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    cwd = data.get("cwd", os.getcwd())
    memory_path = Path(cwd) / MEMORY_FILE

    if not memory_path.exists():
        sys.exit(0)

    # Vérifier l'âge du fichier (ignorer si > 7 jours)
    age_days = (datetime.now().timestamp() - memory_path.stat().st_mtime) / 86400
    if age_days > 7:
        sys.exit(0)

    memory_content = memory_path.read_text(encoding="utf-8")

    # Afficher un résumé dans le terminal
    lines = [l for l in memory_content.split('\n') if l.startswith('##')]
    sections_preview = ", ".join(l.replace('## ', '').strip() for l in lines[:3])

    print(color(f"\n🧠 Mémoire de session restaurée", "bold", "cyan"), file=sys.stderr)
    if sections_preview:
        print(color(f"   → {sections_preview}", "dim"), file=sys.stderr)
    print(color(f"   (sauvegardée il y a {int(age_days * 24)}h)\n", "dim"), file=sys.stderr)

    # Injecter le contexte pour Claude
    print(f"[SESSION MEMORY] Voici le contexte de la session précédente à lire et intégrer :\n\n{memory_content}")


if __name__ == "__main__":
    main()
