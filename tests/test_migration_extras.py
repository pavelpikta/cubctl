"""Extra migration sections (history, collections, person, plugins, iptv)."""

from __future__ import annotations

import json

import pytest

from cubctl.migration import load_export


class FakeCub:
    """Records spec calls; `state` maps url -> response for reads."""

    profile = None

    def __init__(self, state):
        self.state, self.calls = state, []

    def call(self, url, params=None, **_):
        self.calls.append((url, params))
        if url == "collections/save":
            return {"saved": True}
        return self.state.get(url, {"secuses": True})


class TestExtras:
    def test_export_all_sections(self):
        from cubctl.migration import fetch_extras

        c = FakeCub({
            "history/list": {"history": [{"card_id": "tv_1"}], "total_pages": 1},
            "plugins/all": {"plugins": [{"url": "u"}]},
        })
        out = fetch_extras(c, ["history", "plugins", "iptv"])
        assert out == {"history": [{"card_id": "tv_1"}], "plugins": [{"url": "u"}], "iptv": []}

    def test_import_skips_existing_and_restores_status(self):
        from cubctl.migration import import_extras

        c = FakeCub({
            "history/list": {"history": [{"card_id": "tv_1", "season": 1, "episode": 2, "watched_at": 10}]},
            "plugins/all": {"plugins": [{"url": "have"}]},
            "plugins/create": {"plugin": {"id": 7}},
        })
        payload = {
            "history": [
                {"card_id": "tv_1", "season": 1, "episode": 2, "watched_at": 10},
                {"card_id": "movie_5", "watched_at": 20},
                {"card_id": None},
            ],
            "plugins": [{"url": "have"}, {"url": "new", "name": "N", "status": 0}],
            "collections": [{"id": 3}],
        }
        stats = import_extras(c, 5, payload, ["history", "plugins", "collections"])
        assert c.profile == "5"
        assert stats["history"].to_dict() == {"exported": 3, "imported": 1, "skipped": 2, "failed": 0}
        assert stats["plugins"].imported == 1 and stats["collections"].imported == 1
        assert ("history/add", {"card_id": "movie_5", "watched_at": 20}) in c.calls
        assert ("plugins/status", {"id": 7, "status": 0}) in c.calls

    def test_dry_run_sends_nothing_and_unknown_section(self):
        from cubctl.migration import import_extras

        c = FakeCub({})
        stats = import_extras(c, 1, {"iptv": [{"url": "x"}]}, ["iptv"], dry_run=True)
        assert stats["iptv"].imported == 1 and not any(u.endswith("create") for u, _ in c.calls)
        with pytest.raises(ValueError):
            import_extras(c, 1, {}, ["nope"])

    def test_v2_export_still_loads(self, tmp_path):
        p = tmp_path / "b.json"
        p.write_text(json.dumps({"version": 2, "bookmarks": {}}))
        assert load_export(str(p))["version"] == 2
