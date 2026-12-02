## Summary
- <what changed and why, 1–3 bullets>

## Breaking changes
<none | list; also in CHANGELOG.md>

## Test plan
- [ ] `ruff check src tests`
- [ ] `pytest -m "not integration"`
- [ ] `python scripts/gen_commands_doc.py --check`
- [ ] CI green on 3.10–3.14
- [ ] Not verified: <live API / anything skipped>
