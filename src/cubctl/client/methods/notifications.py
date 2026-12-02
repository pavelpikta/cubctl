"""Notifications endpoints."""

from __future__ import annotations

from typing import Any


class NotificationsMixin:
    def notifications_all(self) -> dict[str, Any]:
        """List cards subscribed for translation release notifications."""
        return self._request("GET", "notifications/all")

    def notifications_add(
        self,
        data: dict[str, Any] | str,
        voice: str,
        *,
        season: int = 1,
        episode: int = 1,
    ) -> dict[str, Any]:
        """Subscribe to translation release notifications."""
        return self._request(
            "POST",
            "notifications/add",
            body={
                "data": self._card_data(data),
                "voice": voice,
                "season": season,
                "episode": episode,
            },
        )

    def notifications_remove(self, id: int) -> dict[str, Any]:
        """Remove a translation notification subscription."""
        return self._request("POST", "notifications/remove", body={"id": id})

    def notifications_status(self, id: int, status: int) -> dict[str, Any]:
        """Enable (1) or disable (0) a notification."""
        return self._request("POST", "notifications/status", body={"id": id, "status": status})
