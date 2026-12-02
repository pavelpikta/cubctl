"""Fetch the live docs page, diff against the bundled spec, optionally rewrite it."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests

from .client import load_spec
from .exceptions import CubApiError

DOCS_URL = "https://cub.best/developer/"
SPEC_PATH = Path(__file__).with_name("api_spec.json")


def parse_docs(html: str) -> tuple[list[dict[str, Any]], str]:
    """Return (endpoints, docs version) from the page; the spec is inline JS: `let data = [...]`."""
    marker = "let data = "
    if marker not in html:
        raise CubApiError("Docs page format changed: `let data = ` not found")
    data, _ = json.JSONDecoder().raw_decode(html[html.index(marker) + len(marker):])
    m = re.search(r"style\.css\?v=([\d.]+)", html)
    return data, m.group(1) if m else "?"


def diff_spec(new: list[dict[str, Any]]) -> dict[str, list[str]]:
    old = load_spec()
    new_by_url = {e["url"]: e for e in new}
    return {
        "added": sorted(new_by_url.keys() - old.keys()),
        "removed": sorted(old.keys() - new_by_url.keys()),
        "changed": sorted(u for u in new_by_url.keys() & old.keys() if new_by_url[u] != old[u]),
    }


def update_spec(url: str = DOCS_URL, *, write: bool = False, timeout: float = 30.0) -> dict[str, Any]:
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    data, version = parse_docs(resp.text)
    result: dict[str, Any] = {"docs_version": version, "endpoints": len(data), **diff_spec(data)}
    if write:
        SPEC_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        load_spec.cache_clear()
    result["written"] = write
    return result
