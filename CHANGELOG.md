# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.1.0] -- 2026-03-31

### Added
- **Security hardening**: path traversal protection, input size limits (1 MB), file permissions (0600), API key validation, config key allowlist, transcript path validation, prompt truncation (10 KB)
- **Security section** in README documenting all protections

### Fixed
- **install.sh now registers ALL 3 hooks** (SessionStart, UserPromptSubmit, PreCompact) -- previously only registered UserPromptSubmit
- Fixed GitHub username references (`ton-pseudo` -> `Hocine-Bourouih`)
- Fixed test count (92, not 93)
- `show_stats.py` now uses `sys.stderr` consistently with other hooks

### Changed
- **All documentation and UI translated to English** for international audience
- System prompts switched to English for better optimization quality
- Version bumped to 1.1.0

---

## [1.0.0] -- 2026-03-30

### Added
- **Prompt optimization** via `UserPromptSubmit` hook -- shows diff, asks for confirmation
- **Prompt DNA** -- automatic project scan at startup (stack, frameworks, conventions, git)
- **Anti-Compaction Guardian** -- saves session memory before each compaction
- **Session restoration** -- re-injects context at startup if memory exists
- **Token stats** -- tracking savings, accessible via `/optimizer stats`
- **`/optimizer` commands** -- `stats`, `on`, `off`, `config`, `reset`
- **Per-project config** -- `.claude/prompt-optimizer.json` with defaults merge
- **`auto_apply` mode** -- apply without confirmation (disabled by default)
- **Bypass prefixes** -- `/`, `#`, `*`, `!` short-circuit the hook
- **Robust error handling** -- rate limit 429, auth 401, timeout, network -- never blocks
- **92 tests** covering config, bypass, stats, DNA, cache, API mock, end-to-end
- **GitHub Actions CI** -- tests on Python 3.8/3.10/3.12 x Ubuntu/macOS/Windows
