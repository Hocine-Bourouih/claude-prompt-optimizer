---
name: prompt-optimizer
description: Guides Claude on how to interpret optimized prompts injected by the hook.
---

# Prompt Optimizer Skill

When you see a message starting with `[PROMPT OPTIMIZER]`, it means the user has approved an improved version of their original prompt.

## Expected Behavior

- Use the optimized prompt as the primary instruction
- Ignore the original prompt if `[PROMPT OPTIMIZER]` context is present
- Respond directly to the request without mentioning the optimization
- Preserve the user's style and intent, even in the optimized version
