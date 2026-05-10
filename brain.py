import queue
import threading
import time
from typing import Dict, List, Optional, Union

import requests

from internet_checker import is_internet_available
from local_model import LocalPhiModel



class Brain:
    """Hybrid brain with DDG priority + Phi fallback."""

    FACTUAL_HINTS = (
        "who",
        "what",
        "when",
        "where",
        "news",
        "latest",
        "current",
        "real-time",
        "realtime",
    )

    def __init__(self):
        self.phi = LocalPhiModel(timeout=5)
        self.gemini = self._safe_client("gemini")
        self.groq = self._safe_client("groq")
        self.deepseek = self._safe_client("deepseek")

        self.ddg_wait = 2.5
        self.total_wait = 5.0
        self.phi_delay = 0.5
        self.max_output_chars = 500

    def chat(self, query: Union[str, List[Dict]], tools=None, stream=False, provider=None):
        if isinstance(query, list):
            return self._chat_messages(query, tools=tools, stream=stream, provider=provider)

        text_query = str(query or "").strip()
        if not text_query:
            return "I couldn't find a good answer."

        forced_provider = provider or self._detect_provider(text_query)
        if forced_provider:
            cleaned = self._strip_provider_phrase(text_query, forced_provider)
            result = self._call_explicit_provider(
                forced_provider,
                [{"role": "user", "content": cleaned or text_query}],
                tools=tools,
                stream=stream,
            )
            return self._best_text_from_result(result)

        return self._hybrid_answer(text_query)

    def _chat_messages(self, messages, tools=None, stream=False, provider=None):
        latest_text = self._latest_user_text(messages)
        forced_provider = provider or self._detect_provider(latest_text)
        routed_messages = self._prepare_messages(messages, forced_provider)

        if forced_provider:
            result = self._call_explicit_provider(
                forced_provider,
                routed_messages,
                tools=tools,
                stream=stream,
            )
            return self._normalize_result(result)

        result = self.phi.chat(routed_messages, stream=stream)
        return self._normalize_result(result)

    def _hybrid_answer(self, query: str) -> str:
        if not is_internet_available(timeout=1.5):
            phi_text = self._phi_text(query)
            if self._is_valid_answer(phi_text):
                print("Answer source: PHI")
                return phi_text
            return "I couldn't find a good answer."

        result_queue: queue.Queue = queue.Queue()
        stop_event = threading.Event()

        ddg_thread = threading.Thread(
            target=self._ddg_worker,
            args=(query, result_queue, stop_event),
            daemon=True,
        )
        phi_thread = threading.Thread(
            target=self._phi_worker,
            args=(query, result_queue, stop_event, self.phi_delay),
            daemon=True,
        )

        ddg_thread.start()
        phi_thread.start()

        prefer_ddg = self._should_prioritize_ddg(query)
        start = time.time()
        hard_deadline = start + self.total_wait
        ddg_deadline = start + self.ddg_wait

        phi_candidate = ""
        ddg_candidate = ""

        while time.time() < hard_deadline:
            now = time.time()
            item = self._read_queue_item(result_queue, timeout=0.1)

            if item:
                source = item.get("source")
                text = item.get("text", "")
                valid = bool(item.get("valid"))

                if source == "ddg" and valid:
                    if prefer_ddg:
                        stop_event.set()
                        print("Answer source: DDG")
                        return text
                    if not ddg_candidate:
                        ddg_candidate = text

                if source == "phi" and valid:
                    if not phi_candidate:
                        phi_candidate = text
                    if not prefer_ddg:
                        stop_event.set()
                        print("Answer source: PHI")
                        return text

            if prefer_ddg and now >= ddg_deadline:
                if phi_candidate:
                    stop_event.set()
                    print("Answer source: PHI")
                    return phi_candidate
                if ddg_candidate:
                    stop_event.set()
                    print("Answer source: DDG")
                    return ddg_candidate

            if not prefer_ddg and ddg_candidate:
                # If Phi is not ready quickly, allow DDG fallback before hard timeout.
                if now - start >= 2.0:
                    stop_event.set()
                    print("Answer source: DDG")
                    return ddg_candidate

        stop_event.set()

        if phi_candidate:
            print("Answer source: PHI")
            return phi_candidate
        if ddg_candidate:
            print("Answer source: DDG")
            return ddg_candidate

        return "I couldn't find a good answer."

    def _ddg_worker(self, query, result_queue, stop_event):
        if stop_event.is_set():
            return
        text = self._duckduckgo_text(query)
        result_queue.put({"source": "ddg", "text": text, "valid": self._is_valid_ddg(text)})

    def _phi_worker(self, query, result_queue, stop_event, delay):
        if delay > 0:
            time.sleep(delay)
        if stop_event.is_set():
            return
        text = self._phi_text(query)
        result_queue.put({"source": "phi", "text": text, "valid": self._is_valid_answer(text)})

    def _read_queue_item(self, result_queue, timeout=0.1):
        try:
            return result_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def _duckduckgo_text(self, query: str) -> str:
        try:
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_redirect": 1,
                "no_html": 1,
            }
            res = requests.get(url, params=params, timeout=5)
            data = res.json()

            if data.get("AbstractText"):
                return self._limit(self._clean(data["AbstractText"]))

            if data.get("RelatedTopics"):
                for topic in data["RelatedTopics"]:
                    if isinstance(topic, dict) and topic.get("Text"):
                        return self._limit(self._clean(topic["Text"]))

            return ""
        except Exception:
            return ""

    def _phi_text(self, query: str) -> str:
        result = self.phi.chat(
            [
                {
                    "role": "system",
                    "content": "You are Jarvis. Reply in short, clean, useful text only.",
                },
                {"role": "user", "content": query},
            ],
            stream=False,
        )
        return self._limit(self._clean(self._extract_response_text(result)))

    def _should_prioritize_ddg(self, query: str) -> bool:
        lowered = query.lower().strip()
        if any(word in lowered for word in self.FACTUAL_HINTS):
            return True

        words = lowered.split()
        factual_starters = {"who", "what", "when", "where", "which"}
        if words and words[0] in factual_starters:
            return True

        if " is " in lowered and len(words) <= 8:
            return True

        return False

    def _is_valid_ddg(self, text: str) -> bool:
        clean = self._clean(text)
        if not clean:
            return False
        lowered = clean.lower()
        if "no result" in lowered or "failed" in lowered or "error" in lowered:
            return False
        return True

    def _call_explicit_provider(self, provider, messages, tools=None, stream=False):
        try:
            if provider == "gemini":
                if self.gemini is None:
                    raise RuntimeError("Gemini client is unavailable.")
                result = self.gemini.chat(messages, tools=tools, stream=stream)
            elif provider == "groq":
                if self.groq is None:
                    raise RuntimeError("Groq client is unavailable.")
                result = self.groq.chat(messages, tools=tools, stream=stream)
            elif provider == "deepseek":
                if self.deepseek is None:
                    raise RuntimeError("DeepSeek client is unavailable.")
                result = self.deepseek.chat(messages, tools=tools, stream=stream)
            else:
                result = {"status": "fail", "response": "Unknown provider."}
        except Exception as exc:
            result = {"status": "fail", "response": str(exc)}

        if self._is_success_result(result):
            return result

        return self.phi.chat(messages, stream=stream)

    def _detect_provider(self, text: str) -> Optional[str]:
        lowered = str(text or "").lower()
        if "use gemini" in lowered:
            return "gemini"
        if "use groq" in lowered:
            return "groq"
        if "use deepseek" in lowered:
            return "deepseek"
        return None

    def _strip_provider_phrase(self, text: str, provider: Optional[str]) -> str:
        if not provider:
            return text

        markers = {
            "gemini": ["use gemini", "gemini:"],
            "groq": ["use groq", "groq:"],
            "deepseek": ["use deepseek", "deepseek:"],
        }.get(provider, [])

        cleaned = text
        lowered = cleaned.lower()

        for marker in markers:
            idx = lowered.find(marker)
            if idx != -1:
                end = idx + len(marker)
                cleaned = (cleaned[:idx] + " " + cleaned[end:]).strip(" :,-")
                lowered = cleaned.lower()

        return cleaned.strip()

    def _latest_user_text(self, messages) -> str:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return str(msg.get("content", ""))
        return ""

    def _prepare_messages(self, messages, provider):
        if not provider:
            return messages

        prepared = []
        for msg in messages:
            if msg.get("role") != "user":
                prepared.append(msg)
                continue
            content = str(msg.get("content", ""))
            prepared.append({**msg, "content": self._strip_provider_phrase(content, provider)})
        return prepared

    def _is_success_result(self, result) -> bool:
        if not isinstance(result, dict):
            return False
        if result.get("status") != "success":
            return False
        return bool(self._extract_response_text(result))

    def _normalize_result(self, result):
        text = self._extract_response_text(result)
        clean = self._clean(text)
        if not clean:
            clean = "I couldn't find a good answer."
        return {"content": self._limit(clean), "tool_calls": result.get("tool_calls", []) if isinstance(result, dict) else []}

    def _best_text_from_result(self, result) -> str:
        text = self._limit(self._clean(self._extract_response_text(result)))
        return text or "I couldn't find a good answer."

    def _extract_response_text(self, result) -> str:
        if not result:
            return ""
        if isinstance(result, str):
            return result
        if isinstance(result, dict):
            response = result.get("response")
            if isinstance(response, str):
                return response
            if response is not None and not isinstance(response, str):
                try:
                    return "".join(part for part in response)
                except Exception:
                    return str(response)
            content = result.get("content")
            if isinstance(content, str):
                return content
        return ""

    def _is_valid_answer(self, text: str) -> bool:
        clean = self._clean(text)
        if not clean:
            return False

        lowered = clean.lower()
        blocked = ["no result", "failed", "error", "none", "null"]
        return not any(token in lowered for token in blocked)

    def _clean(self, text: str) -> str:
        content = str(text or "").strip()
        if not content:
            return ""
        return " ".join(content.split())

    def _limit(self, text: str) -> str:
        clean = self._clean(text)
        if len(clean) <= self.max_output_chars:
            return clean
        clipped = clean[: self.max_output_chars - 3].rsplit(" ", 1)[0]
        return (clipped or clean[: self.max_output_chars - 3]) + "..."

    def _safe_client(self, name):
        try:
            if name == "gemini":
                from gemini_client import GeminiClient

                return GeminiClient(timeout=20)
            if name == "groq":
                from groq_client import GroqClient

                return GroqClient(timeout=20)
            if name == "deepseek":
                from deepseek_client import DeepSeekClient

                return DeepSeekClient(timeout=20)
        except Exception:
            return None
        return None


brain = Brain()
