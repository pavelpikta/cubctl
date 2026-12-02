"""Users endpoints."""

from __future__ import annotations

from typing import Any


class UsersMixin:
    def users_find(self, email: str) -> dict[str, Any]:
        """Find a user by email."""
        return self._request("GET", "users/find", query={"email": email}, require_token=False)

    def users_get(self) -> dict[str, Any]:
        """Get authenticated user info."""
        return self._request("GET", "users/get")

    def users_give(self, to: int, days: int, password: str) -> dict[str, Any]:
        """Gift CUB Premium days to another user (min 5 days)."""
        return self._request("POST", "users/give", body={"to": to, "days": days, "password": password})
