"""Migrate/restore orchestration over the section importers."""

from __future__ import annotations

from typing import Any, Iterable

from ..client import CubClient
from .bookmarks import import_bookmarks
from .extras import import_extras
from .models import MergeMode, MigrationResult, ProgressCallback
from .notifications import import_notifications
from .snapshot import export_profile, load_export
from .timeline import import_timeline


def restore_profile(
    client: CubClient,
    profile_id: int | str,
    path: str,
    *,
    dry_run: bool = False,
    merge: MergeMode = "skip",
    include_bookmarks: bool = True,
    include_timeline: bool = True,
    include_notifications: bool = True,
    extras: Iterable[str] = (),
) -> MigrationResult:
    """Restore a profile from a JSON backup file."""
    payload = load_export(path)
    return import_export_file(
        client,
        profile_id,
        payload,
        dry_run=dry_run,
        merge=merge,
        include_bookmarks=include_bookmarks,
        include_timeline=include_timeline,
        include_notifications=include_notifications,
        extras=extras,
    )


def migrate_profile(
    source: CubClient,
    source_profile: int | str,
    target: CubClient,
    target_profile: int | str,
    *,
    include_bookmarks: bool = True,
    include_timeline: bool = True,
    include_notifications: bool = False,
    extras: Iterable[str] = (),
    dry_run: bool = False,
    merge: MergeMode = "skip",
    delay_seconds: float = 0.0,
    cross_account: bool | None = None,
    on_progress: ProgressCallback | None = None,
) -> MigrationResult:
    """
    Copy profile data from source to target.

    Supports:
    - same account, different profiles (one token, different profile ids)
    - different accounts (two tokens and different profile ids)
    """
    if cross_account is None:
        cross_account = bool(source.token and target.token and source.token != target.token)

    result = MigrationResult(
        source_profile=str(source_profile),
        target_profile=str(target_profile),
        dry_run=dry_run,
        cross_account=cross_account,
    )

    payload = export_profile(
        source,
        source_profile,
        include_notifications=include_notifications,
        extras=extras,
    )

    if include_bookmarks:
        result.bookmarks = import_bookmarks(
            target,
            target_profile,
            payload["bookmarks"],
            dry_run=dry_run,
            merge=merge,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    if include_timeline:
        result.timeline = import_timeline(
            target,
            target_profile,
            payload["timeline"],
            dry_run=dry_run,
            merge=merge,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    if include_notifications and payload.get("notifications") is not None:
        result.notifications = import_notifications(
            target,
            payload["notifications"],
            dry_run=dry_run,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    result.extras = import_extras(
        target, target_profile, payload, extras, dry_run=dry_run, result=result,
        on_progress=on_progress, delay_seconds=delay_seconds,
    )
    return result


def import_export_file(
    client: CubClient,
    target_profile: int | str,
    payload: dict[str, Any],
    *,
    dry_run: bool = False,
    merge: MergeMode = "skip",
    include_bookmarks: bool = True,
    include_timeline: bool = True,
    include_notifications: bool = True,
    extras: Iterable[str] = (),
    on_progress: ProgressCallback | None = None,
    delay_seconds: float = 0.0,
) -> MigrationResult:
    """Import a previously exported JSON snapshot into a profile."""
    result = MigrationResult(
        source_profile=str(payload.get("source_profile", "?")),
        target_profile=str(target_profile),
        dry_run=dry_run,
    )

    if include_bookmarks:
        result.bookmarks = import_bookmarks(
            client,
            target_profile,
            payload.get("bookmarks") or {},
            dry_run=dry_run,
            merge=merge,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    if include_timeline:
        result.timeline = import_timeline(
            client,
            target_profile,
            payload.get("timeline") or {},
            dry_run=dry_run,
            merge=merge,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    if include_notifications and payload.get("notifications") is not None:
        result.notifications = import_notifications(
            client,
            payload["notifications"],
            dry_run=dry_run,
            result=result,
            on_progress=on_progress,
            delay_seconds=delay_seconds,
        )

    result.extras = import_extras(
        client, target_profile, payload, extras, dry_run=dry_run, result=result,
        on_progress=on_progress, delay_seconds=delay_seconds,
    )
    return result
