import json
import os

CHAT_FILE = "chat_memory.json"


def _read_file():
    if not os.path.exists(CHAT_FILE):
        return []
    try:
        with open(CHAT_FILE, "r") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
    except Exception:
        return []
    return []


def load_history(limit=10):
    data = _read_file()
    items = []
    for item in data:
        if isinstance(item, dict) and "role" in item and "content" in item:
            items.append({"role": item["role"], "content": item["content"]})
    return items[-limit:]


def append_turn(role, content, limit=50):
    data = _read_file()
    if not isinstance(data, list):
        data = []
    data.append({"role": role, "content": content})
    data = data[-limit:]
    with open(CHAT_FILE, "w") as f:
        json.dump(data, f, indent=2)
