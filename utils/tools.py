"""Tools available to all subagents."""

import json
from pathlib import Path
from typing import Literal

from langchain_core.tools import tool

CATALOG_PATH = Path(__file__).parent / "catalog.json"
CATALOG = json.loads(CATALOG_PATH.read_text())
CATALOG_BY_ID = {api["id"]: api for api in CATALOG}

API_BASE_URL = "https://api.example.com"


# ----------------------------------------------------------------------------
# Catalog tools
# ----------------------------------------------------------------------------

@tool
def search_catalog(query: str) -> list[dict]:
    """Search the API catalog by free-text query.

    Matches against id, name, category, product_family, description, and
    when_to_use. Returns the matching API records (id, name, category,
    description, tier, product_family).
    """
    q = query.lower().strip()
    if not q:
        return []
    hits = []
    for api in CATALOG:
        haystack = " ".join([
            api["id"], api["name"], api["category"], api["product_family"],
            api["description"], api["when_to_use"],
        ]).lower()
        if all(term in haystack for term in q.split()):
            hits.append({
                "id": api["id"],
                "name": api["name"],
                "category": api["category"],
                "description": api["description"],
                "tier": api["tier"],
                "product_family": api["product_family"],
            })
    return hits


@tool
def get_api_detail(api_id: str) -> dict:
    """Return the full catalog record for an API id, including prerequisites and a sample request."""
    api = CATALOG_BY_ID.get(api_id)
    if api is None:
        raise ValueError(f"Unknown api_id '{api_id}'. Use search_catalog to discover valid ids.")
    return api


@tool
def generate_snippet(api_id: str, language: str = "http") -> str:
    """Return a starter code snippet for an API. Supported languages: http, curl, python."""
    api = CATALOG_BY_ID.get(api_id)
    if api is None:
        raise ValueError(f"Unknown api_id '{api_id}'.")
    raw = api["sample_request"]
    lang = language.lower()
    if lang in ("http", "raw"):
        return raw
    if lang == "curl":
        return _http_to_curl(raw)
    if lang == "python":
        return _http_to_python(raw)
    raise ValueError(f"Unsupported language '{language}'. Use one of: http, curl, python.")


# ----------------------------------------------------------------------------
# Mock app / subscription / credential tools (hardcoded stubs)
# ----------------------------------------------------------------------------

@tool
def create_app(name: str) -> dict:
    """Register a new marketplace application (MOCK)."""
    if not name or not name.strip():
        raise ValueError("App name must be non-empty.")
    return {
        "app_id": "app_demo_001",
        "name": name,
        "status": "created",
        "_mock": True,
    }


@tool
def request_credentials(app_id: str, env: Literal["sandbox", "production"]) -> dict:
    """Issue OAuth client credentials for an app and environment (MOCK)."""
    if env not in ("sandbox", "production"):
        raise ValueError("env must be 'sandbox' or 'production'.")
    return {
        "app_id": app_id,
        "env": env,
        "client_id": f"cc_{env}_demo_id",
        "client_secret": f"cc_{env}_demo_secret_REPLACE_ME",
        "token_url": f"{API_BASE_URL}/oauth/token",
        "_mock": True,
    }


@tool
def subscribe_apis(app_id: str, api_ids: list[str]) -> dict:
    """Subscribe an app to a list of catalog API ids (MOCK)."""
    unknown = [aid for aid in api_ids if aid not in CATALOG_BY_ID]
    if unknown:
        raise ValueError(f"Unknown api_ids: {unknown}")
    return {
        "app_id": app_id,
        "subscribed": api_ids,
        "status": "active",
        "_mock": True,
    }


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def _http_to_curl(raw: str) -> str:
    lines = raw.splitlines()
    if not lines:
        return ""
    method, _, path = lines[0].partition(" ")
    headers, body_lines = [], []
    in_body = False
    for line in lines[1:]:
        if not line.strip():
            in_body = True
            continue
        if in_body:
            body_lines.append(line)
        elif ":" in line:
            headers.append(line.strip())
    parts = [f"curl -X {method} '{API_BASE_URL}{path}'"]
    parts += [f"  -H '{h}'" for h in headers]
    if body_lines:
        body = "\n".join(body_lines)
        parts.append(f"  -d '{body}'")
    return " \\\n".join(parts)


def _http_to_python(raw: str) -> str:
    lines = raw.splitlines()
    method, _, path = lines[0].partition(" ")
    return (
        "import httpx\n"
        f"resp = httpx.{method.lower()}(\n"
        f"    '{API_BASE_URL}{path}',\n"
        "    headers={'Authorization': f'Bearer {access_token}'},\n"
        "    json=payload,\n"
        ")\n"
        "resp.raise_for_status()\n"
        "print(resp.json())\n"
    )
