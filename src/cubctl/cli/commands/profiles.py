"""`profiles`: Profile operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import (
    add_yes_flag,
    pick_profile_by_name,
)
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "all": lambda c, a: c.profiles_all(),
    "pick": lambda c, a: pick_profile_by_name(
            c.profiles_all().get("profiles") or [],
            a.name,
            exact=a.exact,
        ),
    "change": lambda c, a: c.profiles_change(a.id, a.name),
    "create": lambda c, a: c.profiles_create(a.name),
    "remove": lambda c, a: c.profiles_remove(a.id),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    profiles = sub.add_parser("profiles", help="Profile operations")
    pr = profiles.add_subparsers(dest="action", required=True)
    pr.add_parser("all", parents=[auth_parent], help="List profiles")

    pr_pick = pr.add_parser("pick", parents=[auth_parent], help="Resolve profile id by name")
    pr_pick.add_argument("--name", required=True, help="Profile name (case-insensitive, partial match)")
    pr_pick.add_argument("--exact", action="store_true", help="Require exact name match")

    pr_change = pr.add_parser("change", parents=[auth_parent], help="Rename profile")
    pr_change.add_argument("--id", type=int, required=True)
    pr_change.add_argument("--name", required=True)

    pr_create = pr.add_parser("create", parents=[auth_parent], help="Create profile")
    pr_create.add_argument("--name", required=True)

    pr_rm = pr.add_parser("remove", parents=[auth_parent], help="Delete profile")
    pr_rm.add_argument("--id", type=int, required=True)
    add_yes_flag(pr_rm)

    profiles.set_defaults(func=run)
