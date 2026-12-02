# Accounts and profiles

cubctl separates two things:

- an **account** is one CUB login: a token plus the profile it logged in with. You can keep as many as you like under free names (`home`, `work`, `kids-tv`, …). `src` and `target` are ordinary names that `accounts setup` and the migration examples use.
- a **profile** is a user profile inside one account (Pavel, Kids, …). Most endpoints act on the profile sent in the `profile` header.

## Adding accounts

```bash
cubctl accounts add home              # prompts; the code comes from https://cub.best/add (logged in)
cubctl accounts add work 123456 --default
CUB_CODE_FAMILY=222333 cubctl accounts add family   # code from the environment / accounts.env
cubctl accounts setup                 # both CUB_CODE_SRC and CUB_CODE_TARGET -> accounts src + target
cubctl device add 123456 --save --as home           # same flow, older command
```

Adding an existing name logs in again and replaces its token (saved profile labels are kept). The first account becomes the default.

```bash
cubctl accounts list          # names, e-mail, default profile, saved labels — never tokens
cubctl accounts use work      # default account
cubctl accounts rename work office
cubctl accounts remove office --yes
```

## Choosing credentials per command

Highest priority first:

| Source | Token | Profile |
|---|---|---|
| `--account NAME` | saved | `--profile` (ID or saved label) → `CUB_PROFILE` → account default |
| `--token T` / `CUB_TOKEN` | as given (`--token -` reads stdin) | numeric `--profile`/`CUB_PROFILE` only (labels need an account) |
| default account (`CUB_ACCOUNT` → config `default_account` → `src` → the only account) | saved | as above |

`CUB_ACCOUNT` is overridden by `--account`; an unknown name lists the configured ones.

## Profiles

```bash
cubctl profiles all --account home                   # id + name of every profile
cubctl config profile sync --account home            # save names as labels
cubctl config profile set --account home --name Kids --id 311484
cubctl config profile default --account home --name Kids   # default profile of the account
cubctl history list --account home --profile Kids
cubctl history stats --account home --all-profiles   # run for every profile -> {"311483": {...}, "311484": {...}}
```

`--all-profiles` first calls `profiles/all`, then repeats the command with each profile. With a destructive command it demands `--yes`.

## Moving data between accounts and profiles

```bash
cubctl migrate run --from home --from-profile 311483 --to work --to-profile 796529 --dry-run
cubctl backup create --account home --profile 311483 -o home-pavel.json
```

See the README for `--include` sections (`history`, `collections`, `person`, `plugins`, `iptv` are copied only when missing on the target).

## Config file

`~/.cub/config.json` (`CUB_CONFIG_DIR` overrides the folder) is written with mode `0600`:

```json
{
  "version": 2,
  "default_account": "home",
  "base_url": "https://cub.best/api/",
  "accounts": {
    "home": {
      "token": "…",
      "profile": "311483",
      "email": "user@example.com",
      "profiles": { "Pavel": "311483", "Kids": "311484" }
    },
    "work": { "token": "…", "profile": "796529", "profiles": {} }
  }
}
```

### Upgrading from the two-slot format

Older versions stored `account_src` / `account_target` at the top level. The first run of this version moves them to `accounts.src` / `accounts.target`, sets `version: 2` and keeps the old file as `config.json.bak` (mode `0600`). Older cubctl releases cannot read the new format; restore the `.bak` to go back.

## Troubleshooting

| Message | Meaning |
|---|---|
| `Account 'x' not configured (configured: …)` | wrong name; see `cubctl accounts list` |
| `Profile name 'Kids' can only be resolved for a saved account` | labels need `--account NAME`; with `--token` pass the numeric ID |
| `Hint: 700 — Not signed in …` | the token was revoked or expired; `cubctl accounts add NAME` again |
| `Warning: … was readable by others; permissions set to 600` | an old config file was loosened; fixed automatically |
