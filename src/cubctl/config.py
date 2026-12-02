"""Load and save CUB API credentials."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

CONFIG_DIR = Path(os.environ.get("CUB_CONFIG_DIR", Path.home() / ".cub"))
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULT_ENV_FILE = Path(__file__).resolve().parents[2] / "accounts.env"

SCHEMA_VERSION = 2
ACCOUNT_SRC = "src"
ACCOUNT_TARGET = "target"
ACCOUNT_CHOICES = (ACCOUNT_SRC, ACCOUNT_TARGET)  # default names used by `accounts setup` / migrate
LEGACY_KEYS = {"account_src": ACCOUNT_SRC, "account_target": ACCOUNT_TARGET}  # schema v1 top-level keys
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


def _tighten_permissions() -> None:
    """Tokens live in this file: make it owner-only (POSIX) and say so if it was not."""
    if os.name == "nt" or not CONFIG_FILE.exists():
        return
    if CONFIG_FILE.stat().st_mode & 0o077:
        CONFIG_FILE.chmod(0o600)
        print(f"Warning: {CONFIG_FILE} was readable by others; permissions set to 600", file=sys.stderr)


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return {}
    _tighten_permissions()
    raw = CONFIG_FILE.read_text(encoding="utf-8")
    return _upgrade_legacy(json.loads(raw), raw)


def save_config(config: dict[str, Any]) -> None:
    """Atomic, owner-only write (file 0600, new directory 0700)."""
    folder = CONFIG_FILE.parent
    existed = folder.exists()
    folder.mkdir(parents=True, exist_ok=True)
    if not existed and os.name != "nt":
        folder.chmod(0o700)
    tmp = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, CONFIG_FILE)


def update_config(**kwargs: Any) -> dict[str, Any]:
    config = load_config()
    config.update({k: v for k, v in kwargs.items() if v is not None})
    save_config(config)
    return config


def _upgrade_legacy(config: dict[str, Any], raw_text: str) -> dict[str, Any]:
    """Schema v1 (`account_src`/`account_target` at top level) -> v2 (`accounts: {name: ...}`)."""
    if not any(k in config for k in LEGACY_KEYS):
        return config
    backup = CONFIG_FILE.with_name(CONFIG_FILE.name + ".bak")
    if not backup.exists():
        fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(raw_text)
    accounts = dict(config.get("accounts") or {})
    for old, new in LEGACY_KEYS.items():
        if old in config:
            accounts.setdefault(new, config.pop(old))
    config["accounts"] = accounts
    config["version"] = SCHEMA_VERSION
    save_config(config)
    return config


def _accounts(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return config.setdefault("accounts", {})


def normalize_account_key(name: str) -> str:
    """Validate an account name; legacy `account_src` / `account_target` map to `src` / `target`."""
    key = LEGACY_KEYS.get(name.strip().lower(), name.strip().lower())
    if not _NAME_RE.match(key):
        raise ValueError(f"Invalid account name {name!r}: use 1-32 chars of a-z, 0-9, '-' and '_'")
    return key


def account_slot_label(config_key: str) -> str:
    return config_key


def account_names() -> list[str]:
    return [n for n, a in _accounts(load_config()).items() if a.get("token")]


def _missing(key: str) -> ValueError:
    have = ", ".join(account_names()) or "none"
    return ValueError(f"Account {key!r} not configured (configured: {have}). Run: cubctl accounts add {key}")


def get_account(name: str) -> dict[str, Any]:
    """Return {token, profile, email?, profiles?} for a saved account."""
    key = normalize_account_key(name)
    account = _accounts(load_config()).get(key)
    if not account or not account.get("token"):
        raise _missing(key)
    return account


def save_account(name: str, *, token: str, profile: str, email: str | None = None) -> None:
    key = normalize_account_key(name)
    config = load_config()
    existing = _accounts(config).get(key) or {}
    config["version"] = SCHEMA_VERSION
    _accounts(config)[key] = {
        "token": token,
        "profile": str(profile),
        "profiles": dict(existing.get("profiles") or {}),
        **({"email": email} if email else {}),
    }
    save_config(config)


def remove_account(name: str) -> None:
    key = normalize_account_key(name)
    config = load_config()
    if key not in _accounts(config):
        raise _missing(key)
    del config["accounts"][key]
    if config.get("default_account") == key:
        config.pop("default_account")
    save_config(config)


def rename_account(old: str, new: str) -> None:
    old_key, new_key = normalize_account_key(old), normalize_account_key(new)
    config = load_config()
    accounts = _accounts(config)
    if old_key not in accounts:
        raise _missing(old_key)
    if new_key in accounts:
        raise ValueError(f"Account {new_key!r} already exists")
    accounts[new_key] = accounts.pop(old_key)
    if config.get("default_account") == old_key:
        config["default_account"] = new_key
    save_config(config)


def set_default_account(name: str) -> str:
    key = normalize_account_key(name)
    get_account(key)
    update_config(default_account=key)
    return key


def get_saved_profiles(name: str) -> dict[str, str]:
    account = get_account(name)
    return {str(k): str(v) for k, v in (account.get("profiles") or {}).items()}


def resolve_profile_id(name: str, profile_ref: str | int) -> str:
    ref = str(profile_ref).strip()
    if not ref:
        raise ValueError("profile reference is empty")
    if ref.isdigit():
        return ref

    account = get_account(name)
    profiles = account.get("profiles") or {}
    needle = ref.lower()
    matches = [(label, pid) for label, pid in profiles.items() if str(label).lower() == needle]
    if len(matches) == 1:
        return str(matches[0][1])
    if len(matches) > 1:
        labels = ", ".join(label for label, _ in matches)
        raise ValueError(f"Ambiguous profile name {ref!r}. Matches: {labels}")

    available = ", ".join(str(label) for label in profiles) or "(none — run: cubctl config profile sync)"
    raise ValueError(
        f"Unknown profile {ref!r} for account {normalize_account_key(name)!r}. Saved names: {available}"
    )


def resolve_profile_for_account(name: str, profile_ref: str | int | None) -> str:
    account = get_account(name)
    if profile_ref is None:
        return str(account["profile"])
    return resolve_profile_id(name, profile_ref)


def _edit_account(name: str, edit: Any) -> Any:
    key = normalize_account_key(name)
    config = load_config()
    account = _accounts(config).get(key)
    if not account or not account.get("token"):
        raise _missing(key)
    result = edit(account)
    save_config(config)
    return result


def save_profile_alias(name: str, *, label: str, profile_id: str | int) -> None:
    def edit(account: dict[str, Any]) -> None:
        account.setdefault("profiles", {})[label.strip()] = str(profile_id)

    _edit_account(name, edit)


def set_default_profile(name: str, *, profile_ref: str | int) -> str:
    profile_id = resolve_profile_id(name, profile_ref)
    _edit_account(name, lambda account: account.update(profile=profile_id))
    return profile_id


def remove_profile_alias(name: str, *, label: str) -> bool:
    def edit(account: dict[str, Any]) -> bool:
        profiles = dict(account.get("profiles") or {})
        needle = label.strip().lower()
        found = next((k for k in profiles if k == label or k.lower() == needle), None)
        if found is not None:
            del profiles[found]
        account["profiles"] = profiles
        return found is not None

    return _edit_account(name, edit)


def show_config() -> dict[str, Any]:
    config = load_config()
    return {
        "config_file": str(CONFIG_FILE),
        "default_account": config.get("default_account") or default_account_slot(),
        "base_url": config.get("base_url"),
        "accounts": list_accounts(),
    }


def list_accounts() -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for name, account in _accounts(load_config()).items():
        if account.get("token"):
            entry = {k: v for k, v in account.items() if k != "token"}
            entry["token_set"] = True
            entry["profiles"] = dict(entry.get("profiles") or {})
            result[name] = entry
    return result


def default_account_slot() -> str | None:
    """CUB_ACCOUNT, then config default_account, then `src`, then the only configured account."""
    explicit = os.environ.get("CUB_ACCOUNT", "").strip()
    if explicit:
        return normalize_account_key(explicit)
    names = account_names()
    configured = load_config().get("default_account")
    if configured:
        return str(configured)
    if ACCOUNT_SRC in names:
        return ACCOUNT_SRC
    return names[0] if len(names) == 1 else None


def default_token() -> str | None:
    slot = default_account_slot()
    if not slot:
        return None
    try:
        return str(get_account(slot)["token"])
    except ValueError:
        return None


def account_client(name: str, *, base_url: str | None = None) -> tuple[str, str]:
    account = get_account(name)
    return str(account["token"]), str(account["profile"])


def load_env_file(path: Path | str | None = None) -> Path:
    env_path = Path(path) if path else DEFAULT_ENV_FILE
    if not env_path.exists():
        raise FileNotFoundError(env_path)
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        os.environ[key.strip()] = value.strip().strip('"').strip("'")
    return env_path


def device_codes_by_account() -> dict[str, str]:
    """`CUB_CODE_<NAME>=123456` env vars -> {name: code} (names lower-cased)."""
    return {
        k[len("CUB_CODE_"):].lower().replace("__", "-"): v.strip()
        for k, v in os.environ.items()
        if k.startswith("CUB_CODE_") and v.strip()
    }


def device_codes_from_env() -> tuple[str, str]:
    codes = device_codes_by_account()
    src, target = codes.get(ACCOUNT_SRC), codes.get(ACCOUNT_TARGET)
    if not src or not target:
        raise ValueError(
            "Set CUB_CODE_SRC and CUB_CODE_TARGET in accounts.env "
            f"(copy accounts.env.example → {DEFAULT_ENV_FILE.name})"
        )
    return src, target
