import pytest

from marketaux_mcp.formatting import add_pagination, compact_article
from marketaux_mcp.validation import (
    check_dates,
    csv_param,
    date_param,
    lower,
    page_params,
    range_param,
    upper,
)


def test_csv_param_normalises_and_dedupes():
    assert csv_param("tsla, amzn,,TSLA", upper) == "TSLA,AMZN"
    assert csv_param(["US", "ca", "us"], lower) == "us,ca"
    assert csv_param("  ,  ") is None
    assert csv_param(None) is None


@pytest.mark.parametrize(
    "value",
    ["2026", "2026-12", "2026-12-17", "2026-12-17T05", "2026-12-17T05:30", "2026-12-17T05:30:10"],
)
def test_date_param_accepts_documented_formats(value):
    assert date_param("published_after", value) == value


@pytest.mark.parametrize("value", ["12/17/2026", "2026-13-01", "2026-12-17 05:30", "2026-02-30"])
def test_date_param_rejects_bad_values(value):
    with pytest.raises(ValueError):
        date_param("published_after", value)


def test_published_on_requires_a_full_day():
    assert date_param("published_on", "2026-12-17", day_only=True) == "2026-12-17"
    with pytest.raises(ValueError):
        date_param("published_on", "2026-12", day_only=True)


def test_range_and_date_ordering_checks():
    with pytest.raises(ValueError):
        range_param("sentiment_gte", 1.5)
    with pytest.raises(ValueError):
        check_dates("2026-12-02", "2026-12-01")


def test_page_params_enforces_result_window():
    page_params(50, 400)
    with pytest.raises(ValueError):
        page_params(50, 401)
    with pytest.raises(ValueError):
        page_params(0, 1)


def test_compact_article_drops_bulk_but_keeps_signal():
    article = {
        "uuid": "u",
        "title": "t",
        "keywords": "k",
        "image_url": "i",
        "entities": [
            {"symbol": "TSLA", "sentiment_score": 0.123456789, "highlights": [{"highlight": "x"}]}
        ],
        "similar": [{"uuid": "s", "title": "st", "snippet": "long", "entities": [1]}],
    }
    result = compact_article(article)
    assert "keywords" not in result and "image_url" not in result
    assert result["entities"] == [
        {"symbol": "TSLA", "sentiment_score": 0.1235, "highlight_count": 1}
    ]
    assert result["similar"] == [{"uuid": "s", "title": "st"}]


@pytest.mark.parametrize(
    ("meta", "has_more", "next_page"),
    [
        ({"found": 140, "returned": 50, "limit": 50, "page": 1}, True, 2),
        ({"found": 90, "returned": 40, "limit": 50, "page": 2}, False, None),
        ({"found": 100, "returned": 50, "limit": 50, "page": 2}, False, None),
        ({"found": 99999, "returned": 50, "limit": 50, "page": 400}, False, None),
    ],
)
def test_add_pagination(meta, has_more, next_page):
    result = add_pagination({"meta": meta, "data": []})
    assert result["meta"]["has_more"] is has_more
    assert result["meta"]["next_page"] == next_page
