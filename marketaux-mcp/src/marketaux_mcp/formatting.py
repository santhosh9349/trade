"""Response shaping: compact articles and pagination hints."""

from __future__ import annotations

from typing import Any

ARTICLE_FIELDS = (
    "uuid",
    "title",
    "description",
    "snippet",
    "url",
    "language",
    "published_at",
    "source",
    "relevance_score",
)
ENTITY_FIELDS = (
    "symbol",
    "name",
    "type",
    "industry",
    "exchange",
    "country",
    "match_score",
    "sentiment_score",
)
SIMILAR_FIELDS = ("uuid", "title", "url", "source", "published_at")


def _pick(source: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    return {key: source[key] for key in fields if key in source}


def compact_entity(entity: dict[str, Any]) -> dict[str, Any]:
    result = _pick(entity, ENTITY_FIELDS)
    for key in ("match_score", "sentiment_score"):
        if isinstance(result.get(key), float):
            result[key] = round(result[key], 4)
    highlights = entity.get("highlights")
    if isinstance(highlights, list):
        result["highlight_count"] = len(highlights)
    return result


def compact_article(article: dict[str, Any]) -> dict[str, Any]:
    """Drop bulky fields (highlights, image/keyword metadata, nested similar bodies)."""
    result = _pick(article, ARTICLE_FIELDS)
    entities = article.get("entities")
    if isinstance(entities, list):
        result["entities"] = [compact_entity(e) for e in entities if isinstance(e, dict)]
    similar = article.get("similar")
    if isinstance(similar, list):
        result["similar"] = [_pick(s, SIMILAR_FIELDS) for s in similar if isinstance(s, dict)]
    return result


def shape_article(article: Any, detail: str) -> Any:
    if detail == "full" or not isinstance(article, dict):
        return article
    return compact_article(article)


def shape_articles(payload: Any, detail: str) -> Any:
    if detail == "full" or not isinstance(payload, dict):
        return payload
    data = payload.get("data")
    if isinstance(data, list):
        payload = {**payload, "data": [shape_article(item, detail) for item in data]}
    return payload


def add_pagination(payload: Any) -> Any:
    """Add `has_more` / `next_page` to `meta` of a paginated response."""
    if not isinstance(payload, dict) or not isinstance(payload.get("meta"), dict):
        return payload
    meta = dict(payload["meta"])
    returned, limit, page, found = (meta.get(k) for k in ("returned", "limit", "page", "found"))
    if all(isinstance(v, int) for v in (returned, limit, page)) and limit > 0:
        more = returned >= limit and (not isinstance(found, int) or page * limit < found)
        more = more and page * limit < 20_000
        meta["has_more"] = more
        meta["next_page"] = page + 1 if more else None
    return {**payload, "meta": meta}


def with_usage(payload: Any, usage: dict[str, int]) -> dict[str, Any]:
    result = payload if isinstance(payload, dict) else {"data": payload}
    return {**result, "api_usage": usage} if usage else result
