import json
import requests
from config import WEATHER_API_KEY, NEWS_API_KEY, SEARCH_API_KEY
from mcp_client import get_mcp_client

def get_weather(city):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    data = requests.get(url).json()

    return f"{data['main']['temp']}°C, {data['weather'][0]['description']}"

def get_news():
    url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={NEWS_API_KEY}"
    data = requests.get(url).json()

    articles = data['articles'][:5]
    return [a['title'] for a in articles]


def _format_search_results(items):
    lines = []
    for item in items[:3]:
        title = item.get("title") or "Untitled"
        snippet = item.get("snippet") or item.get("description") or ""
        line = f"{title} - {snippet}".strip()
        lines.append(line)
    return " | ".join(lines)


def search_api_search(query):
    url = "https://www.searchapi.io/api/v1/search"
    headers = {"Authorization": f"Bearer {SEARCH_API_KEY}"}
    params = {"engine": "google", "q": query}

    resp = requests.get(url, headers=headers, params=params, timeout=15)
    if resp.status_code == 401:
        params["api_key"] = SEARCH_API_KEY
        resp = requests.get(url, params=params, timeout=15)

    resp.raise_for_status()
    data = resp.json()

    results = data.get("organic_results", []) or data.get("results", [])
    if not results:
        return None

    return _format_search_results(results)


def mcp_search(query):
    client = get_mcp_client()
    tools_result = client.list_tools() or {}
    tools = tools_result.get("tools", []) if isinstance(tools_result, dict) else []
    if not tools:
        return None

    preferred = ["google_search_light", "google_news_light", "google_ai_mode"]
    chosen = None
    for pref in preferred:
        for tool in tools:
            if tool.get("name") == pref:
                chosen = tool
                break
        if chosen:
            break
    if chosen is None:
        for tool in tools:
            name = tool.get("name", "")
            if "search" in name.lower():
                chosen = tool
                break
    if chosen is None:
        chosen = tools[0]

    tool_name = chosen.get("name")
    schema = chosen.get("inputSchema", {}) or {}
    props = (schema.get("properties") or {}) if isinstance(schema, dict) else {}

    arg_key = None
    for key in ["q", "query", "search", "text"]:
        if key in props:
            arg_key = key
            break
    if arg_key is None:
        arg_key = "query"

    args = {arg_key: query}
    if tool_name == "google_search_light":
        args["num"] = 3
        args["gl"] = "in"
    if tool_name == "google_news_light":
        args["gl"] = "in"
    result = client.call_tool(tool_name, args) or {}
    content = result.get("content") if isinstance(result, dict) else None

    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        combined = " ".join(t for t in text_parts if t).strip()
        if combined:
            try:
                parsed = json.loads(combined)
                results = parsed.get("organic_results", []) or parsed.get("results", [])
                if results:
                    return _format_search_results(results)
            except Exception:
                return combined
        return None

    if isinstance(content, str):
        return content.strip() or None

    return None


def get_live_context(query):
    try:
        result = mcp_search(query)
        if result:
            return result
    except Exception:
        pass

    try:
        return search_api_search(query)
    except Exception:
        return None
