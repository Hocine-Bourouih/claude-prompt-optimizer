<div align="center">

# ⚡ Claude Prompt Optimizer

**Écris en langage naturel. On s'occupe du reste.**

[![Tests](https://img.shields.io/badge/tests-93%20passed-brightgreen?style=flat-square)](tests/)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue?style=flat-square)](https://python.org)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-orange?style=flat-square)](https://code.claude.com)
[![License](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)](LICENSE)

*Le seul plugin Claude Code qui optimise tes prompts ET préserve ta mémoire de session.*

[Installation](#installation) · [Fonctionnalités](#fonctionnalités) · [Configuration](#configuration) · [Contribuer](#contribuer)

</div>

---

## Le problème

Tu paies $20–$200/mois pour Claude Code. Et pourtant :

- **Tes prompts vagues** forcent Claude à deviner → plusieurs allers-retours → tokens brûlés
- **La compaction automatique** efface tout à mi-session → tu dois tout réexpliquer
- **Aucune visibilité** sur ce que tu consommes → quota épuisé sans le voir venir
- **Claude ne connaît pas ton projet** → réponses génériques au lieu de spécifiques

> *"Claude Code has better quality but hits usage limits too quickly to be a daily driver."*
> — Reddit r/ClaudeCode, consensus mars 2026

**Ce plugin résout tout ça. En une commande.**

---

## Ce que ça fait

### ⚡ Optimisation de prompt

Tu écris naturellement. Le plugin propose une version optimisée et te demande si tu veux l'utiliser.

```
Tu tapes :   "fix the login bug"

┌──────────────────────────────────────────────────────────────┐
│  ⚡ PROMPT OPTIMIZER                                         │
│                                                              │
│  ● Original  : fix the login bug                             │
│  ● Optimisé  : Debug login authentication bug. Trace through │
│                JWT validation, session handling in /src/auth/ │
│                Output: root cause + fix. Stack: Next.js 14.  │
│                                                              │
│  📊 4 → 31 tokens  (+contexte enrichi)                       │
│                                                              │
│  [↵ Entrée] Utiliser  [s] Garder  [e] Éditer  →             │
└──────────────────────────────────────────────────────────────┘
```

Le prompt optimisé mentionne automatiquement Next.js 14, TypeScript, et `/src/auth/` — parce que le plugin **connaît ton projet**.

---

### 🧬 Prompt DNA (intelligent par projet)

Au démarrage, le plugin scanne ton projet silencieusement :

| Détecté | Utilisé pour |
|---|---|
| `package.json` → Next.js 14, Tailwind | Préciser la stack |
| `tsconfig.json` | Mentionner TypeScript strict |
| `.eslintrc`, `.prettierrc` | Ajouter les contraintes de style |
| `CLAUDE.md` | Respecter tes conventions |
| `git branch` + fichiers modifiés | Contextualiser la tâche |

Chaque prompt est **personnalisé pour ton codebase**, pas pour un projet imaginaire.

---

### 🛡️ Anti-Compaction Guardian

La compaction automatique efface tout. C'est le pain point #1 de la communauté Claude Code.

Le Guardian intercepte le hook `PreCompact`, extrait les décisions importantes, et les sauvegarde avant que Claude oublie.

```
🛡️  Anti-Compaction Guardian activé...
   📖 Analyse de la session en cours...
   💾 4 sections sauvegardées dans .claude/session-memory.md
   ✅ Contexte préservé !
```

À la session suivante, la mémoire est restaurée automatiquement. **Plus besoin de tout réexpliquer.**

---

### 📊 Stats tokens

```bash
/optimizer stats

  📝 47 prompts analysés
  ✅ 38 optimisés  (81%)  ████████████████░░░░
  💰 2,350 tokens économisés  (−29%)
  💵 Coût évité : ~$0.0019
```

---

## Installation

**Prérequis :** Claude Code v2.0+, Python 3.8+, `ANTHROPIC_API_KEY` définie.

```bash
git clone https://github.com/ton-pseudo/claude-prompt-optimizer
cd claude-prompt-optimizer
chmod +x install.sh && ./install.sh
```

Redémarre Claude Code. C'est tout.

---

## Utilisation

Le plugin tourne en arrière-plan. Tu n'as rien à faire sauf choisir quand il propose.

### Bypasser

| Préfixe | Effet |
|---|---|
| `/` | Commandes slash — toujours ignorées |
| `*` | Envoyer sans optimisation |
| `#` | Mémorisation |
| `!` | Envoi immédiat |

### Commandes

```bash
/optimizer stats    # Dashboard tokens
/optimizer off      # Désactiver ce projet
/optimizer on       # Réactiver
/optimizer config   # Voir/créer la config
/optimizer reset    # Remettre les stats à zéro
```

---

## Configuration

Fichier `.claude/prompt-optimizer.json` dans ton projet :

```json
{
  "enabled": true,
  "model": "claude-haiku-4-5-20251001",
  "min_prompt_length": 15,
  "auto_apply": false,
  "bypass_prefixes": ["/", "#", "*", "!"],
  "timeout_seconds": 15
}
```

---

## Architecture

```
claude-prompt-optimizer/
├── hooks/
│   ├── optimize_prompt.py      # UserPromptSubmit — optimise + confirme
│   ├── prompt_dna.py           # SessionStart — scanne le projet
│   ├── session_start.py        # SessionStart — restaure la mémoire
│   ├── compaction_guardian.py  # PreCompact — sauvegarde avant oubli
│   └── show_stats.py           # /optimizer stats
├── tests/                      # 93 tests — 100% passing
├── .claude-plugin/             # Manifest + hooks déclarés
├── skills/                     # Skill + slash commands
└── install.sh
```

---

## Tests

```bash
python3 tests/run_tests.py
# ✅ 93 passés en 4.59s
```

Couvre : config, bypass, stats, DNA, cache, API mock (rate limit / timeout / auth error), compaction, restauration mémoire, end-to-end.

---

## FAQ

**Est-ce que ça coûte des tokens ?**
~200–400 tokens par optimisation (Claude Haiku). Largement compensé par la réduction des allers-retours.

**Si l'API est indisponible ?**
Timeout configurable. En cas d'échec, le prompt original passe sans blocage.

**Les fichiers `.claude/` vont dans git ?**
Non, ils sont dans le `.gitignore`.

**Ça marche sur Windows ?**
Oui, avec Python 3.8+ et Claude Code.

---

## Contribuer

PRs bienvenues. Roadmap :

- [ ] Templates par type de tâche (debug / feature / refactor / tests)
- [ ] Mode `--explain` : afficher pourquoi chaque règle a été appliquée
- [ ] Support multilingue (EN/FR/ES/DE)
- [ ] Export stats CSV

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Licence

MIT — fais-en ce que tu veux.

---

<div align="center">

Fait par des devs frustrés de brûler leurs tokens.
**Star ⭐ si ça t'a aidé.**

</div>
