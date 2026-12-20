"""Async HTTP client for the Marketaux API."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from .config import BASE_URL, TOKEN_ENV_VAR, load_api_token

# httpx logs full request URLs at INFO, and the API token travels in the query string.
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)

USAGE_HEADERS = {
    "x-usagelimit-limit": "usage_limit",
    "x-usagelimit-remaining": "usage_remaining",
    "x-ratelimit-limit": "rate_limit",
    "x-ratelimit-remaining": "rate_remaining",
}

RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_RETRY_AFTER_SECONDS = 10.0

ERROR_HINTS = {
    "malformed_parameters": "Check the parameter values and formats (dates, sentiment range, lists).",
    "invalid_api_token": f"Check that {TOKEN_ENV_VAR} holds a valid token from your Marketaux dashboard.",
    "usage_limit_reached": "The daily request quota of your Marketaux plan is used up.",
    "endpoint_access_restricted": "This endpoint is not included in your Marketaux plan "
    "(entity stats and trending endpoints need the Standard plan or above).",
    "resource_not_found": "No resource exists for the given identifier.",
    "invalid_api_endpoint": "The API route does not exist.",
    "rate_limit_reached": "Too many requests in the past 60 seconds; wait a minute and retry.",
    "server_error": "Marketaux had a server error; retry shortly.",
    "maintenance_mode": "Marketaux is under maintenance; retry later.",
}


class MarketauxError(Exception):
    """An error returned by, or while reaching, the Marketaux API."""

    def __init__(self, message: str, *, code: str = "error", status: int | None = None):
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass
class ApiResponse:
    data: Any
    usage: dict[str, int] = field(default_factory=dict)


def clean_params(params: dict[str, Any]) -> dict[str, str]:
    """Drop unset values and serialise bools and lists the way the API expects."""
    cleaned: dict[str, str] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            cleaned[key] = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            joined = ",".join(str(item) for item in value)
            if joined:
                cleaned[key] = joined
        else:
            cleaned[key] = str(value)
    return cleaned


def _parse_usage(headers: httpx.Headers) -> dict[str, int]:
    usage: dict[str, int] = {}
    for header, name in USAGE_HEADERS.items():
        raw = headers.get(header)
        if raw is not None:
            try:
                usage[name] = int(raw)
            except ValueError:
                continue
    return usage


def _error_from_response(response: httpx.Response) -> MarketauxError:
    code, message = "error", f"HTTP {response.status_code}"
    try:
        body = response.json()
        error = body.get("error") if isinstance(body, dict) else None
        if isinstance(error, dict):
            code = str(error.get("code") or code)
            message = str(error.get("message") or message)
    except ValueError:
        pass
    hint = ERROR_HINTS.get(code)
    full = f"Marketaux API error {response.status_code} ({code}): {message}"
    if hint:
        full += f" {hint}"
    return MarketauxError(full, code=code, status=response.status_code)


def _retry_delay(response: httpx.Response | None, attempt: int, backoff: float) -> float:
    if response is not None:
        retry_after = response.headers.get("retry-after")
        if retry_after:
            try:
                return min(float(retry_after), MAX_RETRY_AFTER_SECONDS)
            except ValueError:
                pass
    return backoff * (2**attempt)


class MarketauxClient:
    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 2,
        backoff: float = 1.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._token = token
        self._max_retries = max_retries
        self._backoff = backoff
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/") + "/",
            timeout=timeout,
            transport=transport,
            headers={"Accept": "application/json", "User-Agent": "marketaux-mcp"},
        )

    @property
    def token(self) -> str:
        if not self._token:
            self._token = load_api_token()
        if not self._token:
            raise MarketauxError(
                f"No Marketaux API token configured. Set the {TOKEN_ENV_VAR} environment "
                "variable (or add it to a .env file). Sign up for free at "
                "https://www.marketaux.com/register.",
                code="missing_api_token",
            )
        return self._token

    async def get(self, path: str, params: dict[str, Any] | None = None) -> ApiResponse:
        query = clean_params(params or {})
        query["api_token"] = self.token
        url = path.lstrip("/")

        for attempt in range(self._max_retries + 1):
            response: httpx.Response | None = None
            try:
                response = await self._http.get(url, params=query)
            except httpx.HTTPError as exc:
                # Never echo the exception text: it can contain the request URL and token.
                if attempt < self._max_retries:
                    await asyncio.sleep(_retry_delay(None, attempt, self._backoff))
                    continue
                raise MarketauxError(
                    f"Could not reach the Marketaux API ({type(exc).__name__}).",
                    code="network_error",
                ) from None

            if response.status_code in RETRYABLE_STATUS and attempt < self._max_retries:
                await asyncio.sleep(_retry_delay(response, attempt, self._backoff))
                continue
            if response.status_code >= 400:
                raise _error_from_response(response)
            try:
                payload = response.json()
            except ValueError:
                raise MarketauxError(
                    "Marketaux returned a non-JSON response.", code="invalid_response"
                ) from None
            return ApiResponse(payload, _parse_usage(response.headers))

        raise MarketauxError("Request failed after retries.", code="network_error")

    async def aclose(self) -> None:
        await self._http.aclose()
