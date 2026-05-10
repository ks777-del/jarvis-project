import json
import time
import requests

from config import OPENAI_API_KEY, OPENAI_MODEL


class OpenAIClient:
    def __init__(self, model=None, retries=2, timeout=20):
        self.model = model or OPENAI_MODEL
        self.retries = retries
        self.timeout = timeout

    def _headers(self):
        return {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }

    def _post(self, payload, stream=False):
        return requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=self._headers(),
            json=payload,
            timeout=self.timeout,
            stream=stream,
        )

    def chat(self, messages, tools=None, tool_choice="auto", stream=False):
        if not OPENAI_API_KEY:
            return {"status": "fail", "model_used": "openai", "response": "OPENAI_API_KEY not set."}

        payload = {"model": self.model, "messages": messages, "temperature": 0.6}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice
        if stream:
            payload["stream"] = True

        last_err = None
        for _ in range(self.retries + 1):
            try:
                resp = self._post(payload, stream=stream)
                resp.raise_for_status()
                if stream:
                    return {
                        "status": "success",
                        "model_used": "openai",
                        "response": self._stream_response(resp),
                    }
                data = resp.json()
                msg = data["choices"][0]["message"]
                return {
                    "status": "success",
                    "model_used": "openai",
                    "response": msg.get("content"),
                    "tool_calls": msg.get("tool_calls", []),
                }
            except Exception as exc:
                last_err = exc
                time.sleep(0.8)
                continue
        return {"status": "fail", "model_used": "openai", "response": str(last_err)}

    def _stream_response(self, resp):
        for line in resp.iter_lines(decode_unicode=True):
            if not line:
                continue
            if line.startswith("data: "):
                data = line[len("data: ") :]
                if data.strip() == "[DONE]":
                    break
                try:
                    payload = json.loads(data)
                    delta = payload["choices"][0]["delta"]
                    text = delta.get("content")
                    if text:
                        yield text
                except Exception:
                    continue
