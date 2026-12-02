---
name: update-spec
description: Refresh src/cubctl/api_spec.json from the CUB developer docs and regenerate everything derived from it. Use when the API version changes or endpoints are added/changed.
---

# update-spec

1. `python -m cubctl spec` prints a diff against `https://cub.best/developer/` (no write). Read it; note added/removed/changed endpoints.
2. `python -m cubctl spec --write` overwrites `src/cubctl/api_spec.json`. Check `git diff --stat`: only the spec should change; text copied from the docs must not contain the private mirror hostname (replace with `cub.best`).
3. Regenerate derived files:
   - `python scripts/gen_commands_doc.py`
   - `CUBCTL_UPDATE_GOLDEN=1 pytest tests/test_golden_help.py`
4. Hand-written commands/methods for changed endpoints: update `src/cubctl/cli/commands/` and `src/cubctl/client/methods/` (see `add-command`, `add-client-method`).
5. `ruff check src tests && pytest -m "not integration"`.
6. `CHANGELOG.md`: list new/changed/removed endpoints and the new API version. Update the version mentions in `AGENTS.md`/README.

Do not call live endpoints to verify; use `--dry-run`.
