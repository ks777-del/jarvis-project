import json
import requests

from config import OLLAMA_HOST, OLLAMA_MODEL
from startup import ensure_ollama_running


class LocalPhiModel:
    def __init__(self, host=None, model=None, timeout=5):
        self.host = (host or OLLAMA_HOST).rstrip("/")
        self.model = model or OLLAMA_MODEL
        self.timeout = min(timeout, 5)
        self.session = requests.Session()

    def chat(self, messages, stream=False):
        ensure_ollama_running()

        payload = {
            "model": self.model,
            "messages": self._normalize_messages(messages),
            "stream": stream,
            "options": {
                "temperature": 0.3,
                "num_predict": 256,
                "top_p": 0.9,
            },
        }

        try:
            resp = self.session.post(
                f"{self.host}/api/chat",
                json=payload,
                timeout=self.timeout,
                stream=stream,
            )
            if resp.status_code >= 400:
                return {
                    "status": "fail",
                    "model_used": "phi",
                    "response": f"Ollama HTTP {resp.status_code}",
                }

            if stream:
                return {
                    "status": "success",
                    "model_used": "phi",
                    "response": self._stream_response(resp),
                }

            data = resp.json()
            content = self._extract_content(data)
            return {"status": "success", "model_used": "phi", "response": content}
        except Exception as exc:
            return {"status": "fail", "model_used": "phi", "response": str(exc)}

    def _normalize_messages(self, messages):
        normalized = [
            {
                "role": "system",
                "content": "You are Jarvis. Reply in clean, short, useful plain text.",
            }
        ]

        for msg in messages or []:
            role = msg.get("role", "user")
            if role == "tool":
                role = "system"
            normalized.append(
                {
                    "role": role,
                    "content": str(msg.get("content", "")),
                }
            )

        return normalized

    def _extract_content(self, data):
        content = str(data.get("message", {}).get("content", "") or "").strip()
        if content:
            return content
        return str(data.get("response", "") or "").strip()

    def _stream_response(self, resp):
        for line in resp.iter_lines(decode_unicode=True):
            if not line:
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue
            content = data.get("message", {}).get("content") or data.get("response")
            if content:
                yield content
