# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/), versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- API spec refreshed from the developer docs (183 endpoints). New: `trakt/import` (move a Trakt export, history and watchlist, into the profile as `manual` rows with `client: trakt`), `trakt/status` (progress of that import), `achievements/event`, `achievements/list`, `friends/achievements`, `bookmarks/import`, `history/import` (move old timecodes and bookmarks into the history as `import` rows), `history/confirm` (`import` rows become `manual` and count for achievements), `history/finish` (server-time "finished" record), `profiles/avatar`.

### Changed
- Changed endpoints: `history/card` (`source` and `client` fields), `history/import` and `timeline/import` (the imported `updated` is kept as the watch date), `history/add` (`client`: `trakt`, `simkl`, `letterboxd`), `history/edit` (`client` for `manual` rows), `history/list` (`client` field), `history/stats` (`imported`), `friends/feed`, `profiles/icon`. `docs/commands.md` and the golden help snapshot are regenerated.

## [2.0.3] - 2026-12-02

### Added
- `SECURITY.md` (private vulnerability reporting), `CONTRIBUTING.md`, `.github/CODEOWNERS`, Dependabot (pip + GitHub Actions, weekly, grouped), `.pre-commit-config.yaml`, empty `.mcp.json`.
- CI: generated-docs freshness check and a package build + `twine check` job.

### Fixed
- Project URLs and the Trusted Publisher docs pointed to the old repository name.

## [2.0.2] - 2026-12-02

### Added
- AI-tool configuration: `AGENTS.md` (single source of project rules), `CLAUDE.md`, `.agents/` (skills, agent roles, prompt templates), shared Claude Code permissions, Cursor rules, Copilot instructions, `.editorconfig`; `tests/test_agent_config.py` keeps them consistent.

## [2.0.1] - 2026-12-02

Re-release of 2.0.0 for PyPI. Same code as 2.0.0.

### Changed
- Publish workflow runs only when a GitHub release is published, and fails if the release tag differs from the package version. Manual runs (`workflow_dispatch`) are removed so a release cannot be published from a non-release ref.

## [2.0.0] - 2026-12-02

> Published on GitHub only. The PyPI upload of this version was rejected (its filename is permanently reserved after a deletion); install **2.0.1** instead.

Targets CUB API **v1.31** (173 endpoints) and the `cub.best` host. Upgrading from 1.0.0 needs attention to the **Breaking changes** below; commands and flags of 1.0.0 otherwise keep working (guarded by golden `--help` snapshots).

### Breaking changes
- **Default host is now `https://cub.best/api/`** (was `cub.rip`). Use `--base-url`/`CUB_BASE_URL` for another mirror. The dead `cub.rip/add` references are gone.
- **No local token check.** The CLI no longer keeps a list of "public" commands or refuses to run without a token; the Python client no longer raises `Authentication required` and the internal `require_token` parameter is removed. The API decides: anonymous calls to protected endpoints fail with API code `700` and a `Hint: 700 — …`. Side effects: `collections liked`, `collections list` and `roll` work anonymously, and `--dry-run` works without a token. Code that caught the old local error must catch `CubApiError` with code 700.
- **Config schema v2.** `~/.cub/config.json` now stores `accounts: {name: {token, profile, email, profiles}}` plus `default_account`. A 1.x file (`account_src`/`account_target`) is migrated automatically on first load and backed up as `config.json.bak`. The migration is one-way: 1.x binaries cannot read the new file.
- `config.json` is written atomically with mode `0600` (directory `0700`); loose permissions are fixed on load.
- `--account` accepts any configured account name, not only `src`/`target`. `src` and `target` stay valid and remain the defaults of `migrate` and `accounts setup`.
- `--profile LABEL` together with `--token` is an error instead of sending the label as a header.
- Backup/migration format is **v3** (new sections, see below). Export files of versions 1–3 still import.

### Added
- **Full API coverage.** All 173 endpoints of v1.31 are available as typed commands generated from `api_spec.json` (`cubctl <category> <action> --<param>`), with `[token]`/`[premium]` markers. `cubctl api METHOD URL` and `cubctl describe` give generic access and per-endpoint docs; `cubctl endpoints` lists and filters them; `cubctl spec` refreshes the spec from the docs and shows a diff.
- **Python client:** `CubClient.call(url, params, files=)` for any endpoint, plus 35 typed methods; per-category mixins.
- **Multi-account:** `accounts add|remove|rename|use|list` (`show` kept as alias), `device add --save --as NAME`, `--account NAME` on every command, `migrate --from NAME --to NAME`, `CUB_ACCOUNT`. Credential precedence: `--account` > `--token`/`CUB_TOKEN` > default account. See [docs/accounts.md](docs/accounts.md).
- **`--all-profiles`:** run any authenticated command for every profile of an account; the result is keyed by profile id.
- **Output control:** `--format`, `--select`, `--all-pages`, `--dry-run` (prints the request with the token masked), `completion` for shell completion.
- **Safety:** `--yes` confirmation for destructive commands (generated and hand-written: `collections remove`, `profiles remove`, `notifications remove`, `bookmarks remove`, `card unsubscribe`, `notice clear`); `--token -` and `-` for `--password`/`--pincode`/`--client-secret` read secrets from stdin or a prompt instead of argv.
- **Errors:** API error hints from the spec (`Hint: 555 — …`, plus common `429`/`700`); one-line `Network error: …` instead of a traceback; GET retried on connection errors and 502/503/504, any request retried on 429 honouring `Retry-After`.
- **Backup/migration:** new sections for history, saved collections, person, plugins and IPTV, alongside bookmarks, timeline, notifications and extras.
- **Docs:** `docs/accounts.md`, generated command reference `docs/commands.md` (`scripts/gen_commands_doc.py`, kept fresh by a test), restructured README, this changelog.

### Changed
- Internal restructuring into `cli/`, `client/` and `migration/` packages and a single `spec.py`; the public import surface (`from cubctl import …`) is unchanged and guarded by a test.
- CI runs the real suite (`pytest -m "not integration"`) on Python 3.10–3.14 with coverage and `ruff`; the workflow previously pointed at a deleted test file.

### Fixed
- Network and non-JSON responses no longer surface as raw `requests` tracebacks.
- `device add --save` could only write the `src` slot.

### Not supported
- OAuth: the endpoints exist only as generic generated commands; there is no ready-made login flow (API limitations). Use `device add` or `accounts add` to log in.
- `--base-url`/`--timeout` must come after the subcommand (argparse limitation).

## [1.0.0]

- Initial release: CLI and Python client for the CUB API v1.29, bookmarks/timeline migration.
