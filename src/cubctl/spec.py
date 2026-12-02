"""API spec: bundled endpoint table, lookups, and updating it from the live docs page."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import requests

from .exceptions import CubApiError

DOCS_URL = "https://cub.best/developer/"
SPEC_PATH = Path(__file__).with_name("api_spec.json")


@lru_cache(maxsize=1)
def load_spec() -> dict[str, dict[str, Any]]:
    """Endpoint specs from api_spec.json keyed by url template."""
    return {e["url"]: e for e in json.loads(SPEC_PATH.read_text(encoding="utf-8"))}


@lru_cache(maxsize=1)
def _templates() -> list[tuple[re.Pattern[str], dict[str, Any]]]:
    return [(re.compile("^" + re.sub(r"\\\{\w+\\\}", "[^/]+", re.escape(u)) + "$"), e) for u, e in load_spec().items()]


COMMON_ERRORS = {
    "429": "429 — Rate limit exceeded; retry after the Retry-After delay",
    "700": "700 — Not signed in: no token, or it is invalid or revoked; log in again (cubctl accounts add NAME)",
}


def error_hint(path: str, code: Any) -> str | None:
    """Spec description of API error `code` for the endpoint behind `path` (templated urls supported)."""
    path = path.lstrip("/")
    ep = load_spec().get(path) or next((e for rx, e in _templates() if rx.match(path)), None)
    for err in (ep or {}).get("errors", []):
        if str(err["name"]) == str(code):
            return f"{err['name']} — {err['descr']}"
    return COMMON_ERRORS.get(str(code))


def is_premium(ep: dict[str, Any]) -> bool:
    text = " ".join([ep["descr"], *(p["descr"] for p in ep.get("params", []) + ep.get("query", []))]).lower()
    return "premium" in text or "премиум" in text or any(str(e["name"]) == "555" for e in ep.get("errors", []))


def find_endpoint(category: str, name: str) -> dict[str, Any]:
    """Look up by CLI-style (category, name); hyphens and underscores are interchangeable."""
    category = category.replace("-", "_")
    for e in load_spec().values():
        if (e["category"], e["name"]) == (category, name):
            return e
    raise ValueError(f"Unknown endpoint {category}/{name} (see `cubctl endpoints`)")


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
