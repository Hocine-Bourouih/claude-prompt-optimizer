#!/usr/bin/env python3
"""
Prompt DNA — Project Intelligence
Scanne le projet une fois par session pour construire un profil
qui personnalise chaque prompt avec le vrai contexte du codebase.
"""

import json
import sys
import os
import subprocess
import urllib.request
from pathlib import Path

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
DNA_CACHE_FILE = ".claude/prompt-dna.json"
MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 800
SESSION_DNA_KEY = "CLAUDE_OPTIMIZER_DNA_LOADED"  # var env pour éviter de re-scanner

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "yellow": "\033[33m", "cyan": "\033[36m",
}


def color(text: str, *codes: str) -> str:
    if not sys.stderr.isatty():
        return text
    return "".join(ANSI[c] for c in codes) + text + ANSI["reset"]


# ──────────────────────────────────────────────
# SCANNERS
# ──────────────────────────────────────────────

def scan_tech_stack(cwd):
    """Détecte la stack technique du projet."""
    stack = {}
    p = Path(cwd)

    # Node.js / JavaScript / TypeScript
    pkg = p / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text())
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            stack["runtime"] = "Node.js"
            stack["language"] = "TypeScript" if (p / "tsconfig.json").exists() else "JavaScript"
            frameworks = []
            if "next" in deps:
                frameworks.append(f"Next.js {deps['next'].lstrip('^~')}")
            if "react" in deps:
                frameworks.append(f"React {deps['react'].lstrip('^~')}")
            if "vue" in deps:
                frameworks.append(f"Vue {deps['vue'].lstrip('^~')}")
            if "express" in deps:
                frameworks.append("Express")
            if "fastify" in deps:
                frameworks.append("Fastify")
            if "tailwindcss" in deps:
                frameworks.append("Tailwind CSS")
            if "prisma" in deps:
                frameworks.append("Prisma ORM")
            if frameworks:
                stack["frameworks"] = frameworks
            # Test framework
            for test in ["vitest", "jest", "mocha"]:
                if test in deps:
                    stack["test_framework"] = test
                    break
        except Exception:
            pass

    # Python
    for pyfile in ["pyproject.toml", "requirements.txt", "setup.py"]:
        if (p / pyfile).exists():
            stack["runtime"] = "Python"
            stack["language"] = "Python"
            break

    # Go
    if (p / "go.mod").exists():
        stack["runtime"] = "Go"
        stack["language"] = "Go"

    # Rust
    if (p / "Cargo.toml").exists():
        stack["runtime"] = "Rust"
        stack["language"] = "Rust"

    return stack


def scan_conventions(cwd):
    """Extrait les conventions de code du projet."""
    conventions = {}
    p = Path(cwd)

    # ESLint
    for f in [".eslintrc.js", ".eslintrc.json", ".eslintrc.yml", "eslint.config.js", "eslint.config.mjs"]:
        if (p / f).exists():
            conventions["linter"] = "ESLint"
            break

    # Prettier
    for f in [".prettierrc", ".prettierrc.json", "prettier.config.js"]:
        if (p / f).exists():
            conventions["formatter"] = "Prettier"
            try:
                cfg = json.loads((p / f).read_text()) if f.endswith(".json") else {}
                if cfg.get("singleQuote"):
                    conventions["quotes"] = "single"
                if cfg.get("semi") is False:
                    conventions["semicolons"] = False
                if cfg.get("tabWidth"):
                    conventions["indent"] = cfg["tabWidth"]
            except Exception:
                pass
            break

    # CLAUDE.md
    claude_md = p / "CLAUDE.md"
    if claude_md.exists():
        content = claude_md.read_text()[:1000]
        conventions["claude_md_preview"] = content

    return conventions


def scan_git_context(cwd):
    """Récupère le contexte git récent."""
    git = {}
    try:
        # Branche courante
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=cwd, capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            git["branch"] = result.stdout.strip()

        # 5 derniers commits (messages seulement)
        result = subprocess.run(
            ["git", "log", "--oneline", "-5"],
            cwd=cwd, capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            git["recent_commits"] = result.stdout.strip().split("\n")

        # Fichiers modifiés
        result = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=cwd, capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            git["modified_files"] = result.stdout.strip().split("\n")[:5]

    except Exception:
        pass
    return git


def scan_project_structure(cwd):
    """Identifie les dossiers principaux du projet."""
    important_dirs = []
    p = Path(cwd)
    for d in ["src", "app", "pages", "components", "lib", "utils", "api", "server", "client"]:
        if (p / d).is_dir():
            important_dirs.append(d)
    return important_dirs


def build_dna_summary(stack, conventions, git, dirs):
    """Construit un résumé compact du DNA du projet."""
    parts = []

    if stack.get("language"):
        lang = stack["language"]
        frameworks = ", ".join(stack.get("frameworks", []))
        parts.append(f"Stack: {lang}" + (f" + {frameworks}" if frameworks else ""))

    if stack.get("test_framework"):
        parts.append(f"Tests: {stack['test_framework']}")

    if conventions.get("linter") or conventions.get("formatter"):
        tools = []
        if conventions.get("linter"):
            tools.append(conventions["linter"])
        if conventions.get("formatter"):
            tools.append(conventions["formatter"])
        parts.append(f"Outils: {', '.join(tools)}")

    if conventions.get("quotes"):
        parts.append(f"Quotes: {conventions['quotes']}")

    if git.get("branch"):
        parts.append(f"Branche: {git['branch']}")

    if git.get("modified_files"):
        files = ", ".join(git["modified_files"][:3])
        parts.append(f"Fichiers en cours: {files}")

    if dirs:
        parts.append(f"Structure: /{', /'.join(dirs[:4])}")

    return " | ".join(parts)


def save_dna(dna, cwd):
    """Sauvegarde le DNA dans le cache."""
    cache_path = Path(cwd) / DNA_CACHE_FILE
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(dna, indent=2, ensure_ascii=False))


def load_dna(cwd):
    """Charge le DNA depuis le cache si récent (< 30 min)."""
    import time
    cache_path = Path(cwd) / DNA_CACHE_FILE
    if not cache_path.exists():
        return None
    age = time.time() - cache_path.stat().st_mtime
    if age > 1800:  # 30 minutes
        return None
    try:
        return json.loads(cache_path.read_text())
    except Exception:
        return None


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    cwd = data.get("cwd", os.getcwd())

    # Déjà scanné cette session ? (via cache fichier < 30 min)
    cached = load_dna(cwd)
    if cached:
        # Juste retourner le DNA silencieusement
        summary = cached.get("summary", "")
        if summary:
            print(f"[PROJECT DNA] Contexte du projet : {summary}")
        sys.exit(0)

    # Premier scan de la session
    print(color("\n🧬 Prompt DNA — Scan du projet...", "bold", "cyan"), file=sys.stderr)

    stack = scan_tech_stack(cwd)
    conventions = scan_conventions(cwd)
    git = scan_git_context(cwd)
    dirs = scan_project_structure(cwd)

    summary = build_dna_summary(stack, conventions, git, dirs)

    dna = {
        "summary": summary,
        "stack": stack,
        "conventions": conventions,
        "git": git,
        "dirs": dirs,
    }

    save_dna(dna, cwd)

    # Afficher ce qui a été détecté
    detected = []
    if stack.get("language"):
        detected.append(stack["language"])
    if stack.get("frameworks"):
        detected.extend(stack["frameworks"][:2])
    if git.get("branch"):
        detected.append(f"branche {git['branch']}")

    if detected:
        print(color(f"   🔍 Détecté : {', '.join(detected)}", "dim"), file=sys.stderr)
    print(color("   ✅ DNA prêt — chaque prompt sera personnalisé.\n", "green"), file=sys.stderr)

    # Injecter dans le contexte Claude
    if summary:
        print(f"[PROJECT DNA] Contexte du projet pour personnaliser tes réponses : {summary}")


if __name__ == "__main__":
    main()
