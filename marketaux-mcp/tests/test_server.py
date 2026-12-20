"""End-to-end tests: a real MCP client session against the server with a mocked HTTP backend."""

import json

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from marketaux_mcp import server
from marketaux_mcp.client import MarketauxClient

EXPECTED_TOOLS = {
    "get_news",
    "get_similar_news",
    "get_news_by_uuid",
    "list_news_sources",
    "search_entities",
    "list_entity_types",
    "list_industries",
    "get_entity_stats_timeseries",
    "get_entity_stats_aggregation",
    "get_trending_entities",
    "utc_now",
}

ARTICLE = {
    "uuid": "abc",
    "title": "Tesla rallies",
    "keywords": "",
    "entities": [{"symbol": "TSLA", "sentiment_score": 0.5, "highlights": [{"highlight": "x"}]}],
    "similar": [],
}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def requests_seen():
    return []


@pytest.fixture(autouse=True)
def mock_backend(requests_seen):
    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(request)
        path = request.url.path
        if path.endswith("/news/all"):
            body = {
                "meta": {"found": 120, "returned": 50, "limit": 50, "page": 1},
                "data": [ARTICLE],
            }
        elif path.endswith("/news/uuid/missing"):
            return httpx.Response(
                404, json={"error": {"code": "resource_not_found", "message": "gone"}}
            )
        elif "/news/uuid/" in path:
            body = ARTICLE
        else:
            body = {"data": []}
        return httpx.Response(200, json=body, headers={"X-UsageLimit-Remaining": "42"})

    server.set_client(MarketauxClient("tok", transport=httpx.MockTransport(handler), backoff=0))
    yield
    server.set_client(None)


async def call(session, name, args=None):
    result = await session.call_tool(name, args or {})
    text = result.content[0].text if result.content else ""
    return result.isError, text


@pytest.mark.anyio
async def test_all_tools_registered_with_read_only_hint():
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        tools = {t.name: t for t in (await session.list_tools()).tools}
        assert set(tools) == EXPECTED_TOOLS
        assert all(t.annotations.readOnlyHint for t in tools.values())
        resources = {str(r.uri) for r in (await session.list_resources()).resources}
        assert "marketaux://reference/search-syntax" in resources
        prompts = {p.name for p in (await session.list_prompts()).prompts}
        assert {"ticker_news_digest", "sentiment_movers", "trending_now"} <= prompts


@pytest.mark.anyio
async def test_get_news_normalises_params_and_compacts_output(requests_seen):
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        is_error, text = await call(
            session,
            "get_news",
            {"symbols": ["tsla", "amzn"], "language": "EN", "filter_entities": True, "limit": 50},
        )
    assert not is_error
    params = requests_seen[0].url.params
    assert params["symbols"] == "TSLA,AMZN"
    assert params["language"] == "en"
    assert params["filter_entities"] == "true"
    payload = json.loads(text)
    assert payload["meta"]["has_more"] is True and payload["meta"]["next_page"] == 2
    assert payload["api_usage"] == {"usage_remaining": 42}
    entity = payload["data"][0]["entities"][0]
    assert "highlights" not in entity and entity["highlight_count"] == 1


@pytest.mark.anyio
async def test_get_news_full_detail_keeps_raw_article():
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        _, text = await call(session, "get_news", {"detail": "full"})
    assert "highlights" in json.loads(text)["data"][0]["entities"][0]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("args", "message"),
    [
        ({"published_after": "yesterday"}, "published_after"),
        ({"sentiment_gte": 2}, "sentiment_gte"),
        ({"sort": "relevance_score"}, "requires the `search`"),
        ({"sort_order": "asc"}, "sort_order"),
        ({"limit": 50, "page": 500}, "20,000"),
    ],
)
async def test_invalid_input_is_rejected_before_any_request(args, message, requests_seen):
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        is_error, text = await call(session, "get_news", args)
    assert is_error and message in text
    assert requests_seen == []


@pytest.mark.anyio
async def test_api_errors_surface_as_tool_errors():
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        is_error, text = await call(session, "get_news_by_uuid", {"uuid": "missing"})
    assert is_error and "resource_not_found" in text


@pytest.mark.anyio
async def test_stats_tool_hits_documented_path_with_params(requests_seen):
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        is_error, _ = await call(
            session,
            "get_entity_stats_timeseries",
            {
                "interval": "hour",
                "countries": "US",
                "published_on": "2026-12-16",
                "sort": "sentiment_avg",
            },
        )
    assert not is_error
    request = requests_seen[0]
    assert request.url.path == "/v1/entity/stats/intraday"
    assert request.url.params["interval"] == "hour"
    assert request.url.params["countries"] == "us"
    assert request.url.params["sort"] == "sentiment_avg"


@pytest.mark.anyio
async def test_similar_news_uses_uuid_path_and_has_no_search(requests_seen):
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        await call(session, "get_similar_news", {"uuid": "abc-123"})
    assert requests_seen[0].url.path == "/v1/news/similar/abc-123"
    assert "search" not in requests_seen[0].url.params
