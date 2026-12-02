"""Notice endpoints."""

from __future__ import annotations

from typing import Any


class NoticeMixin:
    def notice_all(self, *, with_: str | None = None) -> dict[str, Any]:
        """Get user notices."""
        return self._request("GET", "notice/all", query={"with": with_})

    def notice_clear(self) -> dict[str, Any]:
        """Mark all notices as read."""
        return self._request("GET", "notice/clear")
