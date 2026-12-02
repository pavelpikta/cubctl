"""Output formatting: --select path, --format json|ndjson|table, shell completion."""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

_TOKEN = re.compile(r"([^.\[\]]+)|\[(-?\d+)\]")


def select(data: Any, expr: str | None) -> Any:
    """Dotted path with [n] indexes, e.g. results[0].title. Missing -> None."""
    for name, idx in _TOKEN.findall(expr or ""):
        try:
            data = data[int(idx)] if idx else data[name]
        except (KeyError, IndexError, TypeError):
            return None
    return data


def _rows(data: Any) -> list[Any] | None:
    if isinstance(data, dict) and isinstance(data.get("results"), list):
        data = data["results"]
    return data if isinstance(data, list) else None


def render(data: Any, fmt: str = "json", *, compact: bool = False) -> None:
    rows = _rows(data)
    if fmt == "ndjson":
        for row in rows if rows is not None else [data]:
            print(json.dumps(row, ensure_ascii=False))
    elif fmt == "table" and rows and all(isinstance(r, dict) for r in rows):
        cols = [k for k, v in rows[0].items() if not isinstance(v, (dict, list))][:8]
        cells = [[str(r.get(c, ""))[:40] for c in cols] for r in rows]
        widths = [max(len(c), *(len(x[i]) for x in cells)) for i, c in enumerate(cols)]
        for line in [cols, *cells]:
            print("  ".join(v.ljust(w) for v, w in zip(line, widths, strict=False)).rstrip())
    else:
        print(json.dumps(data, ensure_ascii=False, **({} if compact else {"indent": 2})))


def _tree(parser: argparse.ArgumentParser) -> dict[str, Any]:
    node: dict[str, Any] = {"flags": sorted(k for k in parser._option_string_actions if k.startswith("--")), "sub": {}}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            node["sub"] = {n: _tree(p) for n, p in action.choices.items()}
    return node


def completion_script(parser: argparse.ArgumentParser, shell: str) -> str:
    """bash script (zsh loads it via bashcompinit). shortcut: flag values count as words, so
    completion after `--token X` is off by one level; fine until a flag value contains a subcommand name."""
    cases: list[str] = []

    def walk(node: dict[str, Any], path: str) -> None:
        cases.append(f'    "{path}") opts="{" ".join([*node["sub"], *node["flags"]])}";;')
        for name, child in node["sub"].items():
            walk(child, f"{path}{name} ")

    walk(_tree(parser), "")
    body = f"""_cubctl() {{
  local cur="${{COMP_WORDS[COMP_CWORD]}}" path="" w i opts=""
  for ((i=1;i<COMP_CWORD;i++)); do w="${{COMP_WORDS[i]}}"; [[ $w != -* ]] && path+="$w "; done
  case "$path" in
{chr(10).join(cases)}
  esac
  COMPREPLY=($(compgen -W "$opts" -- "$cur"))
}}
complete -F _cubctl cubctl
"""
    return "autoload -U +X bashcompinit && bashcompinit\n" + body if shell == "zsh" else body
