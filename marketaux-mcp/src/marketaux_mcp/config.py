"""Configuration: API token discovery."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values

TOKEN_ENV_VAR = "MARKETAUX_API_TOKEN"
BASE_URL = "https://api.marketaux.com/v1"


def _candidate_env_files() -> list[Path]:
    """`.env` files in the working directory and the package's ancestors, nearest first."""
    seen: list[Path] = []
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        for directory in (start, *start.parents):
            candidate = directory / ".env"
            if candidate not in seen:
                seen.append(candidate)
    return seen


def load_api_token() -> str | None:
    """Return the API token from the environment, falling back to the nearest `.env` file."""
    token = os.environ.get(TOKEN_ENV_VAR, "").strip()
    if token:
        return token
    for env_file in _candidate_env_files():
        if env_file.is_file():
            value = (dotenv_values(env_file).get(TOKEN_ENV_VAR) or "").strip()
            if value:
                return value
    return None
