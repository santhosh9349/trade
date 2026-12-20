"""Static reference data from the Marketaux documentation."""

from __future__ import annotations

COUNTRIES = {
    "ar": "Argentina", "am": "Armenia", "au": "Australia", "at": "Austria", "by": "Belarus",
    "be": "Belgium", "bo": "Bolivia", "br": "Brazil", "bg": "Bulgaria", "ca": "Canada",
    "cl": "Chile", "cn": "China", "co": "Colombia", "hr": "Croatia", "cz": "Czechia",
    "ec": "Ecuador", "eg": "Egypt", "fr": "France", "de": "Germany", "gr": "Greece",
    "hn": "Honduras", "hk": "Hong Kong", "in": "India", "id": "Indonesia", "ir": "Iran",
    "ie": "Ireland", "il": "Israel", "it": "Italy", "jp": "Japan", "kr": "Korea",
    "mx": "Mexico", "nl": "Netherlands", "nz": "New Zealand", "ni": "Nicaragua",
    "pk": "Pakistan", "pa": "Panama", "pe": "Peru", "pl": "Poland", "pt": "Portugal",
    "qa": "Qatar", "ro": "Romania", "ru": "Russia", "sa": "Saudi Arabia", "za": "South Africa",
    "es": "Spain", "ch": "Switzerland", "sy": "Syria", "tw": "Taiwan", "th": "Thailand",
    "tr": "Turkey", "ua": "Ukraine", "gb": "United Kingdom", "us": "United States of America",
    "uy": "Uruguay", "ve": "Venezuela",
}  # fmt: skip

LANGUAGES = (
    "ar bg bn cs da de el en es et fa fi fr he hi hr hu id it ja ko lt multi nl no pl pt ro ru "
    "sk sv ta th tr uk vi zh"
).split()

ENTITY_TYPES = ["equity", "index", "etf", "mutualfund", "currency", "cryptocurrency"]

ENDPOINT_PLANS = {
    "get_news": "All plans",
    "get_similar_news": "All plans",
    "get_news_by_uuid": "All plans",
    "search_entities": "All plans",
    "list_entity_types": "All plans",
    "list_industries": "All plans",
    "list_news_sources": "All plans",
    "get_entity_stats_timeseries": "Standard and above",
    "get_entity_stats_aggregation": "Standard and above",
    "get_trending_entities": "Standard and above",
}

INTERVAL_MAX_WINDOW = {
    "minute": "7 days",
    "hour": "1 month",
    "day": "3 years",
    "week": "5 years",
    "month": "5 years",
    "quarter": "10 years",
    "year": "10 years",
}

SEARCH_SYNTAX = """\
The `search` parameter queries the full article text and title.

  +      AND operation            apple + iphone
  |      OR operation             tesla | rivian
  -      negates a single token   "ipo" -nyse
  "..."  exact phrase             "interest rate"
  *      prefix query (at end)    crypto*
  ( )    precedence               (apple | microsoft) + earnings
  \\      escape a literal operator character

Examples
  "ipo" -nyse                      must mention "ipo", must not mention NYSE
  (fed | "central bank") + rates   Fed or central bank, together with rates
  bitcoin + (etf | spot)           bitcoin with ETF or spot

When `search` is used the default sort becomes `relevance_score`.
"""

ERRORS = {
    "malformed_parameters": (400, "Validation of parameters failed."),
    "invalid_api_token": (401, "Invalid API token."),
    "usage_limit_reached": (402, "Usage limit of your plan has been reached."),
    "endpoint_access_restricted": (403, "Endpoint not available on your plan."),
    "resource_not_found": (404, "Resource could not be found."),
    "invalid_api_endpoint": (404, "API route does not exist."),
    "rate_limit_reached": (429, "Too many requests in the past 60 seconds."),
    "server_error": (500, "A server error occurred."),
    "maintenance_mode": (503, "The service is under maintenance."),
}
