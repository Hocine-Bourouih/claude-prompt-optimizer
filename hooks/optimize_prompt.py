#!/usr/bin/env python3
"""
claude-prompt-optimizer — hook UserPromptSubmit
Intercepte les prompts, propose une version optimisée,
affiche le diff tokens, demande confirmation.
Compatible Python 3.8+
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
STATS_FILE  = ".claude/optimizer-stats.json"

ANSI = {
    "reset":  "\033[0m", "bold":  "\033[1m", "dim":   "\033[2m",
    "green":  "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
    "red":    "\033[31m", "blue":  "\033[34m",
}

OPTIMIZER_SYSTEM_BASE = """Tu es un expert en prompt engineering pour Claude Code.
Ton rôle : réécrire le prompt de l'utilisateur pour qu'il soit plus efficace et consomme moins de tokens.

Règles d'optimisation :
1. Supprimer les politesses inutiles ("s'il te plaît", "merci", "pourrais-tu")
2. Supprimer les répétitions et redondances
3. Ajouter un rôle si pertinent ("En tant que senior dev...")
4. Structurer avec XML tags si le prompt est complexe (<task>, <context>, <constraints>)
5. Préciser le format de sortie attendu si absent
6. Remplacer les descriptions vagues par des termes techniques précis
7. Inclure les contraintes importantes (langage, framework, style de code)
8. Si le prompt est déjà très bon, retourne-le tel quel
{dna_section}
Réponds UNIQUEMENT avec le prompt optimisé, sans explication, sans guillemets, sans préambule.
Ne commence pas par "Voici" ou "Le prompt optimisé est"."""


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def color(text, *codes):
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


def count_tokens_approx(text):
    return max(1, len(text) // 4)


def load_config(cwd):
    cfg = dict(DEFAULT_CONFIG)
    config_path = Path(cwd) / CONFIG_FILE
    if config_path.exists():
        try:
            user_cfg = json.loads(config_path.read_text(encoding="utf-8"))
            cfg.update(user_cfg)
        except Exception:
            pass
    return cfg


def load_project_dna(cwd):
    cache_path = Path(cwd) / ".claude/prompt-dna.json"
    if not cache_path.exists():
        return ""
    if time.time() - cache_path.stat().st_mtime > 1800:
        return ""
    try:
        dna = json.loads(cache_path.read_text(encoding="utf-8"))
        summary = dna.get("summary", "")
        if summary:
            return (
                "\n9. IMPORTANT — Personnalisation projet :\n"
                "Contexte : " + summary + "\n"
                "Utilise ce contexte pour rendre le prompt précis et spécifique."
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
    stats_path = Path(cwd) / STATS_FILE
    if stats_path.exists():
        try:
            return json.loads(stats_path.read_text(encoding="utf-8"))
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
    stats_path = Path(cwd) / STATS_FILE
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    except Exception:
        pass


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

def call_api(prompt, cwd, model, timeout):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    payload = json.dumps({
        "model": model,
        "max_tokens": 1024,
        "system": get_system_prompt(cwd),
        "messages": [{"role": "user", "content": "Optimise ce prompt :\n\n" + prompt}],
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
            print(color("\n  ⚠️  Rate limit API atteint — prompt original conservé.\n", "yellow"), file=sys.stderr)
        elif e.code in (401, 403):
            print(color("\n  ⚠️  Clé API invalide — vérifie ANTHROPIC_API_KEY.\n", "red"), file=sys.stderr)
    except Exception:
        pass
    return None


# ──────────────────────────────────────────────
# UI
# ──────────────────────────────────────────────

def show_diff(original, optimized):
    tok_before = count_tokens_approx(original)
    tok_after  = count_tokens_approx(optimized)
    saved      = tok_before - tok_after
    pct        = int((saved / tok_before) * 100) if tok_before > 0 else 0

    def preview(text, max_len=120):
        text = text.replace("\n", " ")
        return text if len(text) <= max_len else text[:max_len] + "…"

    sep = "─" * 62
    print(color("\n" + sep, "dim"), file=sys.stderr)
    print(color("  ⚡ PROMPT OPTIMIZER", "bold", "cyan"), file=sys.stderr)
    print(color(sep, "dim"), file=sys.stderr)
    print(color("\n  ● Original  : ", "yellow") + color(preview(original), "dim"), file=sys.stderr)
    print(color("  ● Optimisé  : ", "green") + preview(optimized), file=sys.stderr)

    if saved > 0:
        delta = color("  (−{} tokens, −{}%)".format(saved, pct), "green", "bold")
    elif saved < 0:
        delta = color("  (+{} tokens, contexte enrichi)".format(abs(saved)), "blue")
    else:
        delta = color("  (longueur équivalente)", "dim")

    print(color("\n  📊 {} → {} tokens".format(tok_before, tok_after), "dim") + delta, file=sys.stderr)
    print(color(sep + "\n", "dim"), file=sys.stderr)


def ask_choice(auto_apply):
    if auto_apply:
        print(color("  ⚡ Auto-apply activé — envoi automatique.\n", "dim"), file=sys.stderr)
        return "use"

    prompt_str = color("  [↵ Entrée] Utiliser  [s] Garder  [e] Éditer  → ", "bold")
    try:
        raw = input(prompt_str).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return "skip"

    if raw in ("", "u", "use", "o", "oui", "y", "yes"):
        return "use"
    if raw in ("e", "edit", "éditer", "editer"):
        return "edit"
    return "skip"


def get_edited_prompt():
    print(color("\n  ✏️  Ton prompt (ligne vide pour valider) :\n", "bold", "cyan"), file=sys.stderr)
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
    raw = sys.stdin.read()
    try:
        data     = json.loads(raw)
        original = data.get("prompt", "").strip()
        cwd      = data.get("cwd", os.getcwd())
    except (json.JSONDecodeError, AttributeError):
        sys.exit(0)

    cfg      = load_config(cwd)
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
    tok_after  = count_tokens_approx(optimized)

    if choice == "use":
        record_stat(cwd, True, tok_before, tok_after)
        print("[PROMPT OPTIMIZER] Utilise ce prompt optimisé à la place de l'original :\n\n" + optimized)
        print(color("  ✅ Prompt optimisé envoyé !\n", "green", "bold"), file=sys.stderr)

    elif choice == "edit":
        edited = get_edited_prompt()
        if edited:
            record_stat(cwd, True, tok_before, count_tokens_approx(edited))
            print("[PROMPT OPTIMIZER] Utilise ce prompt personnalisé à la place de l'original :\n\n" + edited)
            print(color("  ✅ Prompt personnalisé envoyé !\n", "green", "bold"), file=sys.stderr)
        else:
            sys.exit(0)

    else:
        record_stat(cwd, False, tok_before, tok_before)
        print(color("  ↩️  Prompt original conservé.\n", "dim"), file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
