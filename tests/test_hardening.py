"""Config file permissions and transport error handling."""

from __future__ import annotations

import os
import stat
from unittest.mock import MagicMock

import pytest
import requests

from cubctl import CubClient, config
from cubctl.exceptions import CubApiError


def _resp(status=200, payload=None, headers=None, text=""):
    r = MagicMock(status_code=status, headers=headers or {}, text=text)
    r.ok = status < 400
    r.json.return_value = payload if payload is not None else {"ok": 1}
    return r


@pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
class TestConfigPermissions:
    def test_save_is_owner_only(self, tmp_path, monkeypatch):
        monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "sub" / "config.json")
        config.save_account("src", token="SECRET", profile="1")
        assert stat.S_IMODE(config.CONFIG_FILE.stat().st_mode) == 0o600
        assert stat.S_IMODE(config.CONFIG_FILE.parent.stat().st_mode) == 0o700
        assert not list(config.CONFIG_FILE.parent.glob("*.tmp"))

    def test_load_tightens_loose_file(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
        config.CONFIG_FILE.write_text("{}")
        config.CONFIG_FILE.chmod(0o644)
        config.load_config()
        assert stat.S_IMODE(config.CONFIG_FILE.stat().st_mode) == 0o600
        assert "permissions set to 600" in capsys.readouterr().err


class TestTransportErrors:
    def _client(self, *effects, retries=2):
        session = MagicMock()
        session.request.side_effect = list(effects)
        return CubClient("t", session=session, retries=retries), session

    def test_network_error_is_cub_error(self, monkeypatch):
        monkeypatch.setattr("time.sleep", lambda s: None)
        c, s = self._client(*[requests.ConnectionError("boom")] * 3)
        with pytest.raises(CubApiError, match=r"Network error: connection failed \(cub.best\)"):
            c.call("time/now")
        assert s.request.call_count == 3  # GET retried

    def test_post_not_retried_on_network_error(self):
        c, s = self._client(requests.Timeout("slow"))
        with pytest.raises(CubApiError, match="timed out"):
            c.call("profiles/create", {"name": "x"})
        assert s.request.call_count == 1

    def test_get_retries_5xx_then_succeeds(self, monkeypatch):
        monkeypatch.setattr("time.sleep", lambda s: None)
        c, s = self._client(_resp(503), _resp(200, {"x": 1}))
        assert c.call("time/now") == {"x": 1}

    def test_non_json_message_has_path_and_snippet(self):
        bad = _resp(404, text="<html>  Not   found </html>")
        bad.json.side_effect = ValueError
        c, _ = self._client(bad)
        with pytest.raises(CubApiError, match=r"\(404\) from /time/now: <html> Not found </html>"):
            c.call("time/now")

    def test_json_array_payload_is_returned(self):
        c, _ = self._client(_resp(200, [1, 2]))
        assert c.call("time/now") == [1, 2]
