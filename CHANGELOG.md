# Changelog

Toutes les modifications notables de ce projet sont documentées ici.
Format basé sur [Keep a Changelog](https://keepachangelog.com/fr/1.0.0/).

---

## [1.0.0] — 2026-03-30

### Ajouté
- **Optimisation de prompt** via hook `UserPromptSubmit` — affiche le diff, demande confirmation
- **Prompt DNA** — scan automatique du projet au démarrage (stack, frameworks, conventions, git)
- **Anti-Compaction Guardian** — sauvegarde la mémoire de session avant chaque compaction
- **Restauration de session** — réinjecte le contexte au démarrage si une mémoire existe
- **Stats tokens** — tracking de l'économie réalisée, accessible via `/optimizer stats`
- **Commandes `/optimizer`** — `stats`, `on`, `off`, `config`, `reset`
- **Config par projet** — `.claude/prompt-optimizer.json` avec merge des defaults
- **Mode `auto_apply`** — appliquer sans confirmation (désactivé par défaut)
- **Bypass par préfixe** — `/`, `#`, `*`, `!` court-circuitent le hook
- **Gestion d'erreurs robuste** — rate limit 429, auth 401, timeout, réseau — jamais de blocage
- **93 tests** couvrant config, bypass, stats, DNA, cache, API mock, end-to-end
- **CI GitHub Actions** — tests sur Python 3.8/3.10/3.12 × Ubuntu/macOS/Windows
