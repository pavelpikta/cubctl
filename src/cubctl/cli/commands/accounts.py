"""`accounts`: src/target account slots."""

from __future__ import annotations

import argparse
import sys

from ...auth import login_device
from ...client import DEFAULT_BASE_URL, CubClient
from ...config import (
    CONFIG_FILE,
    DEFAULT_ENV_FILE,
    device_codes_from_env,
    list_accounts,
    load_env_file,
    save_account,
    update_config,
)
from ..context import (
    run_with_errors,
    print_json,
)


def _run(args: argparse.Namespace) -> int:
    if args.action == "setup":
        code_src = args.code_src
        code_target = args.code_target
        if not code_src or not code_target:
            try:
                env_path = load_env_file(args.env_file)
                code_src, code_target = device_codes_from_env()
                print(f"Using codes from {env_path}", file=sys.stderr)
            except (FileNotFoundError, ValueError) as exc:
                print(f"Error: {exc}", file=sys.stderr)
                print(f"Create {DEFAULT_ENV_FILE.name} from accounts.env.example", file=sys.stderr)
                print("Or: cubctl accounts setup CODE_SRC CODE_TARGET", file=sys.stderr)
                return 1
        client = CubClient(base_url=args.base_url or DEFAULT_BASE_URL, timeout=args.timeout)
        src = login_device(client, code_src)
        save_account("src", token=src.token, profile=src.profile_id, email=src.email)
        target = login_device(client, code_target)
        save_account("target", token=target.token, profile=target.profile_id, email=target.email)
        update_config(base_url=client.base_url, default_account="src")
        print_json(
            {
                "saved_to": str(CONFIG_FILE),
                "src": {
                    "email": src.email,
                    "profile": src.profile_id,
                },
                "target": {
                    "email": target.email,
                    "profile": target.profile_id,
                },
            }
        )
        print(f"Saved src + target accounts to {CONFIG_FILE}", file=sys.stderr)
        return 0

    if args.action == "show":
        print_json(list_accounts())
        return 0

    print(f"Unknown accounts action: {args.action}", file=sys.stderr)
    return 1


def run(args: argparse.Namespace) -> int:
    return run_with_errors(lambda: _run(args))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    accounts = sub.add_parser("accounts", help="Configure src and target account slots")
    acc = accounts.add_subparsers(dest="action", required=True)

    acc_setup = acc.add_parser(
        "setup",
        parents=[common_parent],
        help="Exchange two codes → src + target slots in ~/.cub/config.json",
    )
    acc_setup.add_argument(
        "code_src",
        nargs="?",
        help="6-digit code for src account (or set CUB_CODE_SRC in accounts.env)",
    )
    acc_setup.add_argument(
        "code_target",
        nargs="?",
        help="6-digit code for target account (or set CUB_CODE_TARGET in accounts.env)",
    )
    acc_setup.add_argument(
        "--env-file",
        help=f"Env file with CUB_CODE_SRC/CUB_CODE_TARGET (default: {DEFAULT_ENV_FILE.name})",
    )

    acc.add_parser("show", help="Show saved src / target accounts (no tokens)")

    accounts.set_defaults(func=run)
