"""Bookmark fetch/normalize/import."""

from __future__ import annotations

import json
import time
from typing import Any, Iterable

from ..client import CubClient
from ..exceptions import CubApiError

from .models import MergeMode, MigrationResult, ProgressCallback, SectionStats


def _bookmark_key(entry: dict[str, Any]) -> tuple[str, str]:
    return (str(entry.get("type", "")), str(entry.get("card_id", "")))


def _decode_card_data(entry: dict[str, Any]) -> dict[str, Any] | str:
    raw = entry.get("data")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        return json.loads(raw)
    return {}


def fetch_all_bookmarks(client: CubClient) -> dict[str, list[dict[str, Any]]]:
    """Fetch all bookmarks (full=1) grouped by internal type (viewed, scheduled, …)."""
    response = client.bookmarks_all(full=1)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for entry in response.get("bookmarks") or []:
        bookmark_type = str(entry.get("type") or "unknown")
        grouped.setdefault(bookmark_type, []).append(entry)
    return grouped


def normalize_bookmarks_export(bookmarks: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Normalize bookmark export payloads into a type → entries map."""
    normalized: dict[str, list[dict[str, Any]]] = {}
    for key, entries in (bookmarks or {}).items():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            bookmark_type = str(entry.get("type") or key)
            normalized.setdefault(bookmark_type, []).append(entry)
    return normalized


def _existing_bookmark_keys(client: CubClient) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    response = client.bookmarks_all(full=1)
    for entry in response.get("bookmarks") or []:
        keys.add(_bookmark_key(entry))
    return keys


def import_bookmarks(
    client: CubClient,
    profile_id: int | str,
    bookmarks_by_type: dict[str, Iterable[dict[str, Any]]],
    *,
    dry_run: bool = False,
    merge: MergeMode = "skip",
    result: MigrationResult | None = None,
    on_progress: ProgressCallback | None = None,
    delay_seconds: float = 0.0,
) -> dict[str, SectionStats]:
    """Import bookmarks into a profile (all internal types)."""
    client.profile = str(profile_id)
    normalized = normalize_bookmarks_export(dict(bookmarks_by_type))
    stats = {bookmark_type: SectionStats() for bookmark_type in normalized}
    existing = _existing_bookmark_keys(client) if merge == "skip" else set()

    for bookmark_type, entries in normalized.items():
        section = stats[bookmark_type]
        for entry in entries:
            section.exported += 1
            key = _bookmark_key(entry)
            if merge == "skip" and key in existing:
                section.skipped += 1
                continue

            card_data = _decode_card_data(entry)
            api_type = str(entry.get("type") or bookmark_type)
            if dry_run:
                section.imported += 1
                existing.add(key)
                continue

            try:
                client.bookmarks_add(card_data, api_type)
                section.imported += 1
                existing.add(key)
                if on_progress:
                    on_progress(f"bookmark {api_type}/{key[1]}")
                if delay_seconds:
                    time.sleep(delay_seconds)
            except CubApiError as exc:
                section.failed += 1
                if result is not None:
                    result.errors.append(f"bookmark {api_type}/{key[1]}: {exc}")

    return stats
