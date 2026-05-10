import time
import json

from google import genai

from config import GEMINI_API_KEY, GEMINI_MODEL, AI_DEBUG


class GeminiClient:
    def __init__(self, model=None, retries=2, timeout=20):
        self.model = model or GEMINI_MODEL
        self.retries = retries
        self.timeout = timeout

    def chat(self, messages, tools=None, stream=False):
        if not GEMINI_API_KEY:
            return {"status": "fail", "model_used": "gemini", "response": "GEMINI_API_KEY not set."}

        client = genai.Client(api_key=GEMINI_API_KEY)
        self._debug(f"[INFO] Gemini model: {self.model}")

        contents = self._to_gemini_contents(messages)

        last_err = None
        for _ in range(self.retries + 1):
            try:
                if stream:
                    stream_resp = client.models.generate_content(
                        model=self.model,
                        contents=contents,
                        config=self._to_gemini_config(tools),
                        stream=True,
                    )
                    return {
                        "status": "success",
                        "model_used": "gemini",
                        "response": self._stream_response(stream_resp),
                    }

                resp = client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=self._to_gemini_config(tools),
                )
                tool_calls = self._extract_tool_calls(resp)
                text = self._extract_text(resp)
                return {
                    "status": "success",
                    "model_used": "gemini",
                    "response": text,
                    "tool_calls": tool_calls,
                }
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                if "429" in msg or "quota" in msg.lower():
                    self._debug("[ERROR] Gemini quota exceeded -> switching")
                    return {"status": "fail", "model_used": "gemini", "response": msg}
                if "401" in msg or "403" in msg:
                    self._debug(f"[ERROR] Gemini auth error: {msg}")
                    return {"status": "fail", "model_used": "gemini", "response": msg}
                if "404" in msg or "not found" in msg.lower():
                    self._debug(f"[ERROR] Gemini model not found: {msg}")
                    return {"status": "fail", "model_used": "gemini", "response": msg}
                if "timeout" in msg.lower() or "timed out" in msg.lower() or "network" in msg.lower():
                    self._debug(f"[ERROR] Gemini network error: {msg}")
                    time.sleep(0.8)
                    continue
                self._debug(f"[ERROR] Gemini exception: {msg}")
                return {"status": "fail", "model_used": "gemini", "response": msg}

        return {"status": "fail", "model_used": "gemini", "response": str(last_err)}

    def _to_gemini_contents(self, messages):
        contents = []
        for msg in messages:
            role = msg.get("role")
            if role == "tool":
                name = msg.get("name")
                content = msg.get("content", "")
                tool_id = msg.get("tool_call_id")
                part = {"function_response": {"name": name, "response": {"result": content}}}
                if tool_id:
                    part["function_response"]["id"] = tool_id
                contents.append({"role": "user", "parts": [part]})
                continue

            text = msg.get("content", "")
            if role == "system":
                text = f"System: {text}"
            if role == "assistant":
                contents.append({"role": "model", "parts": [{"text": text}]})
            else:
                contents.append({"role": "user", "parts": [{"text": text}]})
        return contents

    def _to_gemini_tools(self, tools):
        decls = []
        for tool in tools:
            if tool.get("type") != "function":
                continue
            fn = tool.get("function", {})
            decls.append(
                {
                    "name": fn.get("name"),
                    "description": fn.get("description"),
                    "parameters": fn.get("parameters"),
                }
            )
        if not decls:
            return None
        return decls

    def _to_gemini_config(self, tools):
        if not tools:
            return None
        decls = self._to_gemini_tools(tools)
        if not decls:
            return None
        return {"tools": [{"function_declarations": decls}]}

    def _extract_text(self, resp):
        try:
            text = getattr(resp, "text", None)
            if text:
                return text
        except Exception:
            pass
        return None

    def _extract_tool_calls(self, resp):
        calls = []
        try:
            candidates = getattr(resp, "candidates", []) or []
            if not candidates:
                return calls
            parts = candidates[0].content.parts
            for part in parts:
                fc = getattr(part, "function_call", None)
                if not fc:
                    continue
                calls.append(
                    {
                        "id": getattr(fc, "id", None),
                        "type": "function",
                        "function": {
                            "name": fc.name,
                            "arguments": json.dumps(fc.args if hasattr(fc, "args") else {}),
                        },
                    }
                )
        except Exception:
            return []
        return calls

    def _stream_response(self, stream_resp):
        for chunk in stream_resp:
            try:
                text = chunk.text
                if text:
                    yield text
            except Exception:
                continue

    def _debug(self, text):
        if AI_DEBUG:
            print(text)
