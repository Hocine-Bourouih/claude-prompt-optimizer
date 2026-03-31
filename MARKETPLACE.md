# Soumission — Claude Code Plugin Marketplace

## Informations du plugin

**Nom** : `claude-prompt-optimizer`
**Version** : `1.0.0`
**Catégorie** : Productivity / Token Optimization
**Tags** : `prompt-engineering`, `token-optimization`, `memory`, `context`, `dx`

## Description courte (< 100 caractères)

```
Optimise tes prompts automatiquement. Préserve ta mémoire de session.
```

## Description longue

Claude Prompt Optimizer est un plugin open-source qui améliore chaque interaction avec Claude Code sur trois axes :

**1. Optimisation de prompt** — Intercepte tes prompts avant envoi, propose une version optimisée selon les best practices Anthropic (XML tags, contexte précis, format de sortie), et te demande confirmation. Compatible avec le contexte de ton projet grâce au Prompt DNA.

**2. Prompt DNA** — Scanne ton projet au démarrage (stack technique, frameworks, conventions ESLint/Prettier, CLAUDE.md, branche git) et personnalise chaque optimisation avec le vrai contexte de ton codebase.

**3. Anti-Compaction Guardian** — Résout le pain point #1 de la communauté Claude Code : la compaction qui efface tout. Sauvegarde automatiquement les décisions importantes avant chaque compaction et les restaure à la session suivante.

## Hooks utilisés

- `SessionStart` — scan DNA + restauration mémoire
- `UserPromptSubmit` — optimisation + confirmation
- `PreCompact` — sauvegarde mémoire de session

## Prérequis

- Claude Code v2.0+
- Python 3.8+
- `ANTHROPIC_API_KEY`

## Installation

```bash
git clone https://github.com/ton-pseudo/claude-prompt-optimizer
cd claude-prompt-optimizer && ./install.sh
```

## Liens

- **GitHub** : https://github.com/ton-pseudo/claude-prompt-optimizer
- **License** : MIT
- **Tests** : 93 tests, 100% passing

## Screenshots / Demo

[Ajouter GIF ou screenshot du terminal après publication]

## Checklist soumission marketplace

- [x] `plugin.json` valide avec name, version, description
- [x] `hooks.json` avec événements déclarés
- [x] `README.md` avec instructions d'installation claires
- [x] `LICENSE` MIT
- [x] Tests automatisés (93 tests, CI GitHub Actions)
- [x] `.gitignore` — aucun fichier sensible commité
- [x] Pas de dépendances externes (stdlib Python uniquement)
- [x] Fallback silencieux si API indisponible
- [x] Compatible Python 3.8+ (pas de syntax Python 3.10+)
- [x] Compatible macOS / Linux / Windows
