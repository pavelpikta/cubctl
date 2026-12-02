# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Changed
- Removed the hand-maintained list of public commands and the CLI-level auth pre-check. Commands no longer refuse to run without a token (so `collections liked` and `list`/`roll` work anonymously); the API decides and a rejection shows `Hint: 700 — …`. The client no longer checks for a token either (`require_token` removed), so `--dry-run` works without one.

## [1.3.0]

### Added
- Named accounts: `accounts add|remove|rename|use|list`, `device add --save --as NAME`, `--account NAME` everywhere, `migrate --from NAME --to NAME`.
- `--all-profiles` to run a command for every profile of an account.
- `--token -` and `-` for `--password`/`--pincode`/`--client-secret` to read secrets from stdin/prompt.
- Confirmation (`--yes`) for destructive commands that were previously unguarded.
- API error hints from the spec (`Hint: 555 — …`, plus common `429`/`700`); `[premium]` marker in `endpoints`/`describe`.
- Network-error handling: one-line `Network error: …`; GET retried on connection errors and 502/503/504.
- `docs/accounts.md`, generated `docs/commands.md` (`scripts/gen_commands_doc.py`), this changelog.

### Changed
- Config schema v2 (`accounts: {name: …}`); the old `account_src`/`account_target` layout is migrated automatically and backed up as `config.json.bak`.
- `config.json` is written atomically with mode 0600 (directory 0700); loose files are fixed on load.
- Default host is `cub.best`; the dead `cub.rip/add` references are gone.
- `--profile LABEL` together with `--token` is an error instead of sending the label as a header.
- CI runs the real suite on Python 3.10–3.14 with coverage and ruff.

## [1.2.0]

### Changed
- Internal restructuring: `cli/`, `client/` and `migration/` packages, `spec.py`; CLI flags and output unchanged (golden `--help` snapshots).

## [1.1.0]

### Added
- All 173 endpoints of API v1.31 as generated typed commands, `cubctl api`, `describe`, `completion`, `spec`.
- `--format`, `--select`, `--all-pages`, `--dry-run`, retries on HTTP 429.
- Backup/migration sections: history, collections, person, plugins, iptv (format v3).

## [1.0.0]

- Initial release: CLI and Python client for the CUB API v1.29, bookmarks/timeline migration.
