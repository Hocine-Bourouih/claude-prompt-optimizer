#!/usr/bin/env python3
"""
Anti-Compaction Guardian
Intercepte le hook PreCompact, extrait les décisions importantes
de la session et les sauvegarde avant que Claude n'efface tout.
"""

import json
import sys
import os
import urllib.request
from datetime import datetime
from typing import Optional
from pathlib import Path

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
MEMORY_FILE = ".claude/session-memory.md"
MAX_TOKENS = 1500
MODEL = "claude-haiku-4-5-20251001"

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
    "red": "\033[31m", "blue": "\033[34m",
}

EXTRACTOR_SYSTEM = """Tu es un assistant qui extrait les informations critiques d'une session de développement.
Analyse la conversation et retourne UNIQUEMENT un résumé markdown structuré avec ces sections (si pertinentes) :

## 🏗️ Stack & Architecture
- Technologies et versions utilisées
- Patterns architecturaux décidés

## 📋 Conventions établies
- Conventions de nommage, style de code
- Règles spécifiques au projet

## ✅ Décisions prises
- Choix techniques importants et leur justification

## 🚧 Travail en cours
- Tâche actuelle, fichiers modifiés, état d'avancement

## ⚠️ Points d'attention
- Bugs connus, contraintes, choses à ne pas oublier

Sois concis. Garde seulement ce qui est ESSENTIEL pour continuer le travail après une compaction.
Si une section est vide, omets-la complètement."""


def color(text: str, *codes: str) -> str:
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def read_transcript(transcript_path):  # type: (str) -> Optional[str]
    """Lit le transcript JSONL de la session."""
    try:
        path = Path(transcript_path)
        if not path.exists():
            return None

        messages = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    role = entry.get("role", "")
                    content = entry.get("content", "")
                    if isinstance(content, list):
                        text_parts = [
                            c.get("text", "") for c in content
                            if isinstance(c, dict) and c.get("type") == "text"
                        ]
                        content = " ".join(text_parts)
                    if role and content:
                        messages.append(f"{role.upper()}: {content[:500]}")
                except json.JSONDecodeError:
                    continue

        return "\n\n".join(messages[-30:]) if messages else None  # 30 derniers messages
    except Exception:
        return None


def extract_memory(transcript_text):  # type: (str) -> Optional[str]
    """Appelle Claude Haiku pour extraire les infos critiques."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    payload = json.dumps({
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": EXTRACTOR_SYSTEM,
        "messages": [{
            "role": "user",
            "content": f"Extrais les informations critiques de cette session :\n\n{transcript_text}"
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


def save_memory(memory: str, cwd: str) -> Path:
    """Sauvegarde la mémoire dans .claude/session-memory.md"""
    memory_path = Path(cwd) / MEMORY_FILE
    memory_path.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    content = f"""# 🧠 Session Memory — Sauvegardé le {timestamp}

> Généré automatiquement par **Claude Prompt Optimizer** avant une compaction.
> Claude, lis ce fichier pour retrouver le contexte de la session précédente.

{memory}

---
*Dernière mise à jour : {timestamp}*
"""
    memory_path.write_text(content, encoding="utf-8")
    return memory_path


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    transcript_path = data.get("transcript_path", "")
    cwd = data.get("cwd", os.getcwd())

    print(color("\n🛡️  Anti-Compaction Guardian activé...", "bold", "yellow"), file=sys.stderr)

    # Lire le transcript
    transcript_text = read_transcript(transcript_path)
    if not transcript_text:
        print(color("   ⚠️  Transcript vide, rien à sauvegarder.", "dim"), file=sys.stderr)
        sys.exit(0)

    print(color("   📖 Analyse de la session en cours...", "dim"), file=sys.stderr)

    # Extraire la mémoire avec Claude Haiku
    memory = extract_memory(transcript_text)
    if not memory:
        print(color("   ⚠️  Extraction impossible (API indisponible).", "dim"), file=sys.stderr)
        sys.exit(0)

    # Compter les sections sauvegardées
    sections = [l for l in memory.split('\n') if l.startswith('##')]

    # Sauvegarder
    memory_path = save_memory(memory, cwd)

    print(color(f"   💾 {len(sections)} sections sauvegardées dans {MEMORY_FILE}", "green"), file=sys.stderr)
    print(color("   ✅ Contexte préservé ! Claude se souviendra après la compaction.\n", "green", "bold"), file=sys.stderr)

    # Injecter dans le contexte de compaction pour que Claude en tienne compte
    print(f"\n[COMPACTION GUARDIAN] Mémoire de session sauvegardée dans `{MEMORY_FILE}`. "
          f"Après compaction, relis ce fichier pour retrouver le contexte : décisions, stack, conventions, travail en cours.")


if __name__ == "__main__":
    main()
