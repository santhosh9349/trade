# marketaux-mcp

A [Model Context Protocol](https://modelcontextprotocol.io) server for the
[Marketaux API](https://www.marketaux.com/documentation): global financial news from 5,000+ sources
in 30+ languages, with entity-level sentiment, entity statistics and trending data.

## Tools

| Tool | Endpoint | Plan |
| --- | --- | --- |
| `get_news` | `GET /v1/news/all` | All |
| `get_similar_news` | `GET /v1/news/similar/{uuid}` | All |
| `get_news_by_uuid` | `GET /v1/news/uuid/{uuid}` | All |
| `list_news_sources` | `GET /v1/news/sources` | All |
| `search_entities` | `GET /v1/entity/search` | All |
| `list_entity_types` | `GET /v1/entity/type/list` | All |
| `list_industries` | `GET /v1/entity/industry/list` | All |
| `get_entity_stats_timeseries` | `GET /v1/entity/stats/intraday` | Standard+ |
| `get_entity_stats_aggregation` | `GET /v1/entity/stats/aggregation` | Standard+ |
| `get_trending_entities` | `GET /v1/entity/trending/aggregation` | Standard+ |
| `utc_now` | – (local helper for relative date windows) | – |

All tools are read-only. Every Marketaux filter is exposed. List parameters accept either a
comma-separated string or a JSON array.

**Resources:** `marketaux://reference/{countries,languages,search-syntax,plans,errors}`

**Prompts:** `ticker_news_digest`, `sentiment_movers`, `trending_now`

### Behaviour worth knowing

- **Compact output.** News tools return trimmed articles by default (no highlights, image URL or
  keywords; entity scores rounded). Pass `detail="full"` for the raw API article.
- **Pagination.** Paginated responses gain `meta.has_more` and `meta.next_page`.
- **Quota.** `api_usage` reports `usage_limit`, `usage_remaining`, `rate_limit` and
  `rate_remaining` when Marketaux sends the headers.
- **Validation.** Dates, sentiment ranges (-1..1), `limit * page <= 20,000` and incompatible sort
  options are checked locally, so mistakes don't cost API quota.
- **Errors.** API errors become tool errors with the Marketaux code and a plan/quota hint.
  429 and 5xx responses are retried with backoff. The token is never included in error text.

## Setup

```powershell
cd marketaux-mcp
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Get a free token at <https://www.marketaux.com/register>. The server reads `MARKETAUX_API_TOKEN`
from the environment, or from the nearest `.env` file (working directory upwards, then the
package's parents), so the repository-level `.env` works as-is.

### VS Code (`.vscode/mcp.json`)

```json
{
  "servers": {
    "marketaux": {
      "type": "stdio",
      "command": "${workspaceFolder}/marketaux-mcp/.venv/Scripts/python.exe",
      "args": ["-m", "marketaux_mcp"],
      "envFile": "${workspaceFolder}/.env"
    }
  }
}
```

### Claude Desktop / other clients

```json
{
  "mcpServers": {
    "marketaux": {
      "command": "C:\\path\\to\\marketaux-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "marketaux_mcp"],
      "env": { "MARKETAUX_API_TOKEN": "your-token" }
    }
  }
}
```

### HTTP transport

```powershell
.\.venv\Scripts\python.exe -m marketaux_mcp --transport streamable-http --host 127.0.0.1 --port 8000
```

## Development

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

Tests mock the HTTP layer and drive the server through a real in-memory MCP client session, so
they need no token and use no API quota.
