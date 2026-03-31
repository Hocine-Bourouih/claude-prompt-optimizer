<div align="center">

# Claude Prompt Optimizer

**Write naturally. We handle the rest.**

[![Tests](https://github.com/Hocine-Bourouih/claude-prompt-optimizer/actions/workflows/tests.yml/badge.svg)](https://github.com/Hocine-Bourouih/claude-prompt-optimizer/actions)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue?style=flat-square)](https://python.org)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-orange?style=flat-square)](https://code.claude.com)
[![License](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)](LICENSE)

*The only Claude Code plugin that optimizes your prompts AND preserves your session memory.*

[Installation](#installation) · [Features](#features) · [Configuration](#configuration) · [Contributing](#contributing)

</div>

---

## The Problem

You're paying $20-$200/month for Claude Code. And yet:

- **Vague prompts** force Claude to guess -> multiple round-trips -> burned tokens
- **Auto-compaction** erases everything mid-session -> you have to re-explain your entire project
- **Zero visibility** on what you consume -> quota exhausted without warning
- **Claude doesn't know your project** -> generic answers instead of specific ones

> *"Claude Code has better quality but hits usage limits too quickly to be a daily driver."*
> -- Reddit r/ClaudeCode, consensus March 2026

**This plugin fixes all of that. In one command.**

---

## Features

### Prompt Optimization

You write naturally. The plugin proposes an optimized version and asks if you want to use it.

```
You type:   "fix the login bug"

--------------------------------------------------------------
  PROMPT OPTIMIZER
--------------------------------------------------------------

  Original  : fix the login bug
  Optimized : Debug login authentication bug. Trace through
              JWT validation, session handling in /src/auth/.
              Output: root cause + fix. Stack: Next.js 14.

  4 -> 31 tokens  (+enriched context)

  [Enter] Use  [s] Skip  [e] Edit  ->
--------------------------------------------------------------
```

The optimized prompt automatically mentions Next.js 14, TypeScript, and `/src/auth/` -- because the plugin **knows your project**.

---

### Prompt DNA (Project-Aware Intelligence)

At startup, the plugin silently scans your project:

| Detected | Used For |
|---|---|
| `package.json` -> Next.js 14, Tailwind | Specify the stack |
| `tsconfig.json` | Mention TypeScript strict |
| `.eslintrc`, `.prettierrc` | Add style constraints |
| `CLAUDE.md` | Respect your conventions |
| `git branch` + modified files | Contextualize the task |

Every prompt is **personalized for your codebase**, not for an imaginary project.

---

### Anti-Compaction Guardian

Auto-compaction erases everything. It's the #1 pain point of the Claude Code community.

The Guardian intercepts the `PreCompact` hook, extracts important decisions, and saves them before Claude forgets.

```
[Guardian] Anti-Compaction Guardian activated...
   Analyzing session...
   4 sections saved to .claude/session-memory.md
   Context preserved!
```

At the next session, memory is restored automatically. **No more re-explaining everything.**

---

### Token Stats

```bash
/optimizer stats

  Prompts analyzed  : 47
  Optimized         : 38  (81%)  ################----
  Saved             : 2,350 tokens  (-29%)
  Cost avoided      : ~$0.0019
```

---

## Installation

**Prerequisites:** Claude Code v2.0+, Python 3.8+, `ANTHROPIC_API_KEY` set.

```bash
git clone https://github.com/Hocine-Bourouih/claude-prompt-optimizer
cd claude-prompt-optimizer
chmod +x install.sh && ./install.sh
```

Restart Claude Code. That's it.

---

## Usage

The plugin runs in the background. You don't have to do anything except choose when it proposes.

### Bypass Prefixes

| Prefix | Effect |
|---|---|
| `/` | Slash commands -- always ignored |
| `*` | Send without optimization |
| `#` | Memorization |
| `!` | Immediate send |

### Commands

```bash
/optimizer stats    # Token dashboard
/optimizer off      # Disable for this project
/optimizer on       # Re-enable
/optimizer config   # View/create config
/optimizer reset    # Reset stats to zero
```

---

## Configuration

File `.claude/prompt-optimizer.json` in your project:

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

## Security

This plugin follows security best practices:

- **Path validation**: All file paths are validated to prevent directory traversal attacks
- **Input size limits**: stdin reads are capped at 1 MB to prevent memory exhaustion
- **File permissions**: Sensitive files (stats, memory, DNA cache) are created with `0600` permissions (owner-only)
- **API key validation**: Basic format validation before making API calls
- **Config allowlist**: Only known configuration keys are accepted
- **Transcript validation**: Transcript paths are restricted to project, `~/.claude/`, or temp directories
- **Prompt truncation**: Prompts are truncated to 10KB before API calls to prevent abuse
- **Graceful degradation**: All errors fail silently -- never blocks your workflow

---

## Architecture

```
claude-prompt-optimizer/
├── hooks/
│   ├── optimize_prompt.py      # UserPromptSubmit -- optimize + confirm
│   ├── prompt_dna.py           # SessionStart -- scan the project
│   ├── session_start.py        # SessionStart -- restore memory
│   ├── compaction_guardian.py   # PreCompact -- save before forgetting
│   └── show_stats.py           # /optimizer stats
├── tests/                      # 92 tests -- 100% passing
├── .claude-plugin/             # Manifest + declared hooks
├── skills/                     # Skill + slash commands
└── install.sh
```

---

## Tests

```bash
python3 tests/run_tests.py
# 92 passed
```

Covers: config, bypass, stats, DNA, cache, API mock (rate limit / timeout / auth error), compaction, memory restoration, end-to-end.

---

## FAQ

**Does this cost tokens?**
~200-400 tokens per optimization (Claude Haiku). Easily offset by reducing round-trips.

**What if the API is unavailable?**
Configurable timeout. On failure, the original prompt passes through without blocking.

**Do `.claude/` files go into git?**
No, they're in `.gitignore`.

**Does it work on Windows?**
Yes, with Python 3.8+ and Claude Code.

---

## Contributing

PRs welcome. Roadmap:

- [ ] Templates by task type (debug / feature / refactor / tests)
- [ ] `--explain` mode: show why each rule was applied
- [ ] Multilingual support (EN/FR/ES/DE)
- [ ] CSV stats export

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## License

MIT -- do whatever you want with it.

---

<div align="center">

Built by devs tired of burning their tokens.
**Star if it helped you.**

</div>
