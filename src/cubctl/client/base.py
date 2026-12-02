"""CubClient: transport + generic spec-driven `call()` + hand-written resource methods."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from ..exceptions import CubApiError
from ..spec import load_spec
from .methods import (
    BookmarksMixin, CardMixin, CollectionsMixin, DeviceMixin, NoticeMixin, NotificationsMixin,
    ProfilesMixin, ReactionsMixin, TimelineMixin, UsersMixin,
)
from .transport import DEFAULT_BASE_URL, Transport


class CubClient(
    BookmarksMixin, CardMixin, CollectionsMixin, DeviceMixin, NoticeMixin, NotificationsMixin,
    ProfilesMixin, ReactionsMixin, TimelineMixin, UsersMixin, Transport,
):
    """Client for the CUB REST API documented at https://cub.best/developer/."""

    def call(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        *,
        files: dict[str, str] | None = None,
    ) -> Any:
        """Call any endpoint in api_spec.json; `{x}` in url is filled from params; files = {param: path}."""
        ep = load_spec().get(url)
        if ep is None:
            raise CubApiError(f"Unknown endpoint: {url}")
        params = dict(params or {})
        missing = [n for n in re.findall(r"\{(\w+)\}", url) if n not in params]
        if missing:
            raise CubApiError(f"Missing path parameter(s) for {url}: {', '.join(missing)}")
        path = re.sub(r"\{(\w+)\}", lambda m: quote(str(params.pop(m.group(1))), safe=""), url)
        if ep["method"] == "GET":
            query, body = params, None
        else:  # POST: spec-declared query params stay in the query string
            names = {q["name"] for q in ep.get("query", [])}
            query = {k: v for k, v in params.items() if k in names}
            body = {k: v for k, v in params.items() if k not in names}
        return self._request(
            ep["method"], path, query=query, body=body, require_token=bool(ep.get("token")), files=files
        )

    @classmethod
    def from_config(cls, **kwargs: Any) -> CubClient:
        """Create a client from ``~/.cub/config.json``, account slots, and environment."""
        import os

        from ..config import default_account_slot, get_account, load_config, resolve_profile_for_account

        token = kwargs.get("token") or os.environ.get("CUB_TOKEN")
        profile = kwargs.get("profile") or os.environ.get("CUB_PROFILE")
        account = kwargs.get("account") or os.environ.get("CUB_ACCOUNT")

        if not token:
            slot = account or default_account_slot()
            if slot:
                try:
                    saved = get_account(slot)
                    token = saved["token"]
                    profile = resolve_profile_for_account(slot, profile)
                except ValueError:
                    pass

        config = load_config()
        return cls(
            token=token,
            profile=profile,
            base_url=kwargs.get("base_url")
            or os.environ.get("CUB_BASE_URL")
            or config.get("base_url")
            or DEFAULT_BASE_URL,
            timeout=kwargs.get("timeout", 30.0),
        )
