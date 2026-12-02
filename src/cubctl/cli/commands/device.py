"""`device` / `auth`: exchange a 6-digit code for a token."""

from __future__ import annotations

import argparse
import sys

from ...auth import device_code_url, login_device
from ...config import (
    CONFIG_FILE,
)
from ..context import (
    client_from_args,
    print_json,
    run_with_errors,
    save_hint,
)


def _device_login(args: argparse.Namespace) -> int:
    client = client_from_args(args)
    code = args.code
    if not code:
        print(f"Open {device_code_url(client.base_url)} while logged in to get a 6-digit code.", file=sys.stderr)
        try:
            code = input("Enter device code: ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return 1

    credentials = login_device(client, code, save=args.save, save_as=args.save_as)
    print_json(
        {
            "token": credentials.token,
            "profile": credentials.profile_id,
            "email": credentials.email,
        }
    )
    if args.save:
        print(f"Saved account {args.save_as!r} to {CONFIG_FILE}", file=sys.stderr)
        save_hint()
    return 0


def run(args: argparse.Namespace) -> int:
    if args.command == "device" and args.action != "add":
        print(f"Unknown device action: {args.action}", file=sys.stderr)
        return 1
    return run_with_errors(lambda: _device_login(args))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    device = sub.add_parser("device", help="Device authentication (POST device/add)")
    dev = device.add_subparsers(dest="action", required=True)

    dev_add = dev.add_parser(
        "add",
        parents=[common_parent],
        help="Exchange 6-digit code from the /add page of your CUB site for token",
    )
    dev_add.add_argument(
        "code",
        nargs="?",
        help="6-digit code from the /add page of your CUB site (prompted if omitted)",
    )
    dev_add.add_argument("--save", action="store_true", help="Save token/profile to an account in config (default name: src)")
    dev_add.add_argument("--as", dest="save_as", default="src", metavar="NAME", help="Account name used with --save")

    auth = sub.add_parser("auth", parents=[common_parent], help="Alias for: device add")
    auth.add_argument(
        "code",
        nargs="?",
        help="6-digit code from the /add page of your CUB site (prompted if omitted)",
    )
    auth.add_argument("--save", action="store_true", help="Save token/profile to an account in config (default name: src)")
    auth.add_argument("--as", dest="save_as", default="src", metavar="NAME", help="Account name used with --save")

    device.set_defaults(func=run)
    auth.set_defaults(func=run)
