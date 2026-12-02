"""HTTP transport: headers, retries on 429, dry-run, multipart, rate-limit bookkeeping."""

from __future__ import annotations

import json
import time
from typing import Any

import requests

from ..exceptions import CubApiError

DEFAULT_BASE_URL = "https://cub.best/api/"  # mirrors: cub.best, cub.black


class Transport:
    """Credentials + one `_request` primitive; resource methods are mixed in by CubClient."""

    def __init__(
        self,
        token: str | None = None,
        profile: int | str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        session: requests.Session | None = None,
        timeout: float = 30.0,
        bearer: bool = False,
        retries: int = 2,
    ):
        self.bearer = bearer  # send `Authorization: Bearer` (OAuth) instead of `token`
        self.retries = retries  # extra attempts on HTTP 429
        self.dry_run = False  # return the prepared request instead of sending it
        self.rate_remaining: int | None = None
        self.token = token
        self.profile = str(profile) if profile is not None else None
        self.base_url = base_url if base_url.endswith("/") else base_url + "/"
        self.session = session or requests.Session()
        self.timeout = timeout

    def set_credentials(self, token: str, profile: int | str | None = None) -> None:
        self.token = token
        if profile is not None:
            self.profile = str(profile)

    def _headers(self, *, require_token: bool) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if require_token:
            if not self.token:
                raise CubApiError("Authentication required: set token or call device_add() first")
        if self.token:
            if self.bearer:
                headers["Authorization"] = f"Bearer {self.token}"
            else:
                headers["token"] = self.token
        if self.profile:
            headers["profile"] = self.profile
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
        require_token: bool = True,
        raise_on_error: bool = True,
        files: dict[str, str] | None = None,
    ) -> Any:
        url = self.base_url + path.lstrip("/")
        filtered_query = {k: v for k, v in (query or {}).items() if v is not None}
        headers = self._headers(require_token=require_token)
        kwargs: dict[str, Any] = {
            "method": method.upper(),
            "url": url,
            "headers": headers,
            "params": filtered_query or None,
            "timeout": self.timeout,
        }
        if files:  # multipart: file paths + remaining body as form fields
            headers.pop("Content-Type")
            kwargs["data"] = {k: v for k, v in (body or {}).items() if v is not None}
        else:
            kwargs["json"] = body if method.upper() == "POST" else None
        if self.dry_run:
            masked = {k: ("***" if k.lower() in ("token", "authorization") else v) for k, v in headers.items()}
            return {"method": kwargs["method"], "url": url, "params": kwargs["params"], "headers": masked,
                    "body": body, "files": files}
        handles = {k: open(v, "rb") for k, v in (files or {}).items()}
        try:
            if handles:
                kwargs["files"] = handles
            for attempt in range(self.retries + 1):
                response = self.session.request(**kwargs)
                if response.status_code != 429 or attempt == self.retries:
                    break
                for fh in handles.values():
                    fh.seek(0)
                time.sleep(min(float(response.headers.get("Retry-After", 1)), 30))
        finally:
            for fh in handles.values():
                fh.close()
        remaining = response.headers.get("X-RateLimit-Remaining") if isinstance(response.headers, dict) else None
        self.rate_remaining = int(remaining) if remaining and str(remaining).isdigit() else None
        try:
            payload = response.json()
        except ValueError as exc:
            raise CubApiError(
                f"Non-JSON response ({response.status_code})",
                status_code=response.status_code,
            ) from exc

        if raise_on_error and (not response.ok or payload.get("error")):
            message = payload.get("text") or payload.get("message") or str(payload)
            if response.status_code == 429:
                message += f" (rate limited, retry after {response.headers.get('Retry-After', '?')}s)"
            raise CubApiError(
                message,
                status_code=response.status_code,
                payload=payload if isinstance(payload, dict) else {"raw": payload},
            )
        return payload

    @staticmethod
    def _card_data(data: dict[str, Any] | str) -> str:
        if isinstance(data, str):
            return data
        return json.dumps(data, ensure_ascii=False)
