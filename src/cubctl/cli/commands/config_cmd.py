"""`config`: ~/.cub/config.json."""

from __future__ import annotations

import argparse

from ...config import (
    ACCOUNT_CHOICES,
    CONFIG_FILE,
    default_account_slot,
    get_account,
    get_saved_profiles,
    remove_profile_alias,
    save_profile_alias,
    set_default_profile,
    show_config,
    update_config,
)
from ..context import (
    run_with_errors,
    client_from_credentials,
    credentials_from_saved_account,
    print_json,
)


def _run(args: argparse.Namespace) -> int:
    if args.action == "show":
        print_json(show_config())
        return 0

    if args.action == "path":
        print(CONFIG_FILE)
        return 0

    if args.action == "set":
        if args.setting == "default-account":
            update_config(default_account=args.value)
            print_json({"default_account": args.value, "config_file": str(CONFIG_FILE)})
            return 0
        raise ValueError(f"Unknown setting: {args.setting}")

    if args.action == "profile":
        account = args.account or default_account_slot()
        if not account:
            raise ValueError("--account src|target is required (or set: cubctl config set default-account src)")

        if args.profile_action == "list":
            entry = get_account(account)
            print_json(
                {
                    "account": account,
                    "default_profile": entry["profile"],
                    "profiles": get_saved_profiles(account),
                }
            )
            return 0

        if args.profile_action == "set":
            save_profile_alias(account, label=args.name, profile_id=args.id)
            print_json({"account": account, "name": args.name, "id": str(args.id), "config_file": str(CONFIG_FILE)})
            return 0

        if args.profile_action == "default":
            profile_id = set_default_profile(account, profile_ref=args.name)
            print_json(
                {
                    "account": account,
                    "default_profile": profile_id,
                    "name": args.name,
                    "config_file": str(CONFIG_FILE),
                }
            )
            return 0

        if args.profile_action == "remove":
            if not remove_profile_alias(account, label=args.name):
                raise ValueError(f"Profile {args.name!r} not found in config for account {account!r}")
            print_json({"account": account, "removed": args.name, "config_file": str(CONFIG_FILE)})
            return 0

        if args.profile_action == "sync":
            token, profile = credentials_from_saved_account(account, None)
            client = client_from_credentials(args, token=token, profile=profile)
            profiles = client.profiles_all().get("profiles") or []
            saved: dict[str, str] = {}
            for entry in profiles:
                name = str(entry.get("name", "")).strip()
                profile_id = entry.get("id")
                if not name or profile_id is None:
                    continue
                save_profile_alias(account, label=name, profile_id=profile_id)
                saved[name] = str(profile_id)
            print_json({"account": account, "synced": saved, "config_file": str(CONFIG_FILE)})
            return 0

        raise ValueError(f"Unknown profile action: {args.profile_action}")

    raise ValueError(f"Unknown config action: {args.action}")


def run(args: argparse.Namespace) -> int:
    return run_with_errors(lambda: _run(args))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    config_cmd = sub.add_parser("config", help="Manage ~/.cub/config.json")
    cfg = config_cmd.add_subparsers(dest="action", required=True)

    cfg.add_parser("show", help="Show config: accounts, profiles, defaults (tokens redacted)")
    cfg.add_parser("path", help="Print path to config.json")

    cfg_set = cfg.add_parser("set", help="Update a config value")
    cfg_set.add_argument("setting", choices=["default-account"], help="Setting to change")
    cfg_set.add_argument("value", choices=list(ACCOUNT_CHOICES), help="New value")

    cfg_profile = cfg.add_parser("profile", help="Saved CUB profile names (id aliases) in config")
    cfg_profile.add_argument(
        "--account",
        choices=list(ACCOUNT_CHOICES),
        help="Account slot (defaults to default_account from config)",
    )
    prof = cfg_profile.add_subparsers(dest="profile_action", required=True)

    prof.add_parser("list", help="List saved profile names for an account slot")

    prof_set = prof.add_parser("set", help="Save profile name → id in config")
    prof_set.add_argument("--name", required=True, help="Profile label, e.g. Pavel")
    prof_set.add_argument("--id", required=True, help="CUB profile ID")

    prof_default = prof.add_parser("default", help="Set default profile for an account slot")
    prof_default.add_argument("--name", required=True, help="Saved profile name or numeric id")

    prof_remove = prof.add_parser("remove", help="Remove a saved profile name from config")
    prof_remove.add_argument("--name", required=True, help="Profile label to remove")

    prof.add_parser("sync", parents=[auth_parent], help="Fetch profiles from API and save names to config")

    config_cmd.set_defaults(func=run)
