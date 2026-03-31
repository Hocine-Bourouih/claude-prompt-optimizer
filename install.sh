#!/usr/bin/env bash
# install.sh — Claude Prompt Optimizer
set -e

PLUGIN_DIR="$HOME/.claude/plugins/claude-prompt-optimizer"
SETTINGS="$HOME/.claude/settings.json"

echo ""
echo "⚡ Installation de claude-prompt-optimizer..."
echo ""

# 1. Copier le plugin dans ~/.claude/plugins/
mkdir -p "$HOME/.claude/plugins"
cp -r "$(dirname "$0")" "$PLUGIN_DIR"
chmod +x "$PLUGIN_DIR/hooks/optimize_prompt.py"

# 2. Vérifier que ANTHROPIC_API_KEY est définie
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "⚠️  ANTHROPIC_API_KEY non détectée."
  echo "   Ajoute-la dans ton shell : export ANTHROPIC_API_KEY=sk-ant-..."
  echo "   Le plugin nécessite cette clé pour optimiser tes prompts."
  echo ""
fi

# 3. Enregistrer le hook dans ~/.claude/settings.json
if [ ! -f "$SETTINGS" ]; then
  echo '{}' > "$SETTINGS"
fi

# Utiliser Python pour modifier le JSON proprement
python3 - <<PYEOF
import json, os

settings_path = os.path.expanduser("~/.claude/settings.json")
plugin_root = os.path.expanduser("~/.claude/plugins/claude-prompt-optimizer")

with open(settings_path) as f:
    settings = json.load(f)

hook_command = f"python3 {plugin_root}/hooks/optimize_prompt.py"
hook_entry = {"type": "command", "command": hook_command}
hook_block = {"hooks": [hook_entry]}

hooks = settings.setdefault("hooks", {})
submit_hooks = hooks.setdefault("UserPromptSubmit", [])

# Éviter les doublons
already_registered = any(
    h.get("hooks", [{}])[0].get("command", "") == hook_command
    for h in submit_hooks
    if h.get("hooks")
)

if not already_registered:
    submit_hooks.append(hook_block)
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
    print("✅ Hook enregistré dans ~/.claude/settings.json")
else:
    print("ℹ️  Hook déjà enregistré, rien à faire.")
PYEOF

echo ""
echo "✅ Installation terminée !"
echo ""
echo "   Redémarre Claude Code puis tape un prompt pour voir la magie."
echo "   Pour bypasser l'optimisation : commence par /, *, # ou !"
echo ""
