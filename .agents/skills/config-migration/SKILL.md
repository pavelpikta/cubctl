---
name: config-migration
description: Change the ~/.cub/config.json schema safely (new version, migration, backup, tests). Use when adding or renaming config fields.
---

# config-migration

1. Read `src/cubctl/config.py`: `_upgrade_legacy`, `load_config`, `save_config` (atomic write, mode 0600, directory 0700).
2. Bump the schema `version`; write a migration from the previous layout that keeps unknown keys and writes `config.json.bak` before the first rewrite.
3. Keep account-name validation and the credential precedence (`--account` > `--token`/`CUB_TOKEN` > default account).
4. Tests (`tests/test_migration.py`, `tests/test_auth_config.py`): use a temp `CUB_CONFIG_DIR`; cover legacy → new, already-new (idempotent), file mode, `.bak` created.
5. Document the change in `docs/accounts.md` and `CHANGELOG.md` (one-way migrations go under Breaking changes). Never use a real config or token in tests.
