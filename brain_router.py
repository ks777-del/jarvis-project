from gemini_client import GeminiClient
from groq_client import GroqClient
from deepseek_client import DeepSeekClient
from local_model import LocalPhiModel
from config import AI_DEBUG


class BrainRouter:
    def __init__(self):
        self.gemini = GeminiClient()
        self.groq = GroqClient()
        self.deepseek = DeepSeekClient()
        self.phi = LocalPhiModel()

    def chat(self, messages, tools=None, stream=False, provider=None):
        selected = provider or self._detect_provider(messages)
        routed_messages = self._prepare_messages(messages, selected)
        if selected == "gemini":
            return self._with_phi_fallback(
                self.gemini.chat(routed_messages, tools=tools, stream=stream),
                routed_messages,
                stream,
            )
        if selected == "groq":
            return self._with_phi_fallback(
                self.groq.chat(routed_messages, tools=tools, stream=stream),
                routed_messages,
                stream,
            )
        if selected == "deepseek":
            return self._with_phi_fallback(
                self.deepseek.chat(routed_messages, tools=tools, stream=stream),
                routed_messages,
                stream,
            )
        return self.phi.chat(routed_messages, stream=stream)

    def _with_phi_fallback(self, result, messages, stream):
        if result.get("status") == "success" and result.get("response"):
            return result
        self._debug(result.get("response", "Provider failed, falling back to phi."))
        return self.phi.chat(messages, stream=stream)

    def _detect_provider(self, messages):
        text = self._latest_user_text(messages).lower()
        if text.startswith("use gemini:") or text.startswith("gemini:") or " use gemini:" in text:
            return "gemini"
        if text.startswith("use groq:") or text.startswith("groq:") or " use groq:" in text:
            return "groq"
        if text.startswith("use deepseek:") or text.startswith("deepseek:") or " use deepseek:" in text:
            return "deepseek"
        return "phi"

    def _latest_user_text(self, messages):
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return str(msg.get("content", ""))
        return ""

    def _prepare_messages(self, messages, provider):
        prepared = []
        for msg in messages:
            if msg.get("role") != "user":
                prepared.append(msg)
                continue
            content = str(msg.get("content", ""))
            prepared.append({**msg, "content": self._strip_provider_prefix(content, provider)})
        return prepared

    def _strip_provider_prefix(self, text, provider):
        prefix_map = {
            "gemini": ("use gemini:", "gemini:"),
            "groq": ("use groq:", "groq:"),
            "deepseek": ("use deepseek:", "deepseek:"),
        }
        for prefix in prefix_map.get(provider, ()):
            if text.lower().startswith(prefix):
                return text[len(prefix):].strip()
        return text

    def _debug(self, text):
        if AI_DEBUG:
            print(text)
