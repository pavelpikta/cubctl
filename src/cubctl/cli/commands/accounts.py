"""`accounts`: named CUB accounts (tokens + default profile) in ~/.cub/config.json."""

from __future__ import annotations

import argparse
import os
import sys

from ...auth import device_code_url, login_device
from ...client import DEFAULT_BASE_URL, CubClient
from ...config import (
    CONFIG_FILE,
    DEFAULT_ENV_FILE,
    default_account_slot,
    device_codes_by_account,
    device_codes_from_env,
    list_accounts,
    load_config,
    load_env_file,
    normalize_account_key,
    remove_account,
    rename_account,
    save_account,
    set_default_account,
    update_config,
)
from ..context import confirm_destructive, print_json, run_with_errors


def _client(args: argparse.Namespace) -> CubClient:
    base_url = args.base_url or os.environ.get("CUB_BASE_URL") or load_config().get("base_url") or DEFAULT_BASE_URL
    return CubClient(base_url=base_url, timeout=args.timeout)


def _login_and_save(client: CubClient, name: str, code: str) -> dict[str, str | None]:
    creds = login_device(client, code)
    save_account(name, token=creds.token, profile=creds.profile_id, email=creds.email)
    return {"email": creds.email, "profile": creds.profile_id}


def _setup(args: argparse.Namespace) -> int:
    code_src, code_target = args.code_src, args.code_target
    if not code_src or not code_target:
        try:
            env_path = load_env_file(args.env_file)
            code_src, code_target = device_codes_from_env()
            print(f"Using codes from {env_path}", file=sys.stderr)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            print(f"Create {DEFAULT_ENV_FILE.name} from accounts.env.example", file=sys.stderr)
            print("Or: cubctl accounts setup CODE_SRC CODE_TARGET   (one account: cubctl accounts add NAME)", file=sys.stderr)
            return 1
    client = _client(args)
    saved = {"src": _login_and_save(client, "src", code_src), "target": _login_and_save(client, "target", code_target)}
    update_config(base_url=client.base_url, default_account="src")
    print_json({"saved_to": str(CONFIG_FILE), **saved})
    print(f"Saved src + target accounts to {CONFIG_FILE}", file=sys.stderr)
    return 0


def _add(args: argparse.Namespace) -> int:
    name = normalize_account_key(args.name)
    client = _client(args)
    code = args.code or device_codes_by_account().get(name)
    if not code:
        print(f"Open {device_code_url(client.base_url)} while logged in to get a 6-digit code.", file=sys.stderr)
        try:
            code = input(f"Device code for {name!r}: ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return 1
    had_default = default_account_slot()
    saved = _login_and_save(client, name, code)
    make_default = args.default or not had_default
    update_config(
        default_account=name if make_default else None,
        base_url=load_config().get("base_url") or client.base_url,
    )
    print_json({"account": name, **saved, "default": default_account_slot() == name})
    return 0


def _remove(args: argparse.Namespace) -> int:
    confirm_destructive(args, f"remove account {args.name!r} (its token is deleted from {CONFIG_FILE})")
    remove_account(args.name)
    print_json({"removed": normalize_account_key(args.name)})
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.action == "setup":
        return _setup(args)
    if args.action == "add":
        return _add(args)
    if args.action == "remove":
        return _remove(args)
    if args.action == "rename":
        rename_account(args.old, args.new)
        print_json({"renamed": {normalize_account_key(args.old): normalize_account_key(args.new)}})
        return 0
    if args.action == "use":
        print_json({"default_account": set_default_account(args.name)})
        return 0
    if args.action in ("list", "show"):
        print_json(list_accounts())
        return 0
    print(f"Unknown accounts action: {args.action}", file=sys.stderr)
    return 1


def run(args: argparse.Namespace) -> int:
    return run_with_errors(lambda: _run(args))


def register(
    sub: argparse._SubParsersAction,
    auth_parent: argparse.ArgumentParser,
    common_parent: argparse.ArgumentParser,
) -> None:
    accounts = sub.add_parser("accounts", help="Manage named accounts (src, target, work, …)")
    acc = accounts.add_subparsers(dest="action", required=True)

    acc_setup = acc.add_parser(
        "setup",
        parents=[common_parent],
        help="Exchange two codes → src + target accounts in ~/.cub/config.json",
    )
    acc_setup.add_argument("code_src", nargs="?", help="6-digit code for src (or CUB_CODE_SRC in accounts.env)")
    acc_setup.add_argument("code_target", nargs="?", help="6-digit code for target (or CUB_CODE_TARGET in accounts.env)")
    acc_setup.add_argument(
        "--env-file",
        help=f"Env file with CUB_CODE_SRC/CUB_CODE_TARGET (default: {DEFAULT_ENV_FILE.name})",
    )

    acc_add = acc.add_parser("add", parents=[common_parent], help="Add or re-login one account by device code")
    acc_add.add_argument("name", help="Account name: a-z, 0-9, '-', '_' (max 32)")
    acc_add.add_argument("code", nargs="?", help="6-digit code (or CUB_CODE_<NAME> env; prompted if omitted)")
    acc_add.add_argument("--default", action="store_true", help="Make this the default account")

    acc_rm = acc.add_parser("remove", help="Delete an account and its token from the config")
    acc_rm.add_argument("name")
    acc_rm.add_argument("--yes", "-y", action="store_true", help="Skip the confirmation prompt")

    acc_mv = acc.add_parser("rename", help="Rename an account")
    acc_mv.add_argument("old")
    acc_mv.add_argument("new")

    acc_use = acc.add_parser("use", help="Set the default account")
    acc_use.add_argument("name")

    acc.add_parser("list", help="List saved accounts (no tokens)")
    acc.add_parser("show", help="Alias of list")

    accounts.set_defaults(func=run)
