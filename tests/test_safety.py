"""Confirmation prompts, secret input and error hints."""

from __future__ import annotations

import io
from unittest.mock import MagicMock

import pytest

from cubctl import CubClient
from cubctl.cli import main
from cubctl.cli.context import read_secret
from cubctl.exceptions import CubApiError
from cubctl.spec import error_hint, find_endpoint, is_premium


@pytest.mark.parametrize(
    "argv",
    [
        ["bookmarks", "remove", "--id", "1"],
        ["card", "unsubscribe", "--id", "1"],
        ["collections", "remove", "--id", "1"],
        ["collections", "remove-card", "--id", "1", "--card-id", "2", "--card-type", "tv"],
        ["notice", "clear"],
        ["notifications", "remove", "--id", "1"],
        ["profiles", "remove", "--id", "1"],
    ],
)
def test_hand_written_destructive_commands_ask(argv, capsys):
    assert main([*argv, "--token", "t"]) == 1  # no TTY in tests -> aborted before any request
    assert "needs confirmation" in capsys.readouterr().err


def test_all_profiles_destructive_requires_yes(capsys):
    assert main(["bookmarks", "remove", "--id", "1", "--token", "t", "--all-profiles"]) == 1
    assert "--all-profiles with a destructive command needs --yes" in capsys.readouterr().err


def test_read_secret(monkeypatch):
    assert read_secret("plain") == "plain"
    monkeypatch.setattr("sys.stdin", io.StringIO("s3cret\n"))
    assert read_secret("-") == "s3cret"


class TestErrorHints:
    def test_spec_code_and_templated_path(self):
        assert error_hint("history/add", 300).startswith("300")
        assert "Нет премиум" in error_hint("bookmarks/add", 555)
        assert error_hint("ai/generate/facts/550/movie", 346).startswith("346")  # templated url matched

    def test_common_codes_and_unknown(self):
        assert "log in again" in error_hint("bookmarks/all", 700)
        assert error_hint("bookmarks/all", 12345) is None

    def test_client_attaches_hint(self):
        resp = MagicMock(status_code=200, headers={})
        resp.ok = True
        resp.json.return_value = {"error": True, "code": 555, "text": "no premium"}
        session = MagicMock()
        session.request.return_value = resp
        with pytest.raises(CubApiError) as exc:
            CubClient("t", session=session).call("bookmarks/add", {"data": "{}", "type": "book"})
        assert "премиум" in exc.value.hint


def test_premium_flag():
    assert is_premium(find_endpoint("history", "list"))
    assert not is_premium(find_endpoint("time", "now"))
