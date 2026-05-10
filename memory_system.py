import json
import os
import time

from chat_memory import load_history, append_turn

LONG_TERM_FILE = "long_term_memory.json"


class MemorySystem:
    def __init__(self):
        pass

    def short_term(self, limit=10):
        return load_history(limit=limit)

    def append_short_term(self, role, content):
        append_turn(role, content)

    def _read_long_term(self):
        if not os.path.exists(LONG_TERM_FILE):
            return []
        try:
            with open(LONG_TERM_FILE, "r") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            return []
        return []

    def _write_long_term(self, items):
        with open(LONG_TERM_FILE, "w") as f:
            json.dump(items, f, indent=2)

    def remember_fact(self, text, tags=None):
        items = self._read_long_term()
        items.append(
            {
                "text": text,
                "tags": tags or [],
                "ts": int(time.time()),
            }
        )
        self._write_long_term(items)
        return "Saved to long-term memory."

    def recall_facts(self, query):
        items = self._read_long_term()
        q = query.lower().strip()
        matches = []
        for item in items:
            text = str(item.get("text", ""))
            tags = " ".join(item.get("tags", []))
            if q in text.lower() or q in tags.lower():
                matches.append(text)
        return matches[:5]
