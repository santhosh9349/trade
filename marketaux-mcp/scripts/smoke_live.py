"""Live smoke test over stdio. Usage: python scripts/smoke_live.py (needs MARKETAUX_API_TOKEN)."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CALLS = [
    ("list_entity_types", {}),
    ("search_entities", {"search": "tesla", "countries": "us"}),
    ("get_news", {"symbols": "TSLA", "filter_entities": True, "language": "en", "limit": 3}),
    ("get_news", {"search": '"interest rate" + fed', "limit": 2, "sort": "relevance_score"}),
    ("get_entity_stats_aggregation", {"countries": "us", "limit": 3, "sort": "sentiment_avg"}),
    ("get_trending_entities", {"countries": "us", "min_doc_count": 5, "limit": 3}),
]


def report(name: str, args: dict, result) -> bool:
    print(f"[{'ERROR' if result.isError else 'ok'}] {name} {args}")
    print(f"    {result.content[0].text[:300]!r}")
    return bool(result.isError)


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=["-m", "marketaux_mcp"])
    failed = 0
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        for name, args in CALLS:
            failed += report(name, args, await session.call_tool(name, args))
        first = await session.call_tool("get_news", {"limit": 1})
        if not first.isError:
            uuid = json.loads(first.content[0].text)["data"][0]["uuid"]
            for name in ("get_news_by_uuid", "get_similar_news"):
                failed += report(
                    name, {"uuid": uuid}, await session.call_tool(name, {"uuid": uuid})
                )
    return failed


sys.exit(asyncio.run(main()))
