import json
import time
import requests

from config import GROQ_API_KEY, GROQ_MODEL, AI_DEBUG


class GroqClient:
    def __init__(self, model=None, retries=2, timeout=20):
        self.model = model or GROQ_MODEL
        self.retries = retries
        self.timeout = timeout

    def _headers(self):
        return {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

    def chat(self, messages, tools=None, tool_choice="auto", stream=False):
        if not GROQ_API_KEY:
            return {"status": "fail", "model_used": "groq", "response": "GROQ_API_KEY not set."}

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
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=self._headers(),
                    json=payload,
                    timeout=self.timeout,
                    stream=stream,
                )
                if resp.status_code >= 400:
                    msg = resp.text[:500]
                    self._debug(f"[ERROR] Groq HTTP {resp.status_code}: {msg}")
                    if resp.status_code in (401, 404, 429):
                        return {
                            "status": "fail",
                            "model_used": "groq",
                            "response": f"HTTP {resp.status_code}: {msg}",
                        }
                    if "decommissioned" in msg.lower() or "model_decommissioned" in msg.lower():
                        self._debug("[ERROR] Groq model deprecated -> switching")
                        return {
                            "status": "fail",
                            "model_used": "groq",
                            "response": msg,
                        }
                    return {
                        "status": "fail",
                        "model_used": "groq",
                        "response": f"HTTP {resp.status_code}: {resp.text[:500]}",
                    }
                if stream:
                    return {
                        "status": "success",
                        "model_used": "groq",
                        "response": self._stream_response(resp),
                    }
                data = resp.json()
                msg = data["choices"][0]["message"]
                return {
                    "status": "success",
                    "model_used": "groq",
                    "response": msg.get("content"),
                    "tool_calls": msg.get("tool_calls", []),
                }
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_err = exc
                self._debug(f"[ERROR] Groq network exception: {exc}")
                time.sleep(0.8)
                continue
            except Exception as exc:
                last_err = exc
                self._debug(f"[ERROR] Groq exception: {exc}")
                return {"status": "fail", "model_used": "groq", "response": str(exc)}
        return {"status": "fail", "model_used": "groq", "response": str(last_err)}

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
