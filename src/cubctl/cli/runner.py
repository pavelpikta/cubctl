"""Run a client action and render the result; build per-category handler tables."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ..client import CubClient
from .context import client_from_args, command_requires_auth, run_with_errors
from .output import render, select


def run_client_command(
    action: Callable[[CubClient], Any],
    args: argparse.Namespace,
    *,
    require_auth: bool = False,
    quiet: bool = False,
) -> int:
    client = client_from_args(args, require_auth=require_auth)
    result = select(action(client), getattr(args, "select", None))
    render(result, getattr(args, "format", "json"), compact=quiet)
    return 0


def make_run(handlers: dict[str, Callable[[CubClient, argparse.Namespace], Any]]) -> Callable[[argparse.Namespace], int]:
    """`run(args)` for a category whose actions map 1:1 to a client call."""

    def run(args: argparse.Namespace) -> int:
        handler = handlers.get(getattr(args, "action", None))
        if not handler:
            print(f"Unknown command: {args.command} {getattr(args, 'action', None)}")
            return 1
        return run_with_errors(
            lambda: run_client_command(
                lambda client: handler(client, args),
                args,
                require_auth=command_requires_auth(args),
                quiet=getattr(args, "quiet", False),
            )
        )

    return run
