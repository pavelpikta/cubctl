# .agents

Tool-neutral playbooks for AI assistants working on cubctl. Project rules are in [`../AGENTS.md`](../AGENTS.md); nothing here repeats them.

| Path | Purpose |
|------|---------|
| `skills/<name>/SKILL.md` | Step-by-step playbooks: `update-spec`, `add-command`, `add-client-method`, `release`, `config-migration` |
| `agents/*.md` | Role definitions: `reviewer`, `spec-updater`, `release-manager` |
| `prompts/*.md` | Templates: PR description, commit message, changelog entry |

## How tools consume this
- **Claude Code**: `.claude/skills` and `.claude/agents` are symlinks to `skills/` and `agents/`. On a checkout without symlink support (Windows), copy the directories instead.
- **Codex / others**: read `AGENTS.md`, then open the relevant `SKILL.md` by name.
- **Cursor / Copilot**: `.cursor/rules/` and `.github/copilot-instructions.md` point to `AGENTS.md`.

Skill files start with frontmatter (`name`, `description`); roles also list `tools`. Keep them short and keep commands copy-exact.

## MCP
`.mcp.json` at the repo root is intentionally empty: the project needs no MCP server. Add servers there if needed; never put tokens in it (use environment variables).
