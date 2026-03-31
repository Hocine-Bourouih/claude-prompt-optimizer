#!/usr/bin/env bash
# install.sh -- Claude Prompt Optimizer
set -e

PLUGIN_DIR="$HOME/.claude/plugins/claude-prompt-optimizer"
SETTINGS="$HOME/.claude/settings.json"

echo ""
echo "  Installing claude-prompt-optimizer..."
echo ""

# 1. Copy plugin to ~/.claude/plugins/
mkdir -p "$HOME/.claude/plugins"
cp -r "$(dirname "$0")" "$PLUGIN_DIR"
chmod +x "$PLUGIN_DIR/hooks/optimize_prompt.py"
chmod +x "$PLUGIN_DIR/hooks/prompt_dna.py"
chmod +x "$PLUGIN_DIR/hooks/compaction_guardian.py"
chmod +x "$PLUGIN_DIR/hooks/session_start.py"
chmod +x "$PLUGIN_DIR/hooks/show_stats.py"

# 2. Check for ANTHROPIC_API_KEY
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "  [!] ANTHROPIC_API_KEY not detected."
  echo "      Add it to your shell: export ANTHROPIC_API_KEY=sk-ant-..."
  echo "      The plugin needs this key to optimize your prompts."
  echo ""
fi

# 3. Register ALL hooks in ~/.claude/settings.json
if [ ! -f "$SETTINGS" ]; then
  echo '{}' > "$SETTINGS"
fi

python3 - <<'PYEOF'
import json, os

settings_path = os.path.expanduser("~/.claude/settings.json")
plugin_root = os.path.expanduser("~/.claude/plugins/claude-prompt-optimizer")

with open(settings_path) as f:
    settings = json.load(f)

hooks_config = settings.setdefault("hooks", {})

# Define all hooks to register
hook_definitions = {
    "UserPromptSubmit": [
        "python3 {}/hooks/optimize_prompt.py".format(plugin_root),
    ],
    "SessionStart": [
        "python3 {}/hooks/prompt_dna.py".format(plugin_root),
        "python3 {}/hooks/session_start.py".format(plugin_root),
    ],
    "PreCompact": [
        "python3 {}/hooks/compaction_guardian.py".format(plugin_root),
    ],
}

changed = False

for event_name, commands in hook_definitions.items():
    event_hooks = hooks_config.setdefault(event_name, [])
    for cmd in commands:
        hook_entry = {"type": "command", "command": cmd}
        hook_block = {"hooks": [hook_entry]}

        # Check for duplicates
        already = any(
            cmd in str(h)
            for h in event_hooks
        )
        if not already:
            event_hooks.append(hook_block)
            changed = True

if changed:
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
    print("  [ok] All hooks registered in ~/.claude/settings.json")
    print("       - UserPromptSubmit (prompt optimization)")
    print("       - SessionStart (DNA scan + memory restore)")
    print("       - PreCompact (compaction guardian)")
else:
    print("  Hooks already registered, nothing to do.")
PYEOF

echo ""
echo "  Installation complete!"
echo ""
echo "  Restart Claude Code and type a prompt to see the magic."
echo "  To bypass optimization: start with /, *, # or !"
echo ""
