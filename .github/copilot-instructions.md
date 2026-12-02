# Copilot instructions

Follow [`AGENTS.md`](../AGENTS.md), the single source of project rules; playbooks are in [`.agents/`](../.agents/README.md).

- Python 3.10+, ruff (F, E9, B), line length 120.
- `src/cubctl/api_spec.json` is the source of truth; `docs/commands.md` and `tests/golden/help.json` are generated.
- Never expose tokens, device codes, `~/.cub/config.json` or `accounts.env`; use `cub.best`, never a private mirror hostname.
- Before proposing a change as done: `ruff check src tests` and `pytest -m "not integration"`.
