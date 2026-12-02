"""Translation notification import."""

from __future__ import annotations

import json
import time
from typing import Any, Iterable

from ..client import CubClient
from ..exceptions import CubApiError

from .models import MigrationResult, ProgressCallback, SectionStats


def import_notifications(
    client: CubClient,
    notifications: Iterable[dict[str, Any]],
    *,
    dry_run: bool = False,
    result: MigrationResult | None = None,
    on_progress: ProgressCallback | None = None,
    delay_seconds: float = 0.0,
) -> SectionStats:
    """Import translation notification subscriptions (account-level)."""
    stats = SectionStats()
    existing_ids = {
        str(item.get("id"))
        for item in client.notifications_all().get("notifications") or []
    }

    for entry in notifications:
        stats.exported += 1
        voice = entry.get("voice") or entry.get("voice_name")
        card_raw = entry.get("card") or entry.get("data")
        if not voice or not card_raw:
            stats.skipped += 1
            continue

        card_data = json.loads(card_raw) if isinstance(card_raw, str) else card_raw
        season = int(entry.get("season") or 1)
        episode = int(entry.get("episode") or 1)
        entry_id = str(entry.get("id", ""))

        if entry_id and entry_id in existing_ids:
            stats.skipped += 1
            continue

        if dry_run:
            stats.imported += 1
            continue

        try:
            client.notifications_add(card_data, voice, season=season, episode=episode)
            stats.imported += 1
            if on_progress:
                on_progress(f"notification {voice}")
            if delay_seconds:
                time.sleep(delay_seconds)
        except CubApiError as exc:
            stats.failed += 1
            if result is not None:
                result.errors.append(f"notification {voice}: {exc}")

    return stats
