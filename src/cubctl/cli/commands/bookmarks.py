"""`bookmarks`: Bookmark operations."""

from __future__ import annotations

import argparse
import json
from typing import Any, Callable

from ...client import CubClient
from ..context import (
    add_yes_flag,
    BOOKMARK_TYPE_CHOICES,
    load_json_arg,
)
from ..runner import make_run


def _bookmarks_remove(client: CubClient, args: argparse.Namespace) -> Any:
    if args.id is None and not args.list:
        raise ValueError("Provide --id or --list '[1,2,3]'")
    return client.bookmarks_remove(
        id=args.id,
        list=json.loads(args.list) if args.list else None,
    )


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "all": lambda c, a: c.bookmarks_all(full=a.full, type=a.type),
    "counts": lambda c, a: {
            "counts": c.bookmarks_all(type=a.type, full=1).get("counts") or [],
            "profile": c.profile,
        },
    "add": lambda c, a: c.bookmarks_add(load_json_arg(a.data), a.type),
    "remove": lambda c, a: _bookmarks_remove(c, a),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    bookmarks = sub.add_parser("bookmarks", help="Bookmark operations")
    bm = bookmarks.add_subparsers(dest="action", required=True)

    bm_all = bm.add_parser("all", parents=[auth_parent], help="List bookmarks")
    bm_all.add_argument(
        "--full",
        type=int,
        choices=[0, 1],
        help="1 = all internal types (viewed, scheduled, look, thrown, …); omit --type to fetch everything",
    )
    bm_all.add_argument("--type", choices=list(BOOKMARK_TYPE_CHOICES))

    bm_counts = bm.add_parser("counts", parents=[auth_parent], help="Show bookmark counts by internal type")
    bm_counts.add_argument("--type", choices=list(BOOKMARK_TYPE_CHOICES), help="Optional filter (still returns all counts)")

    bm_add = bm.add_parser("add", parents=[auth_parent], help="Add bookmark")
    bm_add.add_argument("--data", required=True, help="Card JSON string or @file.json")
    bm_add.add_argument("--type", required=True, choices=list(BOOKMARK_TYPE_CHOICES))

    bm_rm = bm.add_parser("remove", parents=[auth_parent], help="Remove bookmark(s)")
    bm_rm.add_argument("--id", type=int, help="Single bookmark record id")
    bm_rm.add_argument("--list", help="JSON array of ids, e.g. '[1,2,3]'")
    add_yes_flag(bm_rm)

    bookmarks.set_defaults(func=run)
