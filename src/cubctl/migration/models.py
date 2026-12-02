"""Constants, result types and shared aliases."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from ..client import CubClient

BOOKMARK_TYPES_LEGACY = ("book", "history", "like", "wath")
BOOKMARK_TYPES = (
    "book",
    "history",
    "like",
    "wath",
    "viewed",
    "scheduled",
    "look",
    "thrown",
    "continued",
)
MIGRATION_VERSION = 3
# history is per profile; the rest is account-wide (restored only if missing on the target)
EXTRA_SECTIONS = ("history", "collections", "person", "plugins", "iptv")
MergeMode = Literal["skip", "overwrite"]
ProgressCallback = Callable[[str], None]


@dataclass
class SectionStats:
    exported: int = 0
    imported: int = 0
    skipped: int = 0
    failed: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "exported": self.exported,
            "imported": self.imported,
            "skipped": self.skipped,
            "failed": self.failed,
        }


@dataclass
class MigrationResult:
    source_profile: str
    target_profile: str
    dry_run: bool
    cross_account: bool = False
    bookmarks: dict[str, SectionStats] = field(default_factory=dict)
    timeline: SectionStats = field(default_factory=SectionStats)
    notifications: SectionStats = field(default_factory=SectionStats)
    extras: dict[str, SectionStats] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        extras = {"extras": {k: v.to_dict() for k, v in self.extras.items()}} if self.extras else {}
        return {
            **extras,
            "source_profile": self.source_profile,
            "target_profile": self.target_profile,
            "dry_run": self.dry_run,
            "cross_account": self.cross_account,
            "bookmarks": {k: v.to_dict() for k, v in self.bookmarks.items()},
            "timeline": self.timeline.to_dict(),
            "notifications": self.notifications.to_dict(),
            "errors": self.errors,
        }


@dataclass
class MigrationClients:
    """Source and target API clients for a migration."""

    source: CubClient
    target: CubClient
    cross_account: bool
