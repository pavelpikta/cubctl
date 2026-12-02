#!/usr/bin/env python3
"""Regenerate docs/commands.md (use --check in CI to fail when it is stale)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cubctl.cli.docgen import render

TARGET = Path(__file__).resolve().parents[1] / "docs" / "commands.md"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 if docs/commands.md is out of date")
    args = parser.parse_args()
    text = render()
    if args.check:
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != text:
            print("docs/commands.md is stale: run python scripts/gen_commands_doc.py", file=sys.stderr)
            return 1
        return 0
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
