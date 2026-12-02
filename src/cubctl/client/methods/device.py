"""Device endpoints."""

from __future__ import annotations

from typing import Any


class DeviceMixin:
    # ---------------------------------------------------------------- device
    def device_add(self, code: str | int) -> dict[str, Any]:
        """
        Exchange a 6-digit access code from the /add page of your CUB site for an API token.

        On success the full account object is returned (token, profile, email, …)
        and credentials are applied to this client instance.
        """
        from ..auth import normalize_device_code

        normalized = normalize_device_code(code)
        result = self._request(
            "POST",
            "device/add",
            body={"code": normalized},
            require_token=False,
        )
        if not result.get("error"):
            if result.get("token"):
                self.token = result["token"]
            if result.get("profile"):
                profile = result["profile"]
                self.profile = str(profile.get("id") if isinstance(profile, dict) else profile)
        return result

    def login(self, code: str | int, *, save: bool = False):
        """
        Authenticate with a device code and return :class:`~cubctl.auth.DeviceCredentials`.

        Convenience wrapper around :func:`~cubctl.auth.login_device`.
        """
        from ..auth import login_device

        return login_device(self, code, save=save)
