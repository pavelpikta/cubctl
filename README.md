# cubctl

CLI and Python library for the [CUB REST API](https://cub.best/developer/) (spec v1.31; default host `cub.best`, alternative mirror `cub.black`).
Covers all 173 documented endpoints, several named accounts with several profiles each, profile backup and migration.

## Quick start

```bash
pip install cubctl
cubctl accounts add home          # asks for the 6-digit code from https://cub.best/add
cubctl profiles all
cubctl bookmarks counts
cubctl --help
```

From a checkout: `pip install -e ".[dev]"` (or `PYTHONPATH=src python -m cubctl`).

## Accounts and profiles

| Term | Flag | Env | Stored in `~/.cub/config.json` |
|------|------|-----|------|
| **Account** — a CUB login (token) with a default profile | `--account NAME` | `CUB_ACCOUNT` | `accounts.NAME` |
| **Profile** — a user profile inside an account (Pavel, Kids, …) | `--profile ID\|LABEL` | `CUB_PROFILE` | `accounts.NAME.profile` and `.profiles` (labels) |

Account names are free (`a-z 0-9 - _`, up to 32); `src` and `target` are just the conventional names used by `migrate`.

Credential chain, highest priority first:

1. `--account NAME` (+ optional `--profile`)
2. `--token TOKEN` (`-` reads it from stdin) or `CUB_TOKEN` — profile must then be numeric
3. the default account: `CUB_ACCOUNT`, else `default_account` from the config, else `src`, else the only account

```bash
cubctl accounts add work 123456 --default   # one account at a time
cubctl accounts list                        # no tokens printed
cubctl accounts use home
cubctl accounts rename work office
cubctl accounts remove office --yes
cubctl config profile sync --account home   # fetch profile names -> labels
cubctl history list --account home --profile Kids
cubctl history stats --account home --all-profiles   # once per profile -> {profile_id: result}
```

Full guide, config format and migration from the old two-slot config: [docs/accounts.md](docs/accounts.md).

## Commands

- Hand-written: `accounts`, `config`, `device`, `migrate`, `backup`, `bookmarks`, `card`, `collections`, `notice`, `notifications`, `profiles`, `reactions`, `timeline`, `users`.
- **Every other endpoint is generated from `api_spec.json`** as `cubctl <category> <action> --flag …` (friends, history, iptv, plugins, shots, ai, …).
- Reference of all commands and flags: [docs/commands.md](docs/commands.md) (generated). In the terminal:

```bash
cubctl endpoints --category friends        # also: --public, --scope history, --search iptv
cubctl describe history add                # params, errors, example response, premium flag
cubctl history add --card-id tv_1399 --watched-at now --dry-run
cubctl top fire --type movie --all-pages --format table
cubctl shots card --card-id 550 --card-type movie --select "results[0]"
cubctl api time now -p foo=bar             # untyped escape hatch
```

- `--dry-run` prints the request (token masked) without sending (generated commands). Destructive commands (`remove`, `clear`, `block`, `revoke`, …) ask for confirmation; `--yes` skips it, and is required with `--all-profiles`.
- `--format json|ndjson|table`, `--select a.b[0].c`, `--retries N`. `file` params take a path (multipart), `array` params take JSON or `1,2,3`.
- Secrets: `--token -`, and `-` for `--password`/`--pincode`/`--client-secret` values read stdin or prompt, so nothing lands in shell history.
- API errors print a hint with the meaning of the code from the spec (`555 — Нет премиум доступа`); `429` is retried with `Retry-After`, network errors and 5xx on GET are retried too.
- Shell completion: `source <(cubctl completion bash)` (zsh: `cubctl completion zsh`).
- Update the bundled spec: `cubctl spec` (diff against the live docs), `cubctl spec --write`.
- Not supported: OAuth sign-in flows (the `oauth` endpoints are callable, nothing stores/refreshes OAuth tokens). `--base-url`/`--timeout` go after the subcommand.

Python:

```python
from cubctl import CubClient

client = CubClient.from_config(account="home", profile="311483")
client.bookmarks_all(type="book")                      # typed methods for the classic endpoints
client.call("friends/list")                            # any endpoint from the spec
client.call("shots/card/{card_id}/{card_type}", {"card_id": 550, "card_type": "movie"})
```

## Environment variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CUB_TOKEN` / `CUB_PROFILE` | token / numeric profile ID for a one-off run | — |
| `CUB_ACCOUNT` | default account name | config default |
| `CUB_CODE_<NAME>` | device code used by `accounts add NAME` / `accounts setup` (`CUB_CODE_SRC`, `CUB_CODE_TARGET`) | — |
| `CUB_FROM_TOKEN` / `CUB_TO_TOKEN` | tokens for `migrate` without saved accounts | — |
| `CUB_BASE_URL` | API base URL | `https://cub.best/api/` |
| `CUB_CONFIG_DIR` | config directory | `~/.cub` |

`accounts.env` (see `accounts.env.example`) is loaded at startup when it sits next to a source checkout.

## Bookmarks

Documented filter types are `book`, `history`, `like`, `wath`; `--full 1` also returns internal types (`viewed`, `scheduled`, `look`, `thrown`, …).

```bash
cubctl bookmarks counts --account home --profile 311483
cubctl bookmarks all --account home --profile 311483 --type history
cubctl bookmarks all --account home --profile 311483 --full 1
```

Timeline (`timeline/*`), `history/*` and several friends/ai endpoints need CUB Premium (`cubctl endpoints` marks them `[premium]`).

## Backup and migration

JSON snapshot format **v3** (v1/v2 files still load): bookmarks (all internal types), timeline, and optional `notifications`, `history`, `collections` (saved), `person`, `plugins`, `iptv`.

```bash
cubctl backup create --account home --profile 311483 --include bookmarks,timeline,history
cubctl backup restore --account office --profile 796529 -i backup.json --dry-run
cubctl migrate run --from home --from-profile 311483 --to office --to-profile 796529 --dry-run
cubctl migrate export --from home --from-profile 311483 -o pavel.json
cubctl migrate import --to office --to-profile 796529 -i pavel.json --progress
```

**Always pass profile IDs** — an account stores the login profile, not named ones. Same account, two profiles: `cubctl migrate run --from-profile 311484 --to-profile 311483`.

| Flag | Description |
|------|-------------|
| `--from` / `--to` | account names |
| `--from-profile` / `--to-profile` | profile ID within each account |
| `--include bookmarks,timeline,notifications,history,collections,person,plugins,iptv` | what to copy. `history` is per profile; `collections`, `person`, `plugins`, `iptv` are account-wide and only added when missing on the target. `history` replays `history/add` (Premium may mark timecodes at 98%) |
| `--merge skip\|overwrite` | skip existing items (default) or overwrite timeline entries |
| `--dry-run` / `--progress` / `--quiet` / `--delay SECS` | simulate / progress to stderr / compact JSON / pause between writes |

## Security

- `~/.cub/config.json` holds tokens in plain text: it is written atomically with mode `0600` (directory `0700`) and loosened files are tightened on load. Use full-disk encryption on shared machines.
- Prefer `CUB_TOKEN`, saved accounts or `--token -` over `--token VALUE`; `ps` and shell history show command lines.
- `--dry-run` masks `token`/`Authorization` headers.

## Development

```bash
pip install -e ".[dev]"
pytest -m "not integration" --cov=cubctl      # unit tests, no network
pytest -m integration                         # live API; needs CUB_TEST_DEVICE_CODE
ruff check src tests
python scripts/gen_commands_doc.py            # refresh docs/commands.md after changing commands/spec
CUBCTL_UPDATE_GOLDEN=1 pytest tests/test_golden_help.py   # accept intended --help changes
```

```
src/cubctl/
├── api_spec.json   # endpoint table (source of truth for generated commands)
├── spec.py         # load/lookup/diff/update of the spec, error hints
├── client/         # CubClient: transport.py (HTTP, retry, dry-run), base.py (call()), methods/ (typed, per category)
├── cli/            # __init__.py (parser + main), context.py, runner.py, output.py, spec_commands.py, docgen.py
│   └── commands/   # one module per command group: register(sub, ...) + run(args)
├── migration/      # models, tokens, bookmarks, timeline, notifications, extras, snapshot, engine
└── auth.py config.py exceptions.py hash_utils.py
```

New command group: add `cli/commands/<name>.py` with `register()`/`run()` and list it in `cli/__init__.py`. See [CHANGELOG.md](CHANGELOG.md).

## Publish to PyPI

### Recommended: Trusted Publisher (no long-lived token)

PyPI exchanges a short-lived token with GitHub via OIDC. You do **not** need `PYPI_API_TOKEN` in GitHub Secrets when this is configured.

**1. PyPI** — [Account → Publishing](https://pypi.org/manage/account/publishing/) (or project → Publishing after the first release)

Add a **GitHub** trusted publisher:

| Field | Value |
|-------|--------|
| Owner | `pavelpikta` |
| Repository | `lampa-cub-cli` |
| Workflow name | `publish.yml` |
| Environment | `pypi` *(optional but matches this repo’s workflow)* |

For the **first upload**, you can add a [pending publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) before the `cubctl` project exists on PyPI.

**2. GitHub** — repo [Settings → Environments](https://github.com/pavelpikta/lampa-cub-cli/settings/environments)

Create environment **`pypi`** (optional protections: required reviewers, branch rules).

No repository secret is required for trusted publishing.

**3. Release**

```bash
git tag v1.0.0
git push origin v1.0.0
# GitHub → Releases → Draft new release from tag v1.0.0 → Publish
```

Or run **Actions → publish → Run workflow** manually.

The workflow uses [`pypa/gh-action-pypi-publish`](https://github.com/marketplace/actions/pypi-publish) with `id-token: write` (see `.github/workflows/publish.yml`).

### Alternative: API token + secret

If you prefer a classic token instead of trusted publishing:

1. PyPI → Account settings → API tokens → create token (scope: entire account or project `cubctl`)
2. GitHub → Settings → Secrets and variables → Actions → **`PYPI_API_TOKEN`**
3. Replace the publish step in `publish.yml` with:

```yaml
      - name: Publish to PyPI
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
        run: twine upload dist/*
```

Remove `id-token: write` if you use only the token method.

### Manual upload (local)

```bash
pip install build twine
python -m build
twine check dist/*
twine upload dist/*
# Username: __token__  Password: pypi-Ag... (API token)
```
