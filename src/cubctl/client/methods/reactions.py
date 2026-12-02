"""Reactions endpoints."""

from __future__ import annotations

from typing import Any


class ReactionsMixin:
    def reactions_add(self, card_id: str, type: str) -> dict[str, Any]:
        """Add reaction to a card. id format: movie_123 | tv_456. type: fire | nice | think | bore | shit."""
        return self._request(
            "GET",
            f"reactions/add/{card_id}/{type}",
            require_token=False,
        )

    def reactions_get(self, card_id: str) -> dict[str, Any]:
        """Get reactions for a card. id format: movie_123 | tv_456."""
        return self._request("GET", f"reactions/get/{card_id}", require_token=False)
