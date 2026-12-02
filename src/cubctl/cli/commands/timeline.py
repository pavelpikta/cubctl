"""`timeline`: Playback timecode operations (Premium)."""

from __future__ import annotations

import argparse
import sys
from typing import Any, Callable

from ...client import CubClient
from ...hash_utils import movie_timecode_hash, tv_timecode_hash
from ..context import (
    print_json,
)
from ..runner import make_run


HANDLERS: dict[str, Callable[[CubClient, argparse.Namespace], Any]] = {
    "all": lambda c, a: c.timeline_all(full=a.full),
    "changelog": lambda c, a: c.timeline_changelog(a.since),
    "dump": lambda c, a: c.timeline_dump(),
    "update": lambda c, a: c.timeline_update(
            a.hash,
            a.time,
            a.duration,
            a.percent,
            a.profile_id or c.profile,
        ),
}

def _hash(args: argparse.Namespace) -> int:
    if args.movie:
        print_json({"hash": movie_timecode_hash(args.movie)})
        return 0
    if args.tv_season is not None and args.tv_episode is not None and args.tv_name:
        print_json({"hash": tv_timecode_hash(args.tv_season, args.tv_episode, args.tv_name)})
        return 0
    print("Error: use --movie TITLE or --tv-season N --tv-episode N --tv-name NAME", file=sys.stderr)
    return 1


_run_api_action = make_run(HANDLERS)


def run(args: argparse.Namespace) -> int:
    return _hash(args) if args.action == "hash" else _run_api_action(args)


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    timeline = sub.add_parser("timeline", help="Playback timecode operations (Premium)")
    tl = timeline.add_subparsers(dest="action", required=True)

    tl_all = tl.add_parser("all", parents=[auth_parent], help="Get timecodes")
    tl_all.add_argument("--full", type=int, choices=[0, 1])

    tl_cl = tl.add_parser("changelog", parents=[auth_parent], help="Changes since timestamp")
    tl_cl.add_argument("--since", type=int, required=True, help="Timestamp ms")

    tl.add_parser("dump", parents=[auth_parent], help="Full export with version")

    tl_up = tl.add_parser("update", parents=[auth_parent], help="Save timecode")
    tl_up.add_argument("--hash", help="Timecode hash (see hash subcommand)")
    tl_up.add_argument("--time", type=int, required=True, help="Position seconds")
    tl_up.add_argument("--duration", type=int, required=True)
    tl_up.add_argument("--percent", type=int, required=True)
    tl_up.add_argument(
        "--profile-id",
        type=int,
        help="CUB profile ID (default: from --account slot or saved config)",
    )

    tl_hash = tl.add_parser("hash", parents=[common_parent], help="Compute timeline hash (no API call)")
    tl_hash.add_argument("--movie", metavar="ORIGINAL_TITLE", help="Movie original_title")
    tl_hash.add_argument("--tv-season", type=int)
    tl_hash.add_argument("--tv-episode", type=int)
    tl_hash.add_argument("--tv-name", help="TV original_name")

    timeline.set_defaults(func=run)
