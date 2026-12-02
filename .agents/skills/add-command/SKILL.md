---
name: add-command
description: Add a hand-written CLI command group to cubctl (cli/commands/<name>.py with register/run), with tests and regenerated docs. Use when a typed spec-generated command is not enough.
---

# add-command

First check `python -m cubctl <category> --help`: spec-generated commands may already cover it.

1. Create `src/cubctl/cli/commands/<name>.py`. Copy the shape of `card.py`: a `HANDLERS` dict `{action: lambda client, args: client.method(...)}`, `run = make_run(HANDLERS)`, and `register(sub, auth_parent, common_parent)` adding the parser and sub-actions with `parents=[auth_parent]`.
2. Destructive actions: name them so `DESTRUCTIVE` in `cli/context.py` matches (remove/delete/clear/…) or call `confirm_destructive`; add `add_yes_flag`.
3. List the module in the import/loop in `src/cubctl/cli/__init__.py`.
4. Client side: add the typed method (see `add-client-method`).
5. Tests in `tests/` with a fake client or mocked session (see `tests/test_accounts.py`, `tests/test_cli.py`); no network.
6. `python scripts/gen_commands_doc.py`, `CUBCTL_UPDATE_GOLDEN=1 pytest tests/test_golden_help.py`, then `ruff check src tests && pytest -m "not integration"`.
7. `CHANGELOG.md` entry.
