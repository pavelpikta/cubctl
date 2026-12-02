"""`reactions`: Card reaction operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "add": lambda c, a: c.reactions_add(a.card_id, a.type),
    "get": lambda c, a: c.reactions_get(a.card_id),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    reactions = sub.add_parser("reactions", help="Card reaction operations")
    rx = reactions.add_subparsers(dest="action", required=True)

    rx_add = rx.add_parser("add", parents=[auth_parent], help="Add reaction")
    rx_add.add_argument("card_id", help="e.g. movie_539972 or tv_125988")
    rx_add.add_argument("type", choices=["fire", "nice", "think", "bore", "shit"])

    rx_get = rx.add_parser("get", parents=[auth_parent], help="Get reactions")
    rx_get.add_argument("card_id", help="e.g. movie_539972 or tv_125988")

    reactions.set_defaults(func=run)
