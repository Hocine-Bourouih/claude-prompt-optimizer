#!/usr/bin/env python3
"""
Prompt DNA -- Project Intelligence
Scans the project once per session to build a profile
that personalizes every prompt with real codebase context.
"""

import json
import sys
import os
import subprocess
from pathlib import Path

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
DNA_CACHE_FILE = ".claude/prompt-dna.json"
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


def _write_file_secure(path, content, encoding="utf-8"):
    """Write a file with restrictive permissions (owner-only read/write)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


# ──────────────────────────────────────────────
# SCANNERS
# ──────────────────────────────────────────────

def scan_tech_stack(cwd):
    """Detect the project's tech stack."""
    stack = {}
    p = Path(cwd)

    # Node.js / JavaScript / TypeScript
    pkg = p / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return stack
            deps = {}
            for dep_key in ("dependencies", "devDependencies"):
                dep_val = data.get(dep_key, {})
                if isinstance(dep_val, dict):
                    deps.update(dep_val)
            stack["runtime"] = "Node.js"
            stack["language"] = "TypeScript" if (p / "tsconfig.json").exists() else "JavaScript"
            frameworks = []
            framework_map = {
                "next": "Next.js",
                "react": "React",
                "vue": "Vue",
                "express": "Express",
                "fastify": "Fastify",
                "tailwindcss": "Tailwind CSS",
                "prisma": "Prisma ORM",
            }
            for dep_name, display_name in framework_map.items():
                if dep_name in deps:
                    version = deps[dep_name].lstrip("^~")
                    if dep_name in ("next", "react", "vue"):
                        frameworks.append("{} {}".format(display_name, version))
                    else:
                        frameworks.append(display_name)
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
            stack.setdefault("runtime", "Python")
            stack.setdefault("language", "Python")
            break

    # Go
    if (p / "go.mod").exists():
        stack.setdefault("runtime", "Go")
        stack.setdefault("language", "Go")

    # Rust
    if (p / "Cargo.toml").exists():
        stack.setdefault("runtime", "Rust")
        stack.setdefault("language", "Rust")

    return stack


def scan_conventions(cwd):
    """Extract project code conventions."""
    conventions = {}
    p = Path(cwd)

    # ESLint
    eslint_files = [".eslintrc.js", ".eslintrc.json", ".eslintrc.yml", "eslint.config.js", "eslint.config.mjs"]
    for f in eslint_files:
        if (p / f).exists():
            conventions["linter"] = "ESLint"
            break

    # Prettier
    prettier_files = [".prettierrc", ".prettierrc.json", "prettier.config.js"]
    for f in prettier_files:
        if (p / f).exists():
            conventions["formatter"] = "Prettier"
            try:
                if f.endswith(".json"):
                    cfg = json.loads((p / f).read_text(encoding="utf-8"))
                    if isinstance(cfg, dict):
                        if cfg.get("singleQuote"):
                            conventions["quotes"] = "single"
                        if cfg.get("semi") is False:
                            conventions["semicolons"] = False
                        if cfg.get("tabWidth"):
                            conventions["indent"] = cfg["tabWidth"]
            except Exception:
                pass
            break

    # CLAUDE.md -- read limited preview, no sensitive data
    claude_md = p / "CLAUDE.md"
    if claude_md.exists():
        try:
            content = claude_md.read_text(encoding="utf-8")[:1000]
            conventions["claude_md_preview"] = content
        except Exception:
            pass

    return conventions


def scan_git_context(cwd):
    """Get recent git context."""
    git = {}
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=cwd, capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            git["branch"] = result.stdout.strip()

        result = subprocess.run(
            ["git", "log", "--oneline", "-5"],
            cwd=cwd, capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            git["recent_commits"] = result.stdout.strip().split("\n")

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
    """Identify main project directories."""
    important_dirs = []
    p = Path(cwd)
    for d in ["src", "app", "pages", "components", "lib", "utils", "api", "server", "client"]:
        if (p / d).is_dir():
            important_dirs.append(d)
    return important_dirs


def build_dna_summary(stack, conventions, git, dirs):
    """Build a compact summary of the project DNA."""
    parts = []

    if stack.get("language"):
        lang = stack["language"]
        frameworks = ", ".join(stack.get("frameworks", []))
        parts.append("Stack: {}".format(lang) + (" + {}".format(frameworks) if frameworks else ""))

    if stack.get("test_framework"):
        parts.append("Tests: {}".format(stack["test_framework"]))

    if conventions.get("linter") or conventions.get("formatter"):
        tools = []
        if conventions.get("linter"):
            tools.append(conventions["linter"])
        if conventions.get("formatter"):
            tools.append(conventions["formatter"])
        parts.append("Tools: {}".format(", ".join(tools)))

    if conventions.get("quotes"):
        parts.append("Quotes: {}".format(conventions["quotes"]))

    if git.get("branch"):
        parts.append("Branch: {}".format(git["branch"]))

    if git.get("modified_files"):
        files = ", ".join(git["modified_files"][:3])
        parts.append("Modified: {}".format(files))

    if dirs:
        parts.append("Structure: /{}".format(", /".join(dirs[:4])))

    return " | ".join(parts)


def save_dna(dna, cwd):
    """Save DNA to cache file."""
    cache_path = Path(cwd) / DNA_CACHE_FILE
    _write_file_secure(cache_path, json.dumps(dna, indent=2, ensure_ascii=False))


def load_dna(cwd):
    """Load DNA from cache if recent (< 30 min)."""
    import time
    cache_path = Path(cwd) / DNA_CACHE_FILE
    if not cache_path.exists():
        return None
    age = time.time() - cache_path.stat().st_mtime
    if age > 1800:  # 30 minutes
        return None
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
        return None
    except Exception:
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

    # Already scanned this session? (via file cache < 30 min)
    cached = load_dna(cwd)
    if cached:
        summary = cached.get("summary", "")
        if summary:
            print("[PROJECT DNA] Project context: {}".format(summary))
        sys.exit(0)

    # First scan of the session
    print(color("\n[DNA] Scanning project...", "bold", "cyan"), file=sys.stderr)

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

    # Display what was detected
    detected = []
    if stack.get("language"):
        detected.append(stack["language"])
    if stack.get("frameworks"):
        detected.extend(stack["frameworks"][:2])
    if git.get("branch"):
        detected.append("branch {}".format(git["branch"]))

    if detected:
        print(color("   Detected: {}".format(", ".join(detected)), "dim"), file=sys.stderr)
    print(color("   DNA ready -- every prompt will be personalized.\n", "green"), file=sys.stderr)

    # Inject into Claude context
    if summary:
        print("[PROJECT DNA] Project context to personalize your responses: {}".format(summary))


if __name__ == "__main__":
    main()
