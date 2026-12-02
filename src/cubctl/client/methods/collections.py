"""Collections endpoints."""

from __future__ import annotations

from typing import Any


class CollectionsMixin:
    def collections_list(
        self,
        *,
        page: int | None = None,
        cid: int | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """List public collections or a user's collections."""
        return self._request(
            "GET",
            "collections/list",
            query={"page": page, "cid": cid, "category": category},
            require_token=bool(cid),
        )

    def collections_roll(self, *, cid: int | None = None) -> dict[str, Any]:
        """Return 20 latest public collections, or all user collections when cid matches token."""
        return self._request(
            "GET",
            "collections/roll",
            query={"cid": cid},
            require_token=bool(cid),
        )

    def collections_top_collectors(self) -> dict[str, Any]:
        """Top 10 users by public collection count and likes."""
        return self._request("GET", "collections/top-collectors", require_token=False)

    def collections_view(self, id: int, *, page: int | None = None) -> dict[str, Any]:
        """View cards in a collection."""
        return self._request(
            "GET",
            f"collections/view/{id}",
            query={"page": page},
            require_token=False,
        )

    def collections_add(self, id: int, card_id: int, card_type: str) -> dict[str, Any]:
        """Add a card to a collection. card_type: movie | tv."""
        return self._request(
            "POST",
            "collections/add",
            body={"id": id, "card_id": card_id, "card_type": card_type},
        )

    def collections_background(self, id: int, backdrop_path: str) -> dict[str, Any]:
        """Set collection backdrop image."""
        return self._request(
            "POST",
            "collections/background",
            body={"id": id, "backdrop_path": backdrop_path},
        )

    def collections_change(self, id: int, title: str, public: int) -> dict[str, Any]:
        """Change collection title and public flag (0 private, 1 public)."""
        return self._request(
            "POST",
            "collections/change",
            body={"id": id, "title": title, "public": public},
        )

    def collections_create(self, name: str) -> dict[str, Any]:
        """Create a new user collection."""
        return self._request("POST", "collections/create", body={"name": name})

    def collections_liked(self, id: int, dir: int) -> dict[str, Any]:
        """Like (1) or unlike (-1) a collection."""
        return self._request(
            "POST",
            "collections/liked",
            body={"id": id, "dir": dir},
            require_token=False,
        )

    def collections_remove_card(self, id: int, card_id: int, card_type: str) -> dict[str, Any]:
        """Remove a card from a collection."""
        return self._request(
            "POST",
            "collections/remove-card",
            body={"id": id, "card_id": card_id, "card_type": card_type},
        )

    def collections_remove(self, id: int) -> dict[str, Any]:
        """Delete a collection and all its cards."""
        return self._request("POST", "collections/remove", body={"id": id})
