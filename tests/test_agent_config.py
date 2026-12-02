"""Guards for AI-tool configuration: shared rules file, symlinks, skill/agent frontmatter."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = sorted((ROOT / ".agents" / "skills").glob("*/SKILL.md")) + sorted((ROOT / ".agents" / "agents").glob("*.md"))


def test_claude_md_imports_agents_md():
    assert (ROOT / "AGENTS.md").is_file()
    assert (ROOT / "CLAUDE.md").read_text(encoding="utf-8").startswith("@AGENTS.md")


@pytest.mark.parametrize("link", ["skills", "agents"])
def test_claude_symlinks_resolve(link):
    path = ROOT / ".claude" / link
    assert path.resolve() == ROOT / ".agents" / link


def test_claude_settings_is_valid_json():
    data = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "Read(**/accounts.env)" in data["permissions"]["deny"]


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.parent.name if p.name == "SKILL.md" else p.stem)
def test_frontmatter_has_name_and_description(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    assert match, f"{path} has no frontmatter"
    keys = {line.split(":", 1)[0] for line in match.group(1).splitlines() if ":" in line}
    assert {"name", "description"} <= keys


def test_agents_md_commands_exist():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "scripts/gen_commands_doc.py" in text and (ROOT / "scripts" / "gen_commands_doc.py").is_file()
    assert (ROOT / "tests" / "test_golden_help.py").is_file()
