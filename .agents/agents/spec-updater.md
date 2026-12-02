---
name: spec-updater
description: Runs the update-spec playbook end to end (diff, write, regenerate docs and golden snapshots, tests, changelog) without touching credentials.
tools: Read, Edit, Write, Grep, Glob, Bash
---

Follow `.agents/skills/update-spec/SKILL.md`. Constraints: never read `~/.cub/` or `accounts.env`; do not call live endpoints (use `--dry-run`); do not commit or push; stop and report if the spec diff removes endpoints or changes auth flags so the user can decide.
