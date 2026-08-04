"""
http_client.py
Shared HTTP client with retries/backoff and consistent error handling.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter

try:
    from urllib3.util.retry import Retry
except Exception:  # pragma: no cover
    Retry = None  # type: ignore


@dataclass
class HttpTimeouts:
    connect: int = 8
    read: int = 20

    def as_tuple(self) -> tuple[int, int]:
        return (self.connect, self.read)


class HttpClientError(RuntimeError):
    """Represents an HTTP call failure with a user-safe message."""


class HttpClient:
    def __init__(self, user_agent: str = "TechTrendAgent/2.1"):
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": user_agent})
        self._mount_retries()

    def _mount_retries(self) -> None:
        if Retry is None:
            return

        retry = Retry(
            total=3,
            connect=3,
            read=3,
            status=3,
            backoff_factor=0.7,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET", "POST"]),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=20)
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)

    @staticmethod
    def _build_error(prefix: str, response: requests.Response | None = None, exc: Exception | None = None) -> HttpClientError:
        if response is not None:
            body = response.text[:350].strip()
            return HttpClientError(
                f"{prefix} (HTTP {response.status_code})"
                + (f" - {body}" if body else "")
            )

        if isinstance(exc, requests.exceptions.Timeout):
            return HttpClientError(f"{prefix} (request timed out)")
        if isinstance(exc, requests.exceptions.ConnectionError):
            return HttpClientError(f"{prefix} (connection failed)")

        msg = str(exc) if exc else "unknown error"
        return HttpClientError(f"{prefix} ({msg})")

    def get_json(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeouts: HttpTimeouts | None = None,
        error_prefix: str = "GET request failed",
    ) -> dict[str, Any]:
        timeouts = timeouts or HttpTimeouts()
        try:
            resp = self._session.get(
                url,
                params=params,
                headers=headers,
                timeout=timeouts.as_tuple(),
            )
        except Exception as exc:
            raise self._build_error(error_prefix, exc=exc) from exc

        if not resp.ok:
            raise self._build_error(error_prefix, response=resp)

        try:
            return resp.json()
        except json.JSONDecodeError as exc:
            raise HttpClientError(f"{error_prefix} (invalid JSON response)") from exc

    def get_bytes(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        timeouts: HttpTimeouts | None = None,
        error_prefix: str = "GET request failed",
    ) -> bytes:
        timeouts = timeouts or HttpTimeouts()
        try:
            resp = self._session.get(
                url,
                headers=headers,
                timeout=timeouts.as_tuple(),
            )
        except Exception as exc:
            raise self._build_error(error_prefix, exc=exc) from exc

        if not resp.ok:
            raise self._build_error(error_prefix, response=resp)

        return resp.content

    def post_json(
        self,
        url: str,
        *,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
        timeouts: HttpTimeouts | None = None,
        error_prefix: str = "POST request failed",
    ) -> dict[str, Any]:
        timeouts = timeouts or HttpTimeouts(connect=10, read=300)
        try:
            resp = self._session.post(
                url,
                json=payload,
                headers=headers,
                timeout=timeouts.as_tuple(),
            )
        except Exception as exc:
            raise self._build_error(error_prefix, exc=exc) from exc

        if not resp.ok:
            raise self._build_error(error_prefix, response=resp)

        try:
            return resp.json()
        except json.JSONDecodeError as exc:
            raise HttpClientError(f"{error_prefix} (invalid JSON response)") from exc


_shared_client: HttpClient | None = None


def get_http_client() -> HttpClient:
    global _shared_client
    if _shared_client is None:
        _shared_client = HttpClient()
    return _shared_client
