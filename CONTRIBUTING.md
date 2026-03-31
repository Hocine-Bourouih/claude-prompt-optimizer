# Contributing to Claude Prompt Optimizer

Thanks for your interest! This guide explains how to contribute effectively.

---

## Before You Start

- **Bug?** -> Open an issue with the `bug_report` template
- **New feature?** -> Open a `feature_request` issue first to discuss
- **Quick fix (typo, docs)?** -> PR directly, no issue needed

---

## Local Setup

```bash
git clone https://github.com/Hocine-Bourouih/claude-prompt-optimizer
cd claude-prompt-optimizer

# Verify Python 3.8+ is available
python3 --version

# Run tests to confirm everything works
python3 tests/run_tests.py
```

No external dependencies -- Python stdlib only.

---

## Contribution Rules

### Code

- **Compatible with Python 3.8+** -- no `str | None`, no `match/case`
- **No external dependencies** -- only stdlib (`json`, `pathlib`, `urllib`, etc.)
- **Every new function must have a test**
- **Hooks must never block the workflow** -- always `sys.exit(0)` on error, never crash
- **Validate all external input** -- paths, JSON data, API responses
- **Use `_write_file_secure()`** for writing sensitive files (stats, memory, config)

### Tests

```bash
# Run the full suite before every PR
python3 tests/run_tests.py

# All tests must pass -- no exceptions
```

Add your tests to the corresponding file:
- `tests/test_optimize_prompt.py` -- optimization logic, config, stats, API
- `tests/test_prompt_dna.py` -- project scan, DNA cache
- `tests/test_guardian_and_session.py` -- compaction, session memory

### Commits

Format: `type: short description`

```
feat: add template detection for debug prompts
fix: handle empty package.json dependencies
test: add timeout edge case for API call
docs: update config options in README
refactor: extract token counting to shared util
```

Types: `feat`, `fix`, `test`, `docs`, `refactor`, `chore`

---

## Submitting a PR

1. Fork the repo
2. Create a branch: `git checkout -b feat/my-feature`
3. Code + tests
4. `python3 tests/run_tests.py` -- everything must pass
5. PR to `main` with a clear description

### PR Template

```
## What it does
[2-3 line description]

## Why
[What problem it solves]

## Tests added
- [ ] Unit tests for new functions
- [ ] End-to-end tests if a hook was modified
- [ ] All tests pass (`python3 tests/run_tests.py`)

## User impact
[What the user sees differently]
```

---

## Contribution Ideas

These issues are marked `good first issue`:

- **Templates by task type** -- detect "fix", "add", "refactor", "test" and apply the right optimization template
- **`--explain` mode** -- show which rule transformed the prompt
- **Multilingual support** -- system prompt in English/Spanish/German based on locale
- **CSV stats export** -- `/optimizer export` to analyze patterns

More advanced issues (`help wanted`):

- **Vue.js / Svelte / Angular detection** in `prompt_dna.py`
- **Monorepo support** -- detect the active sub-project based on `cwd`
- **Windows testing** -- verify `pathlib` paths on Git Bash

---

## Questions?

Open an issue with the `question` label. We respond within 48h.
