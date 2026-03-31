---
name: optimizer
description: Prompt Optimizer commands. Usage: /optimizer stats | reset | config
---

# Prompt Optimizer -- Available Commands

## /optimizer stats
Display token savings statistics since installation.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/hooks/show_stats.py
```

## /optimizer reset
Reset all statistics to zero.

```bash
rm -f .claude/optimizer-stats.json && echo "Stats reset."
```

## /optimizer config
View or create the project configuration file.

```bash
test -f .claude/prompt-optimizer.json \
  && cat .claude/prompt-optimizer.json \
  || echo '{"enabled":true,"model":"claude-haiku-4-5-20251001","min_prompt_length":15,"auto_apply":false,"bypass_prefixes":["/","#","*","!"],"timeout_seconds":15}' \
     | tee .claude/prompt-optimizer.json
```

## /optimizer off
Disable the plugin for this project (without uninstalling).

```bash
python3 -c "
import json; from pathlib import Path
p = Path('.claude/prompt-optimizer.json')
cfg = json.loads(p.read_text()) if p.exists() else {}
cfg['enabled'] = False
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(cfg, indent=2))
print('Plugin disabled for this project.')
"
```

## /optimizer on
Re-enable the plugin.

```bash
python3 -c "
import json; from pathlib import Path
p = Path('.claude/prompt-optimizer.json')
cfg = json.loads(p.read_text()) if p.exists() else {}
cfg['enabled'] = True
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(cfg, indent=2))
print('Plugin re-enabled.')
"
```
