"""Card endpoints."""

from __future__ import annotations

from typing import Any


class CardMixin:
    def card_season(self, id: int, original_name: str, season: int) -> dict[str, Any]:
        """Get episode list for a TV season."""
        return self._request(
            "POST",
            "card/season",
            body={"id": id, "original_name": original_name, "season": season},
        )

    def card_subscribed(self, id: int) -> dict[str, Any]:
        """Check if subscribed to translation notifications for a card."""
        return self._request("POST", "card/subscribed", body={"id": id})

    def card_translations(self, id: int, season: int) -> dict[str, Any]:
        """Get available translations for a TV series season."""
        return self._request("POST", "card/translations", body={"id": id, "season": season})

    def card_unsubscribe(self, id: int) -> dict[str, Any]:
        """Unsubscribe from translation notifications."""
        return self._request("POST", "card/unsubscribe", body={"id": id})
