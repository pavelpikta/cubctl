"""HTTP transport: headers, retries on 429, dry-run, multipart, rate-limit bookkeeping."""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urlparse

import requests

from ..exceptions import CubApiError
from ..spec import error_hint

DEFAULT_BASE_URL = "https://cub.best/api/"  # alternative mirror: cub.black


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
            response = self._send(kwargs, handles, idempotent=kwargs["method"] == "GET")
        finally:
            for fh in handles.values():
                fh.close()
        remaining = response.headers.get("X-RateLimit-Remaining") if isinstance(response.headers, dict) else None
        self.rate_remaining = int(remaining) if remaining and str(remaining).isdigit() else None
        try:
            payload = response.json()
        except ValueError as exc:
            snippet = " ".join(str(getattr(response, "text", "") or "").split())[:120]
            raise CubApiError(
                f"Non-JSON response ({response.status_code}) from /{path.lstrip('/')}: {snippet}",
                status_code=response.status_code,
            ) from exc

        failed = not response.ok or (isinstance(payload, dict) and payload.get("error"))
        if raise_on_error and failed:
            body_dict = payload if isinstance(payload, dict) else {"raw": payload}
            message = body_dict.get("text") or body_dict.get("message") or str(payload)
            if response.status_code == 429:
                message += f" (rate limited, retry after {response.headers.get('Retry-After', '?')}s)"
            error = CubApiError(message, status_code=response.status_code, payload=body_dict)
            error.hint = error_hint(path, body_dict.get("code"))
            raise error
        return payload

    def _send(self, kwargs: dict[str, Any], handles: dict[str, Any], *, idempotent: bool) -> requests.Response:
        """Send with retries: HTTP 429 always; GET also on connection errors and 502/503/504."""
        for attempt in range(self.retries + 1):
            last = attempt == self.retries
            try:
                response = self.session.request(**kwargs)
            except requests.RequestException as exc:
                if idempotent and not last:
                    self._pause(attempt)
                    continue
                reason = "timed out" if isinstance(exc, requests.Timeout) else "connection failed"
                raise CubApiError(f"Network error: {reason} ({urlparse(kwargs['url']).netloc})") from exc
            retryable = response.status_code == 429 or (idempotent and response.status_code in (502, 503, 504))
            if last or not retryable:
                return response
            retry_after = response.headers.get("Retry-After") if response.status_code == 429 else None
            self._pause(attempt, retry_after)
            for fh in handles.values():
                fh.seek(0)
        raise AssertionError("unreachable")  # loop always returns or raises on the last attempt

    @staticmethod
    def _pause(attempt: int, retry_after: Any = None) -> None:
        try:
            delay = float(retry_after) if retry_after is not None else 0.5 * 2**attempt
        except (TypeError, ValueError):
            delay = 1.0
        time.sleep(min(delay, 30))

    @staticmethod
    def _card_data(data: dict[str, Any] | str) -> str:
        if isinstance(data, str):
            return data
        return json.dumps(data, ensure_ascii=False)
