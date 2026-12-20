import httpx
import pytest

from marketaux_mcp.client import MarketauxClient, MarketauxError, clean_params


def make_client(handler, **kwargs):
    return MarketauxClient(
        "secret-token",
        transport=httpx.MockTransport(handler),
        backoff=0,
        **kwargs,
    )


def test_clean_params_serialises_values():
    assert clean_params(
        {"a": None, "b": True, "c": False, "d": ["x", "y"], "e": 5, "f": [], "g": "s"}
    ) == {"b": "true", "c": "false", "d": "x,y", "e": "5", "g": "s"}


@pytest.mark.anyio
async def test_get_sends_token_and_parses_usage_headers():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = request.url
        return httpx.Response(
            200,
            json={"data": []},
            headers={"X-UsageLimit-Limit": "100", "X-UsageLimit-Remaining": "99"},
        )

    result = await make_client(handler).get("news/all", {"symbols": "TSLA", "limit": None})
    assert seen["url"].path == "/v1/news/all"
    assert seen["url"].params["api_token"] == "secret-token"
    assert seen["url"].params["symbols"] == "TSLA"
    assert "limit" not in seen["url"].params
    assert result.usage == {"usage_limit": 100, "usage_remaining": 99}


@pytest.mark.anyio
async def test_api_error_is_mapped_with_hint():
    def handler(_request):
        return httpx.Response(
            403, json={"error": {"code": "endpoint_access_restricted", "message": "nope"}}
        )

    with pytest.raises(MarketauxError) as exc:
        await make_client(handler).get("entity/stats/aggregation")
    assert exc.value.code == "endpoint_access_restricted"
    assert exc.value.status == 403
    assert "Standard plan" in str(exc.value)


@pytest.mark.anyio
async def test_retries_transient_errors_then_succeeds():
    calls = []

    def handler(_request):
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(503, json={"error": {"code": "maintenance_mode", "message": "x"}})
        return httpx.Response(200, json={"data": [1]})

    result = await make_client(handler).get("news/all")
    assert result.data == {"data": [1]}
    assert len(calls) == 3


@pytest.mark.anyio
async def test_client_errors_are_not_retried():
    calls = []

    def handler(_request):
        calls.append(1)
        return httpx.Response(401, json={"error": {"code": "invalid_api_token", "message": "bad"}})

    with pytest.raises(MarketauxError):
        await make_client(handler).get("news/all")
    assert len(calls) == 1


@pytest.mark.anyio
async def test_network_error_never_leaks_token():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(MarketauxError) as exc:
        await make_client(handler).get("news/all")
    assert exc.value.code == "network_error"
    assert "secret-token" not in str(exc.value)


@pytest.mark.anyio
async def test_missing_token_has_actionable_message(monkeypatch):
    monkeypatch.setattr("marketaux_mcp.client.load_api_token", lambda: None)
    client = MarketauxClient(None, transport=httpx.MockTransport(lambda r: httpx.Response(200)))
    with pytest.raises(MarketauxError, match="MARKETAUX_API_TOKEN"):
        await client.get("news/all")


def test_http_loggers_cannot_leak_token_in_urls():
    import logging

    for name in ("httpx", "httpcore"):
        assert logging.getLogger(name).getEffectiveLevel() >= logging.WARNING


@pytest.fixture
def anyio_backend():
    return "asyncio"
