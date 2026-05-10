import json
import time
import requests

from config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, AI_DEBUG


class DeepSeekClient:
    def __init__(self, model=None, retries=2, timeout=20):
        self.model = model or DEEPSEEK_MODEL
        self.retries = retries
        self.timeout = timeout

    def _headers(self):
        return {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }

    def chat(self, messages, tools=None, tool_choice="auto", stream=False):
        if not DEEPSEEK_API_KEY:
            return {"status": "fail", "model_used": "deepseek", "response": "DEEPSEEK_API_KEY not set."}

        payload = {"model": self.model, "messages": messages, "temperature": 0.6}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice
        if stream:
            payload["stream"] = True

        last_err = None
        for _ in range(self.retries + 1):
            try:
                resp = requests.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers=self._headers(),
                    json=payload,
                    timeout=self.timeout,
                    stream=stream,
                )
                if resp.status_code >= 400:
                    msg = resp.text[:500]
                    self._debug(f"[ERROR] DeepSeek HTTP {resp.status_code}: {msg}")
                    if resp.status_code == 401:
                        self._debug("[ERROR] DeepSeek invalid API key")
                        return {
                            "status": "fail",
                            "model_used": "deepseek",
                            "response": "HTTP 401: Invalid API key.",
                        }
                    if resp.status_code in (404, 429):
                        return {
                            "status": "fail",
                            "model_used": "deepseek",
                            "response": f"HTTP {resp.status_code}: {msg}",
                        }
                    return {
                        "status": "fail",
                        "model_used": "deepseek",
                        "response": f"HTTP {resp.status_code}: {resp.text[:500]}",
                    }
                if stream:
                    return {
                        "status": "success",
                        "model_used": "deepseek",
                        "response": self._stream_response(resp),
                    }
                data = resp.json()
                msg = data["choices"][0]["message"]
                return {
                    "status": "success",
                    "model_used": "deepseek",
                    "response": msg.get("content"),
                    "tool_calls": msg.get("tool_calls", []),
                }
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_err = exc
                self._debug(f"[ERROR] DeepSeek network exception: {exc}")
                time.sleep(0.8)
                continue
            except Exception as exc:
                last_err = exc
                self._debug(f"[ERROR] DeepSeek exception: {exc}")
                return {"status": "fail", "model_used": "deepseek", "response": str(exc)}
        return {"status": "fail", "model_used": "deepseek", "response": str(last_err)}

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

    def _debug(self, text):
        if AI_DEBUG:
            print(text)
