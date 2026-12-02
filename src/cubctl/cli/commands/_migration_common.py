"""Include-flag parsing and progress reporting shared by migrate/backup."""

from __future__ import annotations

import argparse

from ...migration import EXTRA_SECTIONS
from ..context import (
    ProgressReporter,
    make_progress_callback,
)


def migration_include(args: argparse.Namespace) -> tuple[bool, bool, bool]:
    parts = {part.strip() for part in (args.include or "bookmarks,timeline").split(",") if part.strip()}
    return (
        "bookmarks" in parts,
        "timeline" in parts,
        "notifications" in parts,
    )


def extras(args: argparse.Namespace) -> list[str]:
    parts = [p.strip() for p in (getattr(args, "include", None) or "").split(",")]
    return [p for p in parts if p in EXTRA_SECTIONS]


def migration_progress(args: argparse.Namespace):
    reporter = ProgressReporter(enabled=getattr(args, "progress", False), quiet=getattr(args, "quiet", False))
    return reporter, make_progress_callback(reporter)
