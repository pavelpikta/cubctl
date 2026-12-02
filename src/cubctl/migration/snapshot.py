"""Export, backup and load/save of JSON snapshots."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Iterable

from ..client import CubClient
from ..exceptions import CubApiError

from .bookmarks import fetch_all_bookmarks, normalize_bookmarks_export
from .extras import fetch_extras
from .models import EXTRA_SECTIONS, MIGRATION_VERSION


def export_profile(
    client: CubClient,
    profile_id: int | str,
    *,
    include_notifications: bool = False,
    include_account_meta: bool = True,
    extras: Iterable[str] = (),
) -> dict[str, Any]:
    """Export bookmarks and timeline for a profile to a JSON-serializable dict."""
    client.profile = str(profile_id)
    payload: dict[str, Any] = {
        "version": MIGRATION_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "source_profile": str(profile_id),
        "bookmarks": fetch_all_bookmarks(client),
        "timeline": client.timeline_dump(),
    }

    if include_notifications:
        response = client.notifications_all()
        payload["notifications"] = response.get("notifications") or []

    payload.update(fetch_extras(client, extras))

    if include_account_meta:
        payload["account"] = _account_metadata(client, profile_id)

    payload["summary"] = summarize_export(payload)
    return payload


def _account_metadata(client: CubClient, profile_id: int | str) -> dict[str, Any]:
    meta: dict[str, Any] = {"profile_id": str(profile_id)}
    try:
        user = client.users_get().get("user") or {}
        meta["email"] = user.get("email")
        meta["user_id"] = user.get("id")
    except CubApiError:
        pass
    try:
        for profile in client.profiles_all().get("profiles") or []:
            if str(profile.get("id")) == str(profile_id):
                meta["profile_name"] = profile.get("name")
                break
    except CubApiError:
        pass
    return meta


def summarize_export(payload: dict[str, Any]) -> dict[str, Any]:
    bookmarks = normalize_bookmarks_export(payload.get("bookmarks") or {})
    timeline = payload.get("timeline") or {}
    return {
        "bookmarks": {key: len(entries) for key, entries in sorted(bookmarks.items())},
        "timeline": len(timeline.get("timelines") or {}),
        "notifications": len(payload.get("notifications") or []),
        **{k: len(payload[k]) for k in EXTRA_SECTIONS if k in payload},
    }


def default_backup_path(profile_id: int | str, *, profile_name: str | None = None) -> str:
    """Build a default backup filename."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    slug = profile_name or f"profile-{profile_id}"
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in slug).strip("-") or str(profile_id)
    return f"cub-backup-{safe}-{stamp}.json"


def backup_profile(
    client: CubClient,
    profile_id: int | str,
    path: str,
    *,
    include_notifications: bool = True,
    extras: Iterable[str] = (),
) -> dict[str, Any]:
    """Create a JSON backup file for a profile."""
    payload = export_profile(
        client,
        profile_id,
        include_notifications=include_notifications,
        extras=extras,
    )
    save_export(path, payload)
    return payload


def save_export(path: str, payload: dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def load_export(path: str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)
    if payload.get("version") not in (1, 2, MIGRATION_VERSION):
        raise ValueError(f"Unsupported export version: {payload.get('version')}")
    return payload
