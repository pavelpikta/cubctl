"""`users`: User operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import read_secret
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "find": lambda c, a: c.users_find(a.email),
    "get": lambda c, a: c.users_get(),
    "give": lambda c, a: c.users_give(a.to, a.days, read_secret(a.password, "Password: ")),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    users = sub.add_parser("users", help="User operations")
    us = users.add_subparsers(dest="action", required=True)

    us_find = us.add_parser("find", parents=[auth_parent], help="Find user by email")
    us_find.add_argument("--email", required=True)

    us.add_parser("get", parents=[auth_parent], help="Get current user info")

    us_give = us.add_parser("give", parents=[auth_parent], help="Gift Premium days")
    us_give.add_argument("--to", type=int, required=True, help="Recipient user id")
    us_give.add_argument("--days", type=int, required=True, help="Days (min 5)")
    us_give.add_argument("--password", required=True, help="Your account password; - reads it from stdin/prompt")

    users.set_defaults(func=run)
