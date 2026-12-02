"""`collections`: Collection operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import add_yes_flag
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "list": lambda c, a: c.collections_list(page=a.page, cid=a.cid, category=a.category),
    "roll": lambda c, a: c.collections_roll(cid=a.cid),
    "top-collectors": lambda c, a: c.collections_top_collectors(),
    "view": lambda c, a: c.collections_view(a.id, page=a.page),
    "add": lambda c, a: c.collections_add(a.id, a.card_id, a.card_type),
    "background": lambda c, a: c.collections_background(a.id, a.backdrop_path),
    "change": lambda c, a: c.collections_change(a.id, a.title, a.public),
    "create": lambda c, a: c.collections_create(a.name),
    "liked": lambda c, a: c.collections_liked(a.id, a.dir),
    "remove-card": lambda c, a: c.collections_remove_card(a.id, a.card_id, a.card_type),
    "remove": lambda c, a: c.collections_remove(a.id),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    collections = sub.add_parser("collections", help="Collection operations")
    col = collections.add_subparsers(dest="action", required=True)

    col_list = col.add_parser("list", parents=[auth_parent], help="List collections")
    col_list.add_argument("--page", type=int)
    col_list.add_argument("--cid", type=int, help="Filter by user id")
    col_list.add_argument(
        "--category",
        choices=["week", "month", "top", "new", "big", "all", "top-collector"],
    )

    col_roll = col.add_parser("roll", parents=[auth_parent], help="Latest 20 public collections")
    col_roll.add_argument("--cid", type=int)

    col.add_parser("top-collectors", parents=[auth_parent], help="Top 10 collectors")

    col_view = col.add_parser("view", parents=[auth_parent], help="View collection cards")
    col_view.add_argument("id", type=int)
    col_view.add_argument("--page", type=int)

    col_add = col.add_parser("add", parents=[auth_parent], help="Add card to collection")
    col_add.add_argument("--id", type=int, required=True, help="Collection id")
    col_add.add_argument("--card-id", type=int, required=True)
    col_add.add_argument("--card-type", required=True, choices=["movie", "tv"])

    col_bg = col.add_parser("background", parents=[auth_parent], help="Set collection backdrop")
    col_bg.add_argument("--id", type=int, required=True)
    col_bg.add_argument("--backdrop-path", required=True)

    col_change = col.add_parser("change", parents=[auth_parent], help="Change collection title/visibility")
    col_change.add_argument("--id", type=int, required=True)
    col_change.add_argument("--title", required=True)
    col_change.add_argument("--public", type=int, required=True, choices=[0, 1])

    col_create = col.add_parser("create", parents=[auth_parent], help="Create collection")
    col_create.add_argument("--name", required=True)

    col_liked = col.add_parser("liked", parents=[auth_parent], help="Like/unlike collection")
    col_liked.add_argument("--id", type=int, required=True)
    col_liked.add_argument("--dir", type=int, required=True, choices=[1, -1])

    col_rc = col.add_parser("remove-card", parents=[auth_parent], help="Remove card from collection")
    col_rc.add_argument("--id", type=int, required=True)
    col_rc.add_argument("--card-id", type=int, required=True)
    col_rc.add_argument("--card-type", required=True, choices=["movie", "tv"])
    add_yes_flag(col_rc)

    col_rm = col.add_parser("remove", parents=[auth_parent], help="Delete collection")
    col_rm.add_argument("--id", type=int, required=True)
    add_yes_flag(col_rm)

    collections.set_defaults(func=run)
