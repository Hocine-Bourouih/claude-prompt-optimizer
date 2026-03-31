---
name: optimizer
description: Commandes du Prompt Optimizer. Usage : /optimizer stats | reset | config
---

# Prompt Optimizer — Commandes disponibles

## /optimizer stats
Affiche les statistiques de tokens économisés depuis l'installation.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/hooks/show_stats.py
```

## /optimizer reset
Remet les statistiques à zéro.

```bash
rm -f .claude/optimizer-stats.json && echo "✅ Stats réinitialisées."
```

## /optimizer config
Ouvre ou crée le fichier de config du projet.

```bash
test -f .claude/prompt-optimizer.json \
  && cat .claude/prompt-optimizer.json \
  || echo '{"enabled":true,"model":"claude-haiku-4-5-20251001","min_prompt_length":15,"auto_apply":false,"bypass_prefixes":["/","#","*","!"],"timeout_seconds":15}' \
     | tee .claude/prompt-optimizer.json
```

## /optimizer off
Désactive le plugin pour ce projet (sans désinstaller).

```bash
python3 -c "
import json; from pathlib import Path
p = Path('.claude/prompt-optimizer.json')
cfg = json.loads(p.read_text()) if p.exists() else {}
cfg['enabled'] = False
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(cfg, indent=2))
print('⏸️  Plugin désactivé pour ce projet.')
"
```

## /optimizer on
Réactive le plugin.

```bash
python3 -c "
import json; from pathlib import Path
p = Path('.claude/prompt-optimizer.json')
cfg = json.loads(p.read_text()) if p.exists() else {}
cfg['enabled'] = True
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(cfg, indent=2))
print('▶️  Plugin réactivé.')
"
```
