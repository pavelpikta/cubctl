@AGENTS.md

## Claude Code notes
- Use plan mode for changes touching several files or the public CLI/client surface.
- Ask before any commit, push, tag, release or merge.
- Playbooks and roles are in `.agents/` (`skills/`, `agents/`); `.claude/skills` and `.claude/agents` are symlinks to them.
- Shared permissions are in `.claude/settings.json`; personal overrides go to `.claude/settings.local.json` (git-ignored).
