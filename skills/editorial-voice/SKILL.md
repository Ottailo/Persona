---
name: editorial-voice
description: Audit prose for AI tells, burstiness, and rewrite fidelity using persona.py humanize-lint, voice-score, and fidelity-check.
---

# Editorial Voice Skill

## Workflow
1. Run `python persona.py humanize-lint <draft.md>` to catch AI-tell phrases and flat sentence cadence.
2. Run `python persona.py voice-score <draft.md>` and `fidelity-check` after editing to ensure numbers, URLs, and code tokens are preserved.
