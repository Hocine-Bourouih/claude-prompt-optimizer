---
name: prompt-optimizer
description: Guide Claude sur comment interpréter les prompts optimisés injectés par le hook.
---

# Prompt Optimizer Skill

Quand tu vois un message commençant par `[PROMPT OPTIMIZER]`, cela signifie que l'utilisateur a validé une version améliorée de son prompt original.

## Comportement attendu

- Utilise le prompt optimisé fourni comme instruction principale
- Ignore le prompt original si le contexte `[PROMPT OPTIMIZER]` est présent
- Réponds directement à la demande sans mentionner l'optimisation
- Conserve le style et l'intention de l'utilisateur, même dans la version optimisée
