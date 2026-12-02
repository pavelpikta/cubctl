"""Spec-driven client/CLI tests (no network)."""

from __future__ import annotations

import json

import pytest

from cubctl.exceptions import CubApiError


class TestSpecCall:
    def _client(self):
        from unittest.mock import MagicMock

        from cubctl import CubClient

        session = MagicMock()
        session.request.return_value.json.return_value = {"ok": 1}
        session.request.return_value.ok = True
        return CubClient("t", 1, session=session), session

    def test_spec_unique(self):
        from cubctl.spec import load_spec

        spec = load_spec()
        assert len(spec) >= 173
        assert len({(e["category"], e["name"]) for e in spec.values()}) == len(spec)

    def test_path_param_and_get(self):
        c, s = self._client()
        c.call("shots/card/{card_id}/{card_type}", {"card_id": 550, "card_type": "movie", "page": 2})
        kw = s.request.call_args.kwargs
        assert kw["url"].endswith("shots/card/550/movie") and kw["params"] == {"page": 2}

    def test_missing_path_param(self):
        c, _ = self._client()
        with pytest.raises(CubApiError, match="card_id"):
            c.call("shots/card/{card_id}/{card_type}", {"card_type": "movie"})

    def test_unknown_endpoint(self):
        c, _ = self._client()
        with pytest.raises(CubApiError, match="Unknown"):
            c.call("nope/x")


class TestSpecCommands:
    DUMMY = {"integer": "1", "number": "1.5", "array": "[1]", "file": "/tmp/f", "string": "x"}

    def test_every_endpoint_dry_run_matches_spec(self, capsys):
        import re

        from cubctl.cli import build_parser, main
        from cubctl.spec import load_spec
        from cubctl.cli.spec_commands import _category_actions

        top = _category_actions(build_parser())
        generated = {p.get_default("spec_url") for c in top.choices.values()
                     for a in c._actions if isinstance(a, type(top)) for p in a.choices.values()}
        assert len(generated) > 120
        for ep in load_spec().values():
            if ep["url"] not in generated:
                continue  # hand-written command with its own flags
            req = [p for p in ep.get("params", []) + ep.get("query", [])
                   if "*r" in p["descr"] or f"{{{p['name']}}}" in ep["url"]]
            argv = [ep["category"].replace("_", "-"), ep["name"], "--dry-run", "--token", "t"]
            for p in req:
                argv += [f"--{p['name'].replace('_', '-')}" if p["name"] not in ("token", "profile") else f"--body-{p['name']}",
                         self.DUMMY[p["type"]]]
            assert main(argv) == 0, argv
            out = json.loads(capsys.readouterr().out)
            path = re.sub(r"\{(\w+)\}", lambda m, req=req: next(self.DUMMY[p["type"]] for p in req if p["name"] == m.group(1)), ep["url"])
            assert out["method"] == ep["method"] and out["url"].endswith("/api/" + path), ep["url"]

    def test_destructive_needs_yes(self, capsys):
        from cubctl.cli import main

        assert main(["bookmarks", "clear", "--type", "book", "--token", "t"]) == 1
        assert "confirmation" in capsys.readouterr().err

    def test_retry_on_429(self, monkeypatch):
        from unittest.mock import MagicMock

        from cubctl import CubClient

        monkeypatch.setattr("time.sleep", lambda s: None)
        busy, ok = MagicMock(status_code=429, headers={"Retry-After": "1"}), MagicMock(status_code=200, headers={})
        ok.ok = True
        ok.json.return_value = {"x": 1}
        session = MagicMock()
        session.request.side_effect = [busy, ok]
        assert CubClient("t", session=session).call("time/now") == {"x": 1}
        assert session.request.call_count == 2

    def test_select_and_render(self, capsys):
        from cubctl.cli.output import render, select

        data = {"results": [{"id": 1, "t": "a"}, {"id": 2, "t": "b"}]}
        assert select(data, "results[1].t") == "b" and select(data, "nope.x") is None
        render(data, "table")
        assert capsys.readouterr().out.split()[:2] == ["id", "t"]

    def test_completion_and_spec_parse(self):
        from cubctl.cli import build_parser
        from cubctl.cli.output import completion_script
        from cubctl.spec import parse_docs

        assert '"friends ")' in completion_script(build_parser(), "bash")
        data, ver = parse_docs('x style.css?v=9.9 let data = [{"url": "a"}]; let guides = []')
        assert data == [{"url": "a"}] and ver == "9.9"
        with pytest.raises(CubApiError):
            parse_docs("<html>")


def test_commands_reference_is_current():
    from pathlib import Path

    from cubctl.cli.docgen import render

    doc = Path(__file__).resolve().parents[1] / "docs" / "commands.md"
    assert doc.read_text(encoding="utf-8") == render(), "run: python scripts/gen_commands_doc.py"
