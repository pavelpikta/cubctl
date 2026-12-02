# Contributing

Project rules (layout, invariants, safety) are in [AGENTS.md](AGENTS.md); this is the short version for humans.

## Setup
```bash
pip install -e ".[dev]"
pre-commit install            # optional; occasionally run `pre-commit autoupdate`
```

## Before opening a PR
```bash
ruff check src tests
pytest -m "not integration"
python scripts/gen_commands_doc.py --check    # run without --check to regenerate docs/commands.md
```
If `--help` output changed on purpose: `CUBCTL_UPDATE_GOLDEN=1 pytest tests/test_golden_help.py` and commit `tests/golden/help.json`.

## Flow
- Branch from `main`, open a pull request; keep it to one logical change with tests.
- User-visible changes need a `CHANGELOG.md` entry.
- Never put tokens, device codes or config contents in code, tests, issues or PRs. Security problems: see [SECURITY.md](SECURITY.md).

## Releases (maintainer)
Bump the version in `pyproject.toml` and `src/cubctl/__init__.py`, update the changelog, merge, then tag `X.Y.Z` (no `v`) and publish a GitHub release; the publish workflow uploads to PyPI. A PyPI version can never be reused.
