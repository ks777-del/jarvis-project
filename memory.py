import json
import os
import time


class Memory:
    def __init__(self, file_path="memory.json", limit=200):
        self.file_path = file_path
        self.limit = limit
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.file_path):
            return []
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                cleaned = []
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    text = str(item.get("text", "")).strip()
                    if not text:
                        continue
                    tags = item.get("tags", [])
                    if not isinstance(tags, list):
                        tags = []
                    cleaned.append(
                        {
                            "text": text,
                            "tags": [str(tag).strip() for tag in tags if str(tag).strip()],
                            "ts": int(item.get("ts", time.time())),
                        }
                    )
                return cleaned[-self.limit :]
        except Exception:
            return []
        return []

    def _save(self):
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(self.data[-self.limit :], f, indent=2)
        except Exception:
            pass

    def remember_fact(self, text, tags=None):
        clean_text = str(text or "").strip()
        if not clean_text:
            return "Nothing to store."

        clean_tags = []
        for tag in tags or []:
            tag_text = str(tag).strip()
            if tag_text:
                clean_tags.append(tag_text)

        self.data.append(
            {
                "text": clean_text,
                "tags": clean_tags,
                "ts": int(time.time()),
            }
        )
        self.data = self.data[-self.limit :]
        self._save()
        return "Stored."

    def recall_facts(self, query):
        q = str(query or "").strip().lower()
        if not q:
            return [item["text"] for item in self.data[-5:]]

        matches = []
        for item in reversed(self.data):
            text = item.get("text", "")
            tags = " ".join(item.get("tags", []))
            if q in text.lower() or q in tags.lower():
                matches.append(text)
            if len(matches) >= 5:
                break
        return matches


def remember(text):
    return Memory().remember_fact(text)


def recall():
    return [item["text"] for item in Memory().data]
