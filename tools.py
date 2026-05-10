import datetime
import psutil

from utils import get_weather, get_news, get_live_context
from translator import translate_to_english


def tool_live_search(query):
    return get_live_context(query) or "No live results found."


def tool_weather(city):
    return get_weather(city)


def tool_news():
    headlines = get_news()
    if not headlines:
        return "No news found."
    return " | ".join(headlines)


def tool_translate(text):
    translated, lang = translate_to_english(text)
    if lang != "en":
        return f"Translation (from {lang}): {translated}"
    return f"Already in English: {translated}"


def tool_system_status():
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage("/").percent
    return f"CPU {cpu}%, RAM {ram}%, Disk {disk}%"


def tool_time_now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


TOOL_REGISTRY = {
    "live_search": {
        "fn": tool_live_search,
        "description": "Get live web info for a query.",
        "schema": {"type": "object", "properties": {"query": {"type": "string"}}},
    },
    "weather": {
        "fn": tool_weather,
        "description": "Get current weather for a city.",
        "schema": {"type": "object", "properties": {"city": {"type": "string"}}},
    },
    "news": {
        "fn": tool_news,
        "description": "Get top headlines.",
        "schema": {"type": "object", "properties": {}},
    },
    "translate": {
        "fn": tool_translate,
        "description": "Translate to English if needed.",
        "schema": {"type": "object", "properties": {"text": {"type": "string"}}},
    },
    "system_status": {
        "fn": tool_system_status,
        "description": "Get CPU, RAM, Disk usage.",
        "schema": {"type": "object", "properties": {}},
    },
    "time_now": {
        "fn": tool_time_now,
        "description": "Get current local time.",
        "schema": {"type": "object", "properties": {}},
    },
}
