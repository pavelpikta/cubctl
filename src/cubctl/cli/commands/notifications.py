"""`notifications`: Translation notification subscriptions."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import (
    add_yes_flag,
    load_json_arg,
)
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "all": lambda c, a: c.notifications_all(),
    "add": lambda c, a: c.notifications_add(
            load_json_arg(a.data), a.voice, season=a.season, episode=a.episode
        ),
    "remove": lambda c, a: c.notifications_remove(a.id),
    "status": lambda c, a: c.notifications_status(a.id, a.status),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    notifications = sub.add_parser("notifications", help="Translation notification subscriptions")
    ntf = notifications.add_subparsers(dest="action", required=True)
    ntf.add_parser("all", parents=[auth_parent], help="List subscriptions")

    ntf_add = ntf.add_parser("add", parents=[auth_parent], help="Subscribe to translation releases")
    ntf_add.add_argument("--data", required=True, help="Card JSON or @file.json")
    ntf_add.add_argument("--voice", required=True, help="Translation name, e.g. LostFilm")
    ntf_add.add_argument("--season", type=int, default=1)
    ntf_add.add_argument("--episode", type=int, default=1)

    ntf_rm = ntf.add_parser("remove", parents=[auth_parent], help="Remove subscription")
    ntf_rm.add_argument("--id", type=int, required=True)
    add_yes_flag(ntf_rm)

    ntf_st = ntf.add_parser("status", parents=[auth_parent], help="Enable/disable subscription")
    ntf_st.add_argument("--id", type=int, required=True)
    ntf_st.add_argument("--status", type=int, required=True, choices=[0, 1])

    notifications.set_defaults(func=run)
