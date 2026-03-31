# Submission -- Claude Code Plugin Marketplace

## Plugin Information

**Name**: `claude-prompt-optimizer`
**Version**: `1.1.0`
**Category**: Productivity / Token Optimization
**Tags**: `prompt-engineering`, `token-optimization`, `memory`, `context`, `dx`

## Short Description (< 100 characters)

```
Automatically optimizes your prompts. Preserves your session memory.
```

## Long Description

Claude Prompt Optimizer is an open-source plugin that improves every Claude Code interaction on three axes:

**1. Prompt Optimization** -- Intercepts your prompts before sending, proposes an optimized version following Anthropic best practices (XML tags, precise context, output format), and asks for confirmation. Compatible with your project context via Prompt DNA.

**2. Prompt DNA** -- Scans your project at startup (tech stack, frameworks, ESLint/Prettier conventions, CLAUDE.md, git branch) and personalizes each optimization with real codebase context.

**3. Anti-Compaction Guardian** -- Solves the #1 pain point of the Claude Code community: compaction that erases everything. Automatically saves important decisions before each compaction and restores them at the next session.

## Hooks Used

- `SessionStart` -- DNA scan + memory restoration
- `UserPromptSubmit` -- optimization + confirmation
- `PreCompact` -- session memory save

## Prerequisites

- Claude Code v2.0+
- Python 3.8+
- `ANTHROPIC_API_KEY`

## Installation

```bash
git clone https://github.com/Hocine-Bourouih/claude-prompt-optimizer
cd claude-prompt-optimizer && ./install.sh
```

## Links

- **GitHub**: https://github.com/Hocine-Bourouih/claude-prompt-optimizer
- **License**: MIT
- **Tests**: 92 tests, 100% passing

## Screenshots / Demo

[Add terminal GIF or screenshot after publication]

## Marketplace Submission Checklist

- [x] Valid `plugin.json` with name, version, description
- [x] `hooks.json` with declared events
- [x] `README.md` with clear installation instructions
- [x] `LICENSE` MIT
- [x] Automated tests (92 tests, GitHub Actions CI)
- [x] `.gitignore` -- no sensitive files committed
- [x] No external dependencies (Python stdlib only)
- [x] Silent fallback if API unavailable
- [x] Compatible with Python 3.8+ (no Python 3.10+ syntax)
- [x] Compatible with macOS / Linux / Windows
- [x] Security hardened (path validation, input limits, file permissions)
