"""Bookmarks endpoints."""

from __future__ import annotations

from typing import Any


class BookmarksMixin:
    def bookmarks_all(self, *, full: int | None = None, type: str | None = None) -> dict[str, Any]:
        """Return user bookmarks. type: book | history | like | wath | viewed | scheduled | …"""
        return self._request("GET", "bookmarks/all", query={"full": full, "type": type})

    def bookmarks_add(
        self,
        data: dict[str, Any] | str,
        type: str,
    ) -> dict[str, Any]:
        """Add a card to bookmarks. type: book | history | like | wath | viewed | scheduled | look | thrown | …"""
        return self._request(
            "POST",
            "bookmarks/add",
            body={"data": self._card_data(data), "type": type},
        )

    def bookmarks_remove(
        self,
        *,
        id: int | None = None,
        list: list[int] | None = None,
    ) -> dict[str, Any]:
        """Remove bookmark(s) by id or list of ids."""
        body: dict[str, Any] = {}
        if id is not None:
            body["id"] = id
        if list is not None:
            body["list"] = list
        return self._request("POST", "bookmarks/remove", body=body)
