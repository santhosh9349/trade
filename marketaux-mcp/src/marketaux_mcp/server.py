"""Marketaux MCP server: tools, resources and prompts."""

from __future__ import annotations

import argparse
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, reference
from .client import MarketauxClient, MarketauxError
from .formatting import add_pagination, shape_article, shape_articles, with_usage
from .validation import (
    check_bounds,
    check_dates,
    csv_param,
    date_param,
    lower,
    page_params,
    range_param,
    upper,
)

INSTRUCTIONS = """\
Tools for the Marketaux API: global financial news (5,000+ sources, 30+ languages) with
entity-level sentiment, plus entity statistics and trending data.

Guidance:
- Dates are UTC. Call `utc_now` if you need to build a relative window such as "last 24 hours".
- Use `search_entities` to resolve company names to symbols before filtering news by `symbols`.
- Sentiment scores run from -1 (negative) to +1 (positive); 0 is neutral.
- News results are compact by default; pass detail="full" for highlights and raw metadata.
- Paginated responses include `meta.has_more` and `meta.next_page`.
- Stats and trending tools need a Standard plan or above; other tools work on every plan.
- Each API request counts against the plan quota; `api_usage` reports the remaining quota.
"""

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=True)

_client: MarketauxClient | None = None


def get_client() -> MarketauxClient:
    global _client
    if _client is None:
        _client = MarketauxClient()
    return _client


def set_client(client: MarketauxClient | None) -> None:
    global _client
    _client = client


@asynccontextmanager
async def lifespan(_server: FastMCP) -> AsyncIterator[None]:
    try:
        yield
    finally:
        if _client is not None:
            await _client.aclose()


mcp = FastMCP("marketaux", instructions=INSTRUCTIONS, lifespan=lifespan)

# --- Parameter types ---------------------------------------------------------------------

CsvInput = str | list[str] | None
Detail = Literal["compact", "full"]
GroupBy = Literal["symbol", "exchange", "industry", "country"]
StatsSort = Literal["total_documents", "sentiment_avg"]
SortOrder = Literal["desc", "asc"]

SymbolsP = Annotated[
    CsvInput,
    Field(description="Entity symbols identified in the article, e.g. 'TSLA,AMZN,MSFT' or a list."),
]
EntityTypesP = Annotated[
    CsvInput,
    Field(description="Entity types, e.g. 'equity,index'. See list_entity_types."),
]
IndustriesP = Annotated[
    CsvInput,
    Field(description="Entity industries, e.g. 'Technology,Industrials'. See list_industries."),
]
CountriesP = Annotated[
    CsvInput,
    Field(
        description="ISO 3166-1 two-letter country codes of the entity's exchange, e.g. 'us,ca'. "
        "Also 'eu' and 'global'. See the marketaux://reference/countries resource."
    ),
]
SentimentGteP = Annotated[
    float | None,
    Field(description="Entity sentiment_score >= this value (-1 to 1). 0 finds neutral/positive."),
]
SentimentLteP = Annotated[
    float | None,
    Field(description="Entity sentiment_score <= this value (-1 to 1). 0 finds neutral/negative."),
]
SearchP = Annotated[
    str | None,
    Field(
        description="Full-text search over title and body. Operators: + AND, | OR, - NOT, "
        '"phrase", prefix*, ( ). See marketaux://reference/search-syntax.'
    ),
]
DomainsP = Annotated[CsvInput, Field(description="Source domains to include, e.g. 'reuters.com'.")]
ExcludeDomainsP = Annotated[CsvInput, Field(description="Source domains to exclude.")]
SourceIdsP = Annotated[
    CsvInput, Field(description="Source IDs to include, e.g. 'adweek.com-1'. Prefer `domains`.")
]
ExcludeSourceIdsP = Annotated[CsvInput, Field(description="Source IDs to exclude.")]
LanguageP = Annotated[
    CsvInput,
    Field(
        description="Languages to include (default all), e.g. 'en,es'. See marketaux://reference/languages."
    ),
]
PublishedBeforeP = Annotated[
    str | None,
    Field(description="UTC; formats Y, Y-m, Y-m-d, Y-m-dTH, Y-m-dTH:i, Y-m-dTH:i:s."),
]
PublishedAfterP = Annotated[
    str | None,
    Field(description="UTC; formats Y, Y-m, Y-m-d, Y-m-dTH, Y-m-dTH:i, Y-m-dTH:i:s."),
]
PublishedOnP = Annotated[str | None, Field(description="A single UTC day, format Y-m-d.")]
LimitP = Annotated[
    int | None,
    Field(description="Results per request; the maximum depends on your plan (default = max)."),
]
PageP = Annotated[
    int | None,
    Field(description="Page number (default 1). limit * page cannot exceed 20,000."),
]
DetailP = Annotated[
    Detail,
    Field(
        description="'compact' (default) trims highlights and metadata; 'full' returns the "
        "raw API article."
    ),
]
GroupByP = Annotated[GroupBy, Field(description="Group results by this entity attribute.")]
MinDocCountP = Annotated[
    int | None,
    Field(description="Only return entities identified in at least this many documents."),
]
SentimentAvgGteP = Annotated[
    float | None,
    Field(description="Only entities whose overall sentiment_avg is >= this (-1 to 1)."),
]
SentimentAvgLteP = Annotated[
    float | None,
    Field(description="Only entities whose overall sentiment_avg is <= this (-1 to 1)."),
]
StatsSortP = Annotated[StatsSort, Field(description="Sort key.")]
SortOrderP = Annotated[SortOrder, Field(description="Sort direction.")]


# --- Shared helpers ----------------------------------------------------------------------


def _filters(
    *,
    symbols: CsvInput = None,
    entity_types: CsvInput = None,
    industries: CsvInput = None,
    countries: CsvInput = None,
    sentiment_gte: float | None = None,
    sentiment_lte: float | None = None,
    search: str | None = None,
    domains: CsvInput = None,
    exclude_domains: CsvInput = None,
    source_ids: CsvInput = None,
    exclude_source_ids: CsvInput = None,
    language: CsvInput = None,
    published_before: str | None = None,
    published_after: str | None = None,
    published_on: str | None = None,
) -> dict[str, Any]:
    """Validate and normalise the filters shared by news and stats endpoints."""
    sentiment_gte = range_param("sentiment_gte", sentiment_gte)
    sentiment_lte = range_param("sentiment_lte", sentiment_lte)
    check_bounds("sentiment_gte", sentiment_gte, "sentiment_lte", sentiment_lte)
    before = date_param("published_before", published_before)
    after = date_param("published_after", published_after)
    check_dates(after, before)
    return {
        "symbols": csv_param(symbols, upper),
        "entity_types": csv_param(entity_types, lower),
        "industries": csv_param(industries),
        "countries": csv_param(countries, lower),
        "sentiment_gte": sentiment_gte,
        "sentiment_lte": sentiment_lte,
        "search": (search or "").strip() or None,
        "domains": csv_param(domains, lower),
        "exclude_domains": csv_param(exclude_domains, lower),
        "source_ids": csv_param(source_ids),
        "exclude_source_ids": csv_param(exclude_source_ids),
        "language": csv_param(language, lower),
        "published_before": before,
        "published_after": after,
        "published_on": date_param("published_on", published_on, day_only=True),
    }


def _stats_params(
    *,
    group_by: GroupBy,
    min_doc_count: int | None,
    sentiment_avg_gte: float | None,
    sentiment_avg_lte: float | None,
    sort: StatsSort,
    sort_order: SortOrder,
    limit: int | None,
    filters: dict[str, Any],
) -> dict[str, Any]:
    if min_doc_count is not None and min_doc_count < 1:
        raise ValueError("min_doc_count must be at least 1.")
    avg_gte = range_param("sentiment_avg_gte", sentiment_avg_gte)
    avg_lte = range_param("sentiment_avg_lte", sentiment_avg_lte)
    check_bounds("sentiment_avg_gte", avg_gte, "sentiment_avg_lte", avg_lte)
    page_params(limit, None)
    return {
        **filters,
        "group_by": group_by,
        "min_doc_count": min_doc_count,
        "sentiment_avg_gte": avg_gte,
        "sentiment_avg_lte": avg_lte,
        "sort": sort,
        "sort_order": sort_order,
        "limit": limit,
    }


# --- News tools --------------------------------------------------------------------------


@mcp.tool(title="Get financial news", annotations=READ_ONLY)
async def get_news(
    symbols: SymbolsP = None,
    entity_types: EntityTypesP = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    sentiment_gte: SentimentGteP = None,
    sentiment_lte: SentimentLteP = None,
    min_match_score: Annotated[
        float | None,
        Field(description="Only articles with an entity match_score >= this value."),
    ] = None,
    filter_entities: Annotated[
        bool,
        Field(description="Return only the entities relevant to the query (e.g. only TSLA)."),
    ] = False,
    must_have_entities: Annotated[
        bool, Field(description="Only return articles with at least one identified entity.")
    ] = False,
    group_similar: Annotated[
        bool, Field(description="Group near-duplicate articles under one result.")
    ] = True,
    search: SearchP = None,
    domains: DomainsP = None,
    exclude_domains: ExcludeDomainsP = None,
    source_ids: SourceIdsP = None,
    exclude_source_ids: ExcludeSourceIdsP = None,
    language: LanguageP = None,
    published_before: PublishedBeforeP = None,
    published_after: PublishedAfterP = None,
    published_on: PublishedOnP = None,
    sort: Annotated[
        Literal[
            "published_at",
            "published_on",
            "entity_match_score",
            "entity_sentiment_score",
            "relevance_score",
        ]
        | None,
        Field(
            description="Sort key (default published_at; relevance_score when `search` is used). "
            "relevance_score requires `search`."
        ),
    ] = None,
    sort_order: Annotated[
        SortOrder | None,
        Field(description="Only valid with sort=entity_match_score or entity_sentiment_score."),
    ] = None,
    limit: LimitP = None,
    page: PageP = None,
    detail: DetailP = "compact",
) -> dict[str, Any]:
    """Get the latest global financial news with per-entity sentiment and match scores.

    Filter by entity (symbols, types, industries, countries), sentiment, full-text search,
    source, language and publication date. Not every article has identified entities; set
    must_have_entities or any entity filter to restrict results to those that do.
    """
    filters = _filters(
        symbols=symbols, entity_types=entity_types, industries=industries, countries=countries,
        sentiment_gte=sentiment_gte, sentiment_lte=sentiment_lte, search=search,
        domains=domains, exclude_domains=exclude_domains, source_ids=source_ids,
        exclude_source_ids=exclude_source_ids, language=language,
        published_before=published_before, published_after=published_after,
        published_on=published_on,
    )  # fmt: skip
    if min_match_score is not None and min_match_score < 0:
        raise ValueError("min_match_score cannot be negative.")
    if sort_order and sort not in ("entity_match_score", "entity_sentiment_score"):
        raise ValueError(
            "sort_order can only be used with sort=entity_match_score or entity_sentiment_score."
        )
    if sort == "relevance_score" and not filters["search"]:
        raise ValueError("sort=relevance_score requires the `search` parameter.")
    page_params(limit, page)

    response = await get_client().get(
        "news/all",
        {
            **filters,
            "min_match_score": min_match_score,
            "filter_entities": filter_entities,
            "must_have_entities": must_have_entities,
            "group_similar": group_similar,
            "sort": sort,
            "sort_order": sort_order,
            "limit": limit,
            "page": page,
        },
    )
    payload = add_pagination(shape_articles(response.data, detail))
    return with_usage(payload, response.usage)


@mcp.tool(title="Get similar news", annotations=READ_ONLY)
async def get_similar_news(
    uuid: Annotated[str, Field(description="UUID of the article to find similar stories for.")],
    symbols: SymbolsP = None,
    entity_types: EntityTypesP = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    sentiment_gte: SentimentGteP = None,
    sentiment_lte: SentimentLteP = None,
    filter_entities: Annotated[
        bool, Field(description="Return only the entities relevant to the query.")
    ] = False,
    must_have_entities: Annotated[
        bool, Field(description="Only return articles with at least one identified entity.")
    ] = False,
    group_similar: Annotated[
        bool, Field(description="Group near-duplicate articles under one result.")
    ] = True,
    domains: DomainsP = None,
    exclude_domains: ExcludeDomainsP = None,
    source_ids: SourceIdsP = None,
    exclude_source_ids: ExcludeSourceIdsP = None,
    language: LanguageP = None,
    published_before: PublishedBeforeP = None,
    published_after: PublishedAfterP = None,
    published_on: PublishedOnP = None,
    limit: LimitP = None,
    page: PageP = None,
    detail: DetailP = "compact",
) -> dict[str, Any]:
    """Find stories similar to a given article, ranked by relevance_score."""
    uuid = uuid.strip()
    if not uuid:
        raise ValueError("uuid is required.")
    filters = _filters(
        symbols=symbols, entity_types=entity_types, industries=industries, countries=countries,
        sentiment_gte=sentiment_gte, sentiment_lte=sentiment_lte, domains=domains,
        exclude_domains=exclude_domains, source_ids=source_ids,
        exclude_source_ids=exclude_source_ids, language=language,
        published_before=published_before, published_after=published_after,
        published_on=published_on,
    )  # fmt: skip
    filters.pop("search")
    page_params(limit, page)

    response = await get_client().get(
        f"news/similar/{uuid}",
        {
            **filters,
            "filter_entities": filter_entities,
            "must_have_entities": must_have_entities,
            "group_similar": group_similar,
            "limit": limit,
            "page": page,
        },
    )
    payload = add_pagination(shape_articles(response.data, detail))
    return with_usage(payload, response.usage)


@mcp.tool(title="Get news article by UUID", annotations=READ_ONLY)
async def get_news_by_uuid(
    uuid: Annotated[str, Field(description="Article UUID returned by the news endpoints.")],
    detail: DetailP = "compact",
) -> dict[str, Any]:
    """Fetch one article by its UUID, including its entities. Errors if it does not exist."""
    uuid = uuid.strip()
    if not uuid:
        raise ValueError("uuid is required.")
    response = await get_client().get(f"news/uuid/{uuid}")
    return with_usage({"data": shape_article(response.data, detail)}, response.usage)


@mcp.tool(title="List news sources", annotations=READ_ONLY)
async def list_news_sources(
    distinct_domain: Annotated[
        bool, Field(description="Group by distinct domain (source_id becomes null).")
    ] = False,
    language: LanguageP = None,
    page: PageP = None,
) -> dict[str, Any]:
    """List news sources usable in the `domains` / `source_ids` filters (50 per page)."""
    page_params(None, page)
    response = await get_client().get(
        "news/sources",
        {"distinct_domain": distinct_domain, "language": csv_param(language, lower), "page": page},
    )
    return with_usage(add_pagination(response.data), response.usage)


# --- Entity tools ------------------------------------------------------------------------


@mcp.tool(title="Search entities", annotations=READ_ONLY)
async def search_entities(
    search: Annotated[
        str | None, Field(description="Name or symbol to search for, e.g. 'tesla' or 'tsla'.")
    ] = None,
    symbols: Annotated[CsvInput, Field(description="Specific symbols to return.")] = None,
    exchanges: Annotated[CsvInput, Field(description="Filter by exchange identifiers.")] = None,
    types: Annotated[CsvInput, Field(description="Filter by entity types.")] = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    page: PageP = None,
) -> dict[str, Any]:
    """Search the entities (stocks, ETFs, indexes, currencies, crypto) Marketaux tracks.

    Use this to find the symbol for a company name. Fixed page size of 50.
    """
    page_params(None, page)
    response = await get_client().get(
        "entity/search",
        {
            "search": (search or "").strip() or None,
            "symbols": csv_param(symbols, upper),
            "exchanges": csv_param(exchanges),
            "types": csv_param(types, lower),
            "industries": csv_param(industries),
            "countries": csv_param(countries, lower),
            "page": page,
        },
    )
    return with_usage(add_pagination(response.data), response.usage)


@mcp.tool(title="List entity types", annotations=READ_ONLY)
async def list_entity_types() -> dict[str, Any]:
    """List all supported entity types (equity, index, etf, mutualfund, currency, ...)."""
    response = await get_client().get("entity/type/list")
    return with_usage(response.data, response.usage)


@mcp.tool(title="List industries", annotations=READ_ONLY)
async def list_industries() -> dict[str, Any]:
    """List all supported entity industries."""
    response = await get_client().get("entity/industry/list")
    return with_usage(response.data, response.usage)


# --- Entity statistics tools (Standard plan and above) -----------------------------------


@mcp.tool(title="Entity stats time series", annotations=READ_ONLY)
async def get_entity_stats_timeseries(
    interval: Annotated[
        Literal["minute", "hour", "day", "week", "month", "quarter", "year"],
        Field(
            description="Bucket size. Max window back from published_before: minute 7 days, "
            "hour 1 month, day 3 years, week/month 5 years, quarter/year 10 years. "
            "Larger ranges are silently clamped; set published_after to narrow."
        ),
    ] = "day",
    group_by: GroupByP = "symbol",
    min_doc_count: MinDocCountP = None,
    symbols: SymbolsP = None,
    entity_types: EntityTypesP = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    sentiment_avg_gte: SentimentAvgGteP = None,
    sentiment_avg_lte: SentimentAvgLteP = None,
    sentiment_gte: SentimentGteP = None,
    sentiment_lte: SentimentLteP = None,
    search: SearchP = None,
    domains: DomainsP = None,
    exclude_domains: ExcludeDomainsP = None,
    source_ids: SourceIdsP = None,
    exclude_source_ids: ExcludeSourceIdsP = None,
    language: LanguageP = None,
    published_before: PublishedBeforeP = None,
    published_after: PublishedAfterP = None,
    published_on: PublishedOnP = None,
    sort: StatsSortP = "total_documents",
    sort_order: SortOrderP = "desc",
    date_order: Annotated[
        SortOrder, Field(description="Order of the date buckets (default newest first).")
    ] = "desc",
    limit: Annotated[
        int | None, Field(description="Entities per bucket; max depends on your plan.")
    ] = None,
) -> dict[str, Any]:
    """Mention counts and average sentiment per entity over time (one bucket per interval).

    Useful for charts and for comparing entities. Requires the Standard plan or above.
    """
    filters = _filters(
        symbols=symbols, entity_types=entity_types, industries=industries, countries=countries,
        sentiment_gte=sentiment_gte, sentiment_lte=sentiment_lte, search=search,
        domains=domains, exclude_domains=exclude_domains, source_ids=source_ids,
        exclude_source_ids=exclude_source_ids, language=language,
        published_before=published_before, published_after=published_after,
        published_on=published_on,
    )  # fmt: skip
    params = _stats_params(
        group_by=group_by, min_doc_count=min_doc_count, sentiment_avg_gte=sentiment_avg_gte,
        sentiment_avg_lte=sentiment_avg_lte, sort=sort, sort_order=sort_order, limit=limit,
        filters=filters,
    )  # fmt: skip
    response = await get_client().get(
        "entity/stats/intraday", {**params, "interval": interval, "date_order": date_order}
    )
    return with_usage(response.data, response.usage)


@mcp.tool(title="Entity stats aggregation", annotations=READ_ONLY)
async def get_entity_stats_aggregation(
    group_by: GroupByP = "symbol",
    min_doc_count: MinDocCountP = None,
    symbols: SymbolsP = None,
    entity_types: EntityTypesP = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    sentiment_avg_gte: SentimentAvgGteP = None,
    sentiment_avg_lte: SentimentAvgLteP = None,
    sentiment_gte: SentimentGteP = None,
    sentiment_lte: SentimentLteP = None,
    search: SearchP = None,
    domains: DomainsP = None,
    exclude_domains: ExcludeDomainsP = None,
    source_ids: SourceIdsP = None,
    exclude_source_ids: ExcludeSourceIdsP = None,
    language: LanguageP = None,
    published_before: PublishedBeforeP = None,
    published_after: PublishedAfterP = None,
    published_on: PublishedOnP = None,
    sort: StatsSortP = "total_documents",
    sort_order: SortOrderP = "desc",
    limit: Annotated[
        int | None, Field(description="Entities to return; max depends on your plan.")
    ] = None,
) -> dict[str, Any]:
    """Mention counts and average sentiment per entity over a single time frame.

    Use sort=sentiment_avg to find the most positive or negative entities. Requires the
    Standard plan or above.
    """
    filters = _filters(
        symbols=symbols, entity_types=entity_types, industries=industries, countries=countries,
        sentiment_gte=sentiment_gte, sentiment_lte=sentiment_lte, search=search,
        domains=domains, exclude_domains=exclude_domains, source_ids=source_ids,
        exclude_source_ids=exclude_source_ids, language=language,
        published_before=published_before, published_after=published_after,
        published_on=published_on,
    )  # fmt: skip
    params = _stats_params(
        group_by=group_by, min_doc_count=min_doc_count, sentiment_avg_gte=sentiment_avg_gte,
        sentiment_avg_lte=sentiment_avg_lte, sort=sort, sort_order=sort_order, limit=limit,
        filters=filters,
    )  # fmt: skip
    response = await get_client().get("entity/stats/aggregation", params)
    return with_usage(response.data, response.usage)


@mcp.tool(title="Trending entities", annotations=READ_ONLY)
async def get_trending_entities(
    group_by: GroupByP = "symbol",
    min_doc_count: MinDocCountP = None,
    symbols: SymbolsP = None,
    entity_types: EntityTypesP = None,
    industries: IndustriesP = None,
    countries: CountriesP = None,
    sentiment_avg_gte: SentimentAvgGteP = None,
    sentiment_avg_lte: SentimentAvgLteP = None,
    sentiment_gte: SentimentGteP = None,
    sentiment_lte: SentimentLteP = None,
    search: SearchP = None,
    domains: DomainsP = None,
    exclude_domains: ExcludeDomainsP = None,
    source_ids: SourceIdsP = None,
    exclude_source_ids: ExcludeSourceIdsP = None,
    language: LanguageP = None,
    published_before: PublishedBeforeP = None,
    published_after: PublishedAfterP = None,
    published_on: PublishedOnP = None,
    sort: StatsSortP = "total_documents",
    sort_order: SortOrderP = "desc",
    limit: Annotated[
        int | None, Field(description="Entities to return; max depends on your plan.")
    ] = None,
) -> dict[str, Any]:
    """Entities that are trending in the news within a time frame, with a relevance `score`.

    Answers questions like "what was trending yesterday / in the past 7 days". Requires the
    Standard plan or above.
    """
    filters = _filters(
        symbols=symbols, entity_types=entity_types, industries=industries, countries=countries,
        sentiment_gte=sentiment_gte, sentiment_lte=sentiment_lte, search=search,
        domains=domains, exclude_domains=exclude_domains, source_ids=source_ids,
        exclude_source_ids=exclude_source_ids, language=language,
        published_before=published_before, published_after=published_after,
        published_on=published_on,
    )  # fmt: skip
    params = _stats_params(
        group_by=group_by, min_doc_count=min_doc_count, sentiment_avg_gte=sentiment_avg_gte,
        sentiment_avg_lte=sentiment_avg_lte, sort=sort, sort_order=sort_order, limit=limit,
        filters=filters,
    )  # fmt: skip
    response = await get_client().get("entity/trending/aggregation", params)
    return with_usage(response.data, response.usage)


# --- Utility tool ------------------------------------------------------------------------


@mcp.tool(title="Current UTC time", annotations=ToolAnnotations(readOnlyHint=True))
async def utc_now(
    hours_ago: Annotated[
        int | None, Field(description="Also return the timestamp this many hours earlier.")
    ] = None,
) -> dict[str, str]:
    """Current UTC time in the format Marketaux accepts, for building relative date windows."""
    fmt = "%Y-%m-%dT%H:%M"
    now = datetime.now(timezone.utc)
    result = {"now": now.strftime(fmt), "today": now.strftime("%Y-%m-%d")}
    result["yesterday"] = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    if hours_ago is not None:
        result[f"{hours_ago}_hours_ago"] = (now - timedelta(hours=hours_ago)).strftime(fmt)
    return result


# --- Resources ---------------------------------------------------------------------------


@mcp.resource("marketaux://reference/countries", mime_type="application/json")
def countries_resource() -> str:
    """Country codes accepted by the `countries` filter (plus 'eu' and 'global')."""
    return json.dumps(reference.COUNTRIES, indent=2)


@mcp.resource("marketaux://reference/languages", mime_type="application/json")
def languages_resource() -> str:
    """Language codes accepted by the `language` filter."""
    return json.dumps(reference.LANGUAGES)


@mcp.resource("marketaux://reference/search-syntax", mime_type="text/plain")
def search_syntax_resource() -> str:
    """Operators supported by the `search` parameter."""
    return reference.SEARCH_SYNTAX


@mcp.resource("marketaux://reference/plans", mime_type="application/json")
def plans_resource() -> str:
    """Which tools are available on which Marketaux plan, and stats interval limits."""
    return json.dumps(
        {
            "tool_plan_availability": reference.ENDPOINT_PLANS,
            "stats_max_window_by_interval": reference.INTERVAL_MAX_WINDOW,
            "entity_types": reference.ENTITY_TYPES,
        },
        indent=2,
    )


@mcp.resource("marketaux://reference/errors", mime_type="application/json")
def errors_resource() -> str:
    """API error codes and their HTTP statuses."""
    return json.dumps(
        {code: {"status": s, "meaning": m} for code, (s, m) in reference.ERRORS.items()}, indent=2
    )


# --- Prompts -----------------------------------------------------------------------------


@mcp.prompt(title="Ticker news digest")
def ticker_news_digest(symbol: str, days: int = 3) -> str:
    """Summarise recent news and sentiment for one ticker."""
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    return (
        f"Build a news digest for {symbol.upper()} covering the last {days} day(s).\n"
        f'1. Call get_news with symbols="{symbol.upper()}", filter_entities=true, '
        f'language="en", published_after="{after}", sort="entity_match_score", '
        'sort_order="desc".\n'
        "2. Group the articles into themes and note the overall sentiment (use entity "
        "sentiment_score; -1 negative, +1 positive).\n"
        "3. List the 5 most important articles with source, date, sentiment and URL.\n"
        "4. Call out risks or catalysts and note any disagreement between sources."
    )


@mcp.prompt(title="Market sentiment movers")
def sentiment_movers(country: str = "us", day: str = "") -> str:
    """Find the most positive and negative entities for a day."""
    when = day or (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    return (
        f"Identify sentiment movers for {country.lower()} equities on {when}.\n"
        f'1. Call get_entity_stats_aggregation with countries="{country.lower()}", '
        f'entity_types="equity", published_on="{when}", min_doc_count=5, '
        'sort="sentiment_avg", sort_order="desc" (most positive), then again with '
        'sort_order="asc" (most negative).\n'
        "2. For the top 3 of each list, call get_news (filter_entities=true) to explain what "
        "drove the sentiment.\n"
        "3. Present two tables (positive / negative) with symbol, mentions, average sentiment "
        "and a one-line reason. Mention that sentiment is news-derived, not a trading signal."
    )


@mcp.prompt(title="Trending now")
def trending_now(country: str = "us", hours: int = 24) -> str:
    """Explain what is trending in the news."""
    after = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")
    return (
        f"What is trending in {country.lower()} markets over the last {hours} hours?\n"
        f'1. Call get_trending_entities with countries="{country.lower()}", '
        f'published_after="{after}", min_doc_count=5, language="en".\n'
        "2. For the top 5 entities, call get_news to find the underlying stories.\n"
        "3. Summarise each in two sentences with sentiment and the main source."
    )


# --- Entry point -------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="marketaux-mcp", description=__doc__)
    parser.add_argument("--version", action="version", version=f"marketaux-mcp {__version__}")
    parser.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP transports only.")
    parser.add_argument("--port", type=int, default=8000, help="HTTP transports only.")
    args = parser.parse_args(argv)

    if args.transport != "stdio":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    mcp.run(transport=args.transport)


__all__ = ["MarketauxError", "main", "mcp", "set_client"]
