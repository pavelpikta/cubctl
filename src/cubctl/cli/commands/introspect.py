"""Spec introspection: endpoints, describe, spec, completion, api."""

from __future__ import annotations

import argparse
import json
from typing import Any

from ...spec import find_endpoint, is_premium, load_spec
from ..context import (
    load_json_arg,
    print_json,
    run_with_errors,
)
from ..output import completion_script
from ..runner import run_client_command


def _endpoints(args: argparse.Namespace) -> int:
    for item in load_spec().values():
        if args.category and item["category"] != args.category:
            continue
        if args.scope and not item.get("scope", "").startswith(args.scope):
            continue
        if args.public and item.get("token"):
            continue
        if args.search and args.search.lower() not in f"{item['url']} {item['title']} {item['descr']}".lower():
            continue
        auth = (" [token]" if item.get("token") else "") + (" [premium]" if is_premium(item) else "")
        print(f"{item['method']:4} {item['url']:<45} # {item['category']}/{item['name']}{auth}")
    return 0


def _describe(args: argparse.Namespace) -> int:
    ep = find_endpoint(args.category, args.name)
    print_json({k: ep.get(k) for k in ("method", "url", "title", "descr", "scope", "token", "params", "query", "errors", "responce")} | {"premium": is_premium(ep)})
    return 0


def _spec(args: argparse.Namespace) -> int:
    from ...spec import DOCS_URL, update_spec

    return run_with_errors(lambda: print_json(update_spec(args.url or DOCS_URL, write=args.write)) or 0)


def _completion(args: argparse.Namespace) -> int:
    print(completion_script(args.root_parser, args.shell), end="")
    return 0


def _api(args: argparse.Namespace) -> int:

    ep = find_endpoint(args.category, args.name)
    params: dict[str, Any] = load_json_arg(args.json_body) if args.json_body else {}
    for item in args.param:
        key, sep, val = item.partition("=")
        if not sep:
            raise ValueError(f"--param expects K=V, got {item!r}")
        try:
            params[key] = json.loads(val)
        except ValueError:
            params[key] = val
    return run_client_command(lambda c: c.call(ep["url"], params), args, require_auth=bool(ep.get("token")))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser,
             common_parent: argparse.ArgumentParser) -> None:
    ep = sub.add_parser("endpoints", help="List all supported API endpoints")
    ep.add_argument("--category", help="Only this category")
    ep.add_argument("--scope", help="Only endpoints with this OAuth scope (prefix match)")
    ep.add_argument("--public", action="store_true", help="Only endpoints that need no token")
    ep.add_argument("--search", help="Substring of url/title/description")
    desc = sub.add_parser("describe", help="Show params, errors and example response of an endpoint")
    desc.add_argument("category")
    desc.add_argument("name")
    spec = sub.add_parser("spec", help="Compare/update the bundled API spec with the live docs")
    spec.add_argument("--url", help="Docs page URL (default: cub.best/developer/)")
    spec.add_argument("--write", action="store_true", help="Overwrite api_spec.json (default: diff only)")
    comp = sub.add_parser("completion", help="Print shell completion script")
    comp.add_argument("shell", choices=("bash", "zsh"))

    api = sub.add_parser("api", parents=[auth_parent], help="Call any spec endpoint: api <category> <name>")
    api.add_argument("category")
    api.add_argument("name")
    api.add_argument("--param", "-p", action="append", default=[], metavar="K=V", help="Repeatable; V parsed as JSON if valid")
    api.add_argument("--json-body", help="JSON object or @file merged into params")

    ep.set_defaults(func=_endpoints)
    desc.set_defaults(func=_describe)
    spec.set_defaults(func=lambda a: _spec(a))
    comp.set_defaults(func=_completion)
    api.set_defaults(func=lambda a: run_with_errors(lambda: _api(a)))
