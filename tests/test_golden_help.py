"""Golden `--help` snapshots for hand-written commands: refactors must not change the CLI surface.

Regenerate intentionally with: CUBCTL_UPDATE_GOLDEN=1 pytest tests/test_golden_help.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pytest

import cubctl
from cubctl.cli import build_parser

GOLDEN = Path(__file__).parent / "golden" / "help.json"


def _walk(parser: argparse.ArgumentParser, prefix: str, out: dict[str, str]) -> None:
    if parser.get_default("spec_url"):
        return  # generated from the spec, covered by the endpoint contract test
    parser.formatter_class = argparse.HelpFormatter
    os.environ["COLUMNS"] = "100"
    out[prefix or "cubctl"] = parser.format_help()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, child in action.choices.items():
                _walk(child, f"{prefix} {name}".strip(), out)


def _snapshot() -> dict[str, str]:
    out: dict[str, str] = {}
    _walk(build_parser(), "", out)
    # top-level lists generated categories too; keep only what is hand-written
    return out


def test_help_matches_golden():
    snap = _snapshot()
    py = f"{sys.version_info.major}.{sys.version_info.minor}"
    if os.environ.get("CUBCTL_UPDATE_GOLDEN"):
        GOLDEN.write_text(json.dumps({"python": py, "help": snap}, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    stored = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if stored["python"] != py:  # argparse help wording differs between Python versions
        pytest.skip(f"golden recorded on Python {stored['python']}")
    golden = stored["help"]
    assert sorted(snap) == sorted(golden)
    for key in golden:
        assert snap[key] == golden[key], f"help drifted for: {key}"


def test_public_surface():
    assert set(cubctl.__all__) >= {"CubClient", "CubApiError", "DEFAULT_BASE_URL", "migrate_profile", "restore_profile",
                                   "backup_profile", "export_profile", "login_device", "tv_timecode_hash"}
    from cubctl.migration import (  # noqa: F401
        MIGRATION_VERSION, SectionStats, fetch_all_bookmarks, import_bookmarks, import_extras, import_timeline,
        load_export, save_export, _bookmark_key, _decode_card_data,
    )
