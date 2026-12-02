"""Named accounts: legacy config migration, accounts CLI, profile handling."""

from __future__ import annotations

import argparse
import json
import os
import stat

import pytest

from cubctl import config
from cubctl.auth import DeviceCredentials
from cubctl.cli import main
from cubctl.cli.context import resolve_credentials
from cubctl.cli.runner import run_client_command


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    for var in ("CUB_ACCOUNT", "CUB_TOKEN", "CUB_PROFILE"):
        monkeypatch.delenv(var, raising=False)
    return config.CONFIG_FILE


@pytest.fixture
def fake_login(monkeypatch):
    def login(client, code, **_):
        return DeviceCredentials(token=f"tok-{code}", profile_id=str(code)[-3:], email=f"{code}@x.test")

    monkeypatch.setattr("cubctl.cli.commands.accounts.login_device", login)


class TestLegacyMigration:
    def test_v1_config_is_upgraded_with_backup(self, cfg):
        legacy = {"account_src": {"token": "a", "profile": "1"}, "account_target": {"token": "b", "profile": "2"},
                  "default_account": "src"}
        cfg.write_text(json.dumps(legacy))
        loaded = config.load_config()
        assert set(loaded["accounts"]) == {"src", "target"} and loaded["version"] == 2
        assert "account_src" not in json.loads(cfg.read_text())
        assert json.loads(cfg.with_name("config.json.bak").read_text()) == legacy
        assert config.get_account("target")["token"] == "b"
        if os.name != "nt":
            assert stat.S_IMODE(cfg.with_name("config.json.bak").stat().st_mode) == 0o600


class TestAccountsCli:
    def test_add_use_rename_remove(self, cfg, fake_login, capsys):
        assert main(["accounts", "add", "home", "111111"]) == 0
        assert main(["accounts", "add", "work", "222222"]) == 0
        capsys.readouterr()
        assert config.default_account_slot() == "home"  # first account becomes default
        assert main(["accounts", "use", "work"]) == 0
        assert config.default_account_slot() == "work"
        assert main(["accounts", "rename", "work", "office"]) == 0
        assert config.default_account_slot() == "office"
        assert set(config.list_accounts()) == {"home", "office"}
        assert main(["accounts", "remove", "office"]) == 1  # no TTY, no --yes
        assert main(["accounts", "remove", "office", "--yes"]) == 0
        assert set(config.list_accounts()) == {"home"}
        assert config.default_account_slot() == "home"

    def test_unknown_account_lists_configured(self, cfg, fake_login, capsys):
        main(["accounts", "add", "home", "111111"])
        capsys.readouterr()
        assert main(["time", "now", "--account", "nope", "--dry-run"]) == 1
        err = capsys.readouterr().err
        assert "'nope' not configured" in err and "home" in err

    def test_device_add_save_as(self, cfg, monkeypatch, capsys):
        monkeypatch.setattr("cubctl.client.methods.device.DeviceMixin.device_add",
                            lambda self, code: {"token": "T", "profile": {"id": 5}, "email": "e@x.test"})
        assert main(["device", "add", "123456", "--save", "--as", "third"]) == 0
        assert config.get_account("third")["token"] == "T"

    def test_env_code_used_for_add(self, cfg, fake_login, monkeypatch):
        monkeypatch.setenv("CUB_CODE_FAMILY", "333444")
        assert main(["accounts", "add", "family"]) == 0
        assert config.get_account("family")["token"] == "tok-333444"


class TestCredentials:
    def _args(self, **kw):
        return argparse.Namespace(**{"account": None, "token": None, "profile": None, **kw})

    def test_profile_label_needs_saved_account(self, cfg):
        with pytest.raises(ValueError, match="--account NAME"):
            resolve_credentials(self._args(token="t", profile="Pavel"))
        assert resolve_credentials(self._args(token="t", profile="42")) == ("t", "42")

    def test_token_from_stdin(self, cfg, monkeypatch):
        import io

        monkeypatch.setattr("sys.stdin", io.StringIO("secret\n"))
        assert resolve_credentials(self._args(token="-")) == ("secret", None)

    def test_named_account_with_label(self, cfg, fake_login):
        main(["accounts", "add", "home", "111111"])
        config.save_profile_alias("home", label="Kids", profile_id="999")
        assert resolve_credentials(self._args(account="home", profile="kids")) == ("tok-111111", "999")


class FakeClient:
    profile = "1"

    def profiles_all(self):
        return {"profiles": [{"id": 7}, {"id": 8}]}


def test_all_profiles_runs_per_profile(monkeypatch, capsys):
    monkeypatch.setattr("cubctl.cli.runner.client_from_args", lambda args, require_auth=False: FakeClient())
    args = argparse.Namespace(all_profiles=True)
    run_client_command(lambda c: {"seen": c.profile}, args)
    assert json.loads(capsys.readouterr().out) == {"7": {"seen": "7"}, "8": {"seen": "8"}}


def test_migrate_endpoints_between_custom_accounts(cfg, fake_login):
    from cubctl.cli.commands.migrate import _resolve_migration_endpoints

    main(["accounts", "add", "home", "111111"])
    main(["accounts", "add", "office", "222222"])
    args = argparse.Namespace(from_account="home", to_account="office", from_profile="10", to_profile="20",
                              from_token=None, to_token=None, token=None, cross_account=False)
    assert _resolve_migration_endpoints(args) == ("tok-111111", "10", "tok-222222", "20", True)
