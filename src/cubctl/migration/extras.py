"""Extra sections: history, collections, person, plugins, iptv."""

from __future__ import annotations

import json
import time
from typing import Any, Callable, Iterable

from ..client import CubClient
from ..exceptions import CubApiError

from .models import EXTRA_SECTIONS, MigrationResult, ProgressCallback, SectionStats


def _fetch_paged(client: CubClient, url: str, key: str, max_pages: int = 200) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        res = client.call(url, {"page": page})
        batch = res.get(key) or []
        rows.extend(batch)
        if not batch or page >= (res.get("total_pages") or 0) > 0:
            break
    return rows


_FETCHERS: dict[str, Callable[[CubClient], list[dict[str, Any]]]] = {
    "history": lambda c: _fetch_paged(c, "history/list", "history"),
    "collections": lambda c: _fetch_paged(c, "collections/saved-list", "results"),
    "person": lambda c: c.call("person/list").get("results") or [],
    "plugins": lambda c: c.call("plugins/all").get("plugins") or [],
    "iptv": lambda c: c.call("iptv/all").get("iptv") or [],
}


def fetch_extras(client: CubClient, extras: Iterable[str]) -> dict[str, Any]:
    """Fetch the requested extra sections; a failing section is reported in `export_errors`."""
    out: dict[str, Any] = {}
    for name in extras:
        if name not in _FETCHERS:
            raise ValueError(f"Unknown section: {name} (choose from {', '.join(EXTRA_SECTIONS)})")
        try:
            out[name] = _FETCHERS[name](client)
        except CubApiError as exc:
            out.setdefault("export_errors", {})[name] = str(exc)
    return out


def _history_key(e: dict[str, Any]) -> tuple[Any, ...] | None:
    if not e.get("card_id") or not e.get("watched_at"):
        return None
    return (e["card_id"], e.get("season") or 0, e.get("episode") or 0, int(e["watched_at"]))


def _add_history(client: CubClient, e: dict[str, Any]) -> None:
    params = {k: e[k] for k in ("season", "episode") if e.get(k)}
    client.call("history/add", {"card_id": e["card_id"], "watched_at": int(e["watched_at"]), **params})


def _save_collection(client: CubClient, e: dict[str, Any]) -> None:
    # collections/save is a toggle: if it un-saved something, toggle back
    if client.call("collections/save", {"id": e["id"]}).get("saved") is False:
        client.call("collections/save", {"id": e["id"]})


def _create_link(url: str, key: str) -> Callable[[CubClient, dict[str, Any]], None]:
    def create(client: CubClient, e: dict[str, Any]) -> None:
        res = client.call(f"{url}/create", {k: e[k] for k in ("url", "name") if e.get(k)})
        if e.get("status") == 0:  # created enabled; shortcut: per-profile visibility (`profiles`) is not restored
            client.call(f"{url}/status", {"id": res[key]["id"], "status": 0})

    return create


def import_extras(
    client: CubClient,
    profile_id: int | str,
    payload: dict[str, Any],
    extras: Iterable[str],
    *,
    dry_run: bool = False,
    result: MigrationResult | None = None,
    on_progress: ProgressCallback | None = None,
    delay_seconds: float = 0.0,
) -> dict[str, SectionStats]:
    """Import history/collections/person/plugins/iptv, skipping entries the target already has."""
    client.profile = str(profile_id)
    # name -> (key of an entry, add one entry)
    plan: dict[str, tuple[Callable[[dict[str, Any]], Any], Callable[[CubClient, dict[str, Any]], None]]] = {
        "history": (_history_key, _add_history),
        "collections": (lambda e: e.get("id"), _save_collection),
        "person": (lambda e: e.get("person_id") or (e.get("person") or {}).get("id"),
                   lambda c, e: c.call("person/subscribe", {"person": json.dumps(e["person"], ensure_ascii=False)})),
        "plugins": (lambda e: e.get("url"), _create_link("plugins", "plugin")),
        "iptv": (lambda e: e.get("url"), _create_link("iptv", "iptv")),
    }
    stats: dict[str, SectionStats] = {}
    for name in extras:
        if name not in plan:
            raise ValueError(f"Unknown section: {name} (choose from {', '.join(EXTRA_SECTIONS)})")
        entries = payload.get(name)
        if entries is None:
            continue
        key_of, add = plan[name]
        section = stats[name] = SectionStats()
        existing = {key_of(e) for e in _FETCHERS[name](client)}
        for entry in entries:
            section.exported += 1
            key = key_of(entry)
            if key is None or key in existing:
                section.skipped += 1
                continue
            if not dry_run:
                try:
                    add(client, entry)
                except (CubApiError, KeyError, ValueError) as exc:
                    section.failed += 1
                    if result is not None:
                        result.errors.append(f"{name} {key}: {exc}")
                    continue
                if on_progress:
                    on_progress(f"{name} {key}")
                if delay_seconds:
                    time.sleep(delay_seconds)
            section.imported += 1
            existing.add(key)
    return stats
