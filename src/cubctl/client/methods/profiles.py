"""Profiles endpoints."""

from __future__ import annotations

from typing import Any


class ProfilesMixin:
    def profiles_all(self) -> dict[str, Any]:
        """List user profiles."""
        return self._request("GET", "profiles/all")

    def profiles_change(self, id: int, name: str) -> dict[str, Any]:
        """Rename a profile."""
        return self._request("POST", "profiles/change", body={"id": id, "name": name})

    def profiles_create(self, name: str) -> dict[str, Any]:
        """Create a new profile."""
        return self._request("POST", "profiles/create", body={"name": name})

    def profiles_remove(self, id: int) -> dict[str, Any]:
        """Delete a profile and its bookmarks."""
        return self._request("POST", "profiles/remove", body={"id": id})
