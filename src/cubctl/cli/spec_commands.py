"""Generate typed argparse commands from api_spec.json and run them."""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

from ..client import CubClient
from ..spec import load_spec
from .context import DESTRUCTIVE, confirm_destructive, read_secret, run_with_errors
from .runner import run_client_command

# Flags already provided by the shared auth parent / this module.
SECRET_PARAMS = {"password", "pincode", "client_secret", "refresh_token"}  # value `-` = read from stdin/TTY
RESERVED = {"token", "profile", "account", "base-url", "timeout", "dry-run", "yes", "retries"}
_PATH = re.compile(r"\{(\w+)\}")


def _cmd(category: str) -> str:
    return category.replace("_", "-")


def _all_params(ep: dict[str, Any]) -> list[dict[str, Any]]:
    return [*ep.get("params", []), *ep.get("query", [])]


def _flag(name: str) -> str:
    flag = name.replace("_", "-")
    return f"--body-{flag}" if flag in RESERVED else f"--{flag}"


def _json_or_csv(value: str) -> Any:
    try:
        return json.loads(value)
    except ValueError:
        return [int(v) if v.strip().lstrip("-").isdigit() else v.strip() for v in value.split(",")]


def _help(text: str, ep: dict[str, Any], required: bool) -> str:
    text = " ".join(text.replace("*r", "").split()).replace("%", "%%")
    return f"{text} (required)" if required else text


def _category_actions(parser: argparse.ArgumentParser) -> argparse._SubParsersAction:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    raise ValueError(f"{parser.prog} has no subcommands")


def register_spec_commands(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser) -> None:
    """Add `cubctl <category> <name>` for every spec endpoint without a hand-written command."""
    for ep in load_spec().values():
        cat = _cmd(ep["category"])
        cat_parser = sub.choices.get(cat)
        if cat_parser is None:
            cat_parser = sub.add_parser(cat, help=f"{cat} endpoints")
            cat_parser.add_subparsers(dest="action", required=True)
        actions = _category_actions(cat_parser)
        if ep["name"] in actions.choices:
            continue
        in_path = set(_PATH.findall(ep["url"]))
        scope = f" [scope: {ep['scope']}]" if ep.get("scope") else ""
        p = actions.add_parser(
            ep["name"],
            parents=[auth_parent],
            help=(ep["title"] + scope).replace("%", "%%"),
            description=f"{ep['method']} {ep['url']}{scope}\n\n{ep['descr']}",
        )
        for prm in _all_params(ep):
            required = "*r" in prm["descr"] or prm["name"] in in_path
            kw: dict[str, Any] = {"dest": f"p_{prm['name']}", "help": _help(prm["descr"], ep, required)}
            t = prm["type"]
            if t == "integer":
                kw["type"] = int
            elif t == "number":
                kw["type"] = float
            elif t == "boolean":
                kw["action"] = argparse.BooleanOptionalAction
            elif t == "array":
                kw["type"] = _json_or_csv
            if t != "boolean":
                kw["metavar"] = "PATH" if t == "file" else prm["name"].upper()
                kw["required"] = required
            p.add_argument(_flag(prm["name"]), **kw)
        if any(x["name"] == "page" for x in _all_params(ep)):
            p.add_argument("--all-pages", action="store_true", help="Fetch pages from 1 until empty (max 100), merge `results`")
        p.add_argument("--dry-run", action="store_true", dest="http_dry_run", help="Print the request, do not send")
        if DESTRUCTIVE.search(ep["name"]):
            p.add_argument("--yes", "-y", action="store_true", help="Skip the confirmation prompt")
        p.set_defaults(spec_url=ep["url"], func=run)


def run_spec_command(client: CubClient, args: argparse.Namespace) -> Any:
    ep = load_spec()[args.spec_url]
    if DESTRUCTIVE.search(ep["name"]) and not args.http_dry_run:
        confirm_destructive(args, f"call {ep['method']} {ep['url']} (destructive)")
    params: dict[str, Any] = {}
    files: dict[str, str] = {}
    for prm in _all_params(ep):
        value = getattr(args, f"p_{prm['name']}", None)
        if value is None:
            continue
        if prm["name"] in SECRET_PARAMS and isinstance(value, str):
            value = read_secret(value, f"{prm['name']}: ")
        (files if prm["type"] == "file" else params)[prm["name"]] = value
    client.dry_run = getattr(args, "http_dry_run", False)
    if getattr(args, "all_pages", False) and not client.dry_run:
        merged: dict[str, Any] = {"results": []}
        for page in range(1, 101):  # shortcut: stops on first page without `results`, no total_pages check
            res = client.call(ep["url"], {**params, "page": page}, files=files or None)
            rows = res.get("results") if isinstance(res, dict) else None
            if not rows:
                break
            merged["results"].extend(rows)
        return merged
    return client.call(ep["url"], params, files=files or None)


def run(args: argparse.Namespace) -> int:
    require = bool(load_spec()[args.spec_url].get("token")) and not args.http_dry_run
    return run_with_errors(lambda: run_client_command(lambda c: run_spec_command(c, args), args, require_auth=require))
