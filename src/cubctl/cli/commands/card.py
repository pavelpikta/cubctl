"""`card`: Card metadata operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import add_yes_flag
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "season": lambda c, a: c.card_season(a.id, a.original_name, a.season),
    "subscribed": lambda c, a: c.card_subscribed(a.id),
    "translations": lambda c, a: c.card_translations(a.id, a.season),
    "unsubscribe": lambda c, a: c.card_unsubscribe(a.id),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    card = sub.add_parser("card", help="Card metadata operations")
    cd = card.add_subparsers(dest="action", required=True)

    cd_season = cd.add_parser("season", parents=[auth_parent], help="List episodes in a season")
    cd_season.add_argument("--id", type=int, required=True)
    cd_season.add_argument("--original-name", required=True)
    cd_season.add_argument("--season", type=int, required=True)

    cd_sub = cd.add_parser("subscribed", parents=[auth_parent], help="Check translation subscription")
    cd_sub.add_argument("--id", type=int, required=True)

    cd_tr = cd.add_parser("translations", parents=[auth_parent], help="List translations")
    cd_tr.add_argument("--id", type=int, required=True)
    cd_tr.add_argument("--season", type=int, required=True)

    cd_unsub = cd.add_parser("unsubscribe", parents=[auth_parent], help="Unsubscribe from translations")
    cd_unsub.add_argument("--id", type=int, required=True)
    add_yes_flag(cd_unsub)

    card.set_defaults(func=run)
