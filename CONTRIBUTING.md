# Contribuer à Claude Prompt Optimizer

Merci de l'intérêt ! Ce guide explique comment contribuer efficacement.

---

## Avant de commencer

- **Bug ?** → Ouvre une issue avec le template `bug_report`
- **Nouvelle feature ?** → Ouvre une issue `feature_request` d'abord pour en discuter
- **Fix rapide (typo, doc) ?** → PR directement, pas besoin d'issue

---

## Setup local

```bash
git clone https://github.com/ton-pseudo/claude-prompt-optimizer
cd claude-prompt-optimizer

# Vérifier que Python 3.8+ est dispo
python3 --version

# Lancer les tests pour confirmer que tout est OK
python3 tests/run_tests.py
```

Aucune dépendance externe — la stdlib Python suffit.

---

## Règles de contribution

### Code

- **Compatible Python 3.8+** — pas de `str | None`, pas de `match/case`
- **Pas de dépendances externes** — uniquement la stdlib (`json`, `pathlib`, `urllib`, etc.)
- **Chaque nouvelle fonction doit avoir un test**
- **Les hooks ne doivent jamais bloquer le workflow** — toujours `sys.exit(0)` en cas d'erreur, jamais de crash

### Tests

```bash
# Lancer toute la suite avant chaque PR
python3 tests/run_tests.py

# Tous les tests doivent passer — aucune exception
```

Ajoute tes tests dans le fichier correspondant :
- `tests/test_optimize_prompt.py` → logique d'optimisation, config, stats, API
- `tests/test_prompt_dna.py` → scan projet, cache DNA
- `tests/test_guardian_and_session.py` → compaction, mémoire de session

### Commits

Format : `type: description courte`

```
feat: add template detection for debug prompts
fix: handle empty package.json dependencies
test: add timeout edge case for API call
docs: update config options in README
refactor: extract token counting to shared util
```

Types : `feat`, `fix`, `test`, `docs`, `refactor`, `chore`

---

## Soumettre une PR

1. Fork le repo
2. Crée une branche : `git checkout -b feat/mon-feature`
3. Code + tests
4. `python3 tests/run_tests.py` → tout doit passer
5. PR vers `main` avec une description claire

### Template de PR

```
## Ce que ça fait
[Description en 2-3 lignes]

## Pourquoi
[Quel problème ça résout]

## Tests ajoutés
- [ ] Tests unitaires pour les nouvelles fonctions
- [ ] Tests end-to-end si hook modifié
- [ ] Tous les tests passent (`python3 tests/run_tests.py`)

## Impact utilisateur
[Ce que l'utilisateur voit de différent]
```

---

## Idées de contributions

Ces issues sont marquées `good first issue` :

- **Templates par type de tâche** — détecter "fix", "add", "refactor", "test" et appliquer le bon template d'optimisation
- **Mode `--explain`** — afficher quelle règle a transformé le prompt
- **Support multilingue** — system prompt en anglais/espagnol/allemand selon la locale
- **Export stats CSV** — `/optimizer export` pour analyser ses patterns

Issues plus avancées (`help wanted`) :

- **Détection Vue.js / Svelte / Angular** dans `prompt_dna.py`
- **Support monorepo** — détecter le sous-projet actif selon le `cwd`
- **Tests sur Windows** — vérifier les chemins `pathlib` sur Git Bash

---

## Questions ?

Ouvre une issue avec le label `question`. On répond sous 48h.
