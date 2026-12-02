"""Timeline endpoints."""

from __future__ import annotations

from typing import Any


class TimelineMixin:
    def timeline_all(self, *, full: int | None = None) -> dict[str, Any]:
        """Get playback timecodes for current profile (Premium). full=1 removes 50-item limit."""
        return self._request("GET", "timeline/all", query={"full": full})

    def timeline_changelog(self, since: int) -> dict[str, Any]:
        """Get timecodes changed after timestamp ms (Premium sync)."""
        return self._request("GET", "timeline/changelog", query={"since": since})

    def timeline_dump(self) -> dict[str, Any]:
        """Export all profile timecodes with version (Premium backup)."""
        return self._request("GET", "timeline/dump")

    def timeline_update(
        self,
        hash: str,
        time: int,
        duration: int,
        percent: int,
        profile: int,
        *,
        card: int | None = None,
        season: int | None = None,
        episode: int | None = None,
    ) -> dict[str, Any]:
        """Save or update a playback timecode (Premium)."""
        body = {"hash": hash, "time": time, "duration": duration, "percent": percent, "profile": profile}
        body.update({k: v for k, v in (("card", card), ("season", season), ("episode", episode)) if v is not None})
        return self._request(
            "POST",
            "timeline/update",
            body=body,
        )
