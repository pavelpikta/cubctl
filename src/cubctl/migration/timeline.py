"""Timeline (timecodes) import."""

from __future__ import annotations

import time
from typing import Any

from ..client import CubClient
from ..exceptions import CubApiError

from .models import MergeMode, MigrationResult, ProgressCallback, SectionStats


def import_timeline(
    client: CubClient,
    profile_id: int | str,
    timeline_dump: dict[str, Any],
    *,
    dry_run: bool = False,
    merge: MergeMode = "skip",
    result: MigrationResult | None = None,
    on_progress: ProgressCallback | None = None,
    delay_seconds: float = 0.0,
) -> SectionStats:
    """Import playback timecodes into a profile (requires Premium)."""
    client.profile = str(profile_id)
    stats = SectionStats()
    timelines = timeline_dump.get("timelines") or {}
    stats.exported = len(timelines)

    existing: set[str] = set()
    if merge == "skip":
        current = client.timeline_dump()
        existing = set((current.get("timelines") or {}).keys())

    target_profile = int(profile_id)
    for hash_key, entry in timelines.items():
        if merge == "skip" and hash_key in existing:
            stats.skipped += 1
            continue

        timecode_hash = str(entry.get("hash") or hash_key)
        time_sec = int(float(entry.get("time") or 0))
        duration = int(float(entry.get("duration") or 0))
        percent = int(float(entry.get("percent") or 0))

        if dry_run:
            stats.imported += 1
            continue

        try:
            client.timeline_update(
                hash=timecode_hash,
                time=time_sec,
                duration=duration,
                percent=percent,
                profile=target_profile,
            )
            stats.imported += 1
            if on_progress:
                on_progress(f"timeline {timecode_hash}")
            if delay_seconds:
                time.sleep(delay_seconds)
        except CubApiError as exc:
            stats.failed += 1
            if result is not None:
                result.errors.append(f"timeline {timecode_hash}: {exc}")

    return stats
