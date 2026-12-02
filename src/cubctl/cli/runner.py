"""Run a client action and render the result; build per-category handler tables."""

from __future__ import annotations

import argparse
from typing import Any, Callable

from ..client import CubClient
from .context import DESTRUCTIVE, client_from_args, command_requires_auth, confirm_destructive, run_with_errors
from .output import render, select


def run_client_command(
    action: Callable[[CubClient], Any],
    args: argparse.Namespace,
    *,
    require_auth: bool = False,
    quiet: bool = False,
) -> int:
    client = client_from_args(args, require_auth=require_auth)
    if getattr(args, "all_profiles", False):
        result = _per_profile(client, action)
    else:
        result = action(client)
    result = select(result, getattr(args, "select", None))
    render(result, getattr(args, "format", "json"), compact=quiet)
    return 0


def _per_profile(client: CubClient, action: Callable[[CubClient], Any]) -> dict[str, Any]:
    profiles = client.profiles_all().get("profiles") or []
    if not profiles:
        raise ValueError("--all-profiles: the account has no profiles")
    results: dict[str, Any] = {}
    for profile in profiles:
        client.profile = str(profile["id"])
        results[client.profile] = action(client)
    return results


def make_run(handlers: dict[str, Callable[[CubClient, argparse.Namespace], Any]]) -> Callable[[argparse.Namespace], int]:
    """`run(args)` for a category whose actions map 1:1 to a client call."""

    def run(args: argparse.Namespace) -> int:
        handler = handlers.get(getattr(args, "action", None))
        if not handler:
            print(f"Unknown command: {args.command} {getattr(args, 'action', None)}")
            return 1
        def go() -> int:
            if DESTRUCTIVE.search(args.action):
                confirm_destructive(args, f"run `{args.command} {args.action}` (destructive)")
            return run_client_command(
                lambda client: handler(client, args),
                args,
                require_auth=command_requires_auth(args),
                quiet=getattr(args, "quiet", False),
            )

        return run_with_errors(go)

    return run
