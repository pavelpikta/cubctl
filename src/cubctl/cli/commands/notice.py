"""`notice`: Notice operations."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ...client import CubClient
from ..context import add_yes_flag
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "all": lambda c, a: c.notice_all(),
    "clear": lambda c, a: c.notice_clear(),
}

run = make_run(HANDLERS)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    notice = sub.add_parser("notice", help="Notice operations")
    nt = notice.add_subparsers(dest="action", required=True)
    nt.add_parser("all", parents=[auth_parent], help="Get notices")
    add_yes_flag(nt.add_parser("clear", parents=[auth_parent], help="Mark all notices read"))

    notice.set_defaults(func=run)
