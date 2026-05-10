import re
from typing import Callable, Dict, Optional

ProgressCallback = Optional[Callable[[Dict[str, object]], None]]

PPT_TERMS = (
    "ppt",
    "powerpoint",
    "presentation",
    "slides",
    "deck",
    "प्रेजेंटेशन",
    "स्लाइड",
    "प्रस्तुति",
    "presentacion",
    "presentación",
    "diapositivas",
    "presentatione",
    "présentation",
)

ACTION_TERMS = (
    "create",
    "make",
    "generate",
    "design",
    "build",
    "prepare",
    "draft",
    "banado",
    "banao",
    "bana do",
    "bna do",
    "create karo",
)


def detect_ppt_request(query: str) -> bool:
    q = str(query or "").strip().lower()
    if not q:
        return False
    return any(term in q for term in PPT_TERMS) and any(term in q for term in ACTION_TERMS)


def generate_ppt_from_query(query: str) -> Dict[str, object]:
    return _run_generation(query, progress_callback=None)


def generate_ppt_from_query_with_progress(query: str, progress_callback: ProgressCallback) -> Dict[str, object]:
    return _run_generation(query, progress_callback=progress_callback)


def extract_ppt_intent(query: str) -> Dict[str, object]:
    raw = str(query or "").strip()
    lowered = raw.lower()
    topic = _extract_topic(raw)
    style = "modern"
    if "business" in lowered or "investor" in lowered:
        style = "business"
    elif "student" in lowered or "education" in lowered or "school" in lowered:
        style = "education"
    elif "futuristic" in lowered or "innovation" in lowered:
        style = "futuristic"
    elif "dark" in lowered:
        style = "dark"

    slide_count = 10
    explicit = re.search(r"(\d+)\s*(?:slides?|pages?)", lowered)
    if explicit:
        slide_count = max(8, min(int(explicit.group(1)), 14))

    return {"topic": topic or "General Topic", "style": style, "slide_count": slide_count}


def _run_generation(query: str, progress_callback: ProgressCallback) -> Dict[str, object]:
    try:
        from modules.ppt_generator import CanvaPPTGenerationEngine

        engine = CanvaPPTGenerationEngine()
        result = engine.generate(query, progress_callback=progress_callback)
        if result.get("success"):
            return {
                "status": "success",
                "message": result.get("message", "Presentation ready"),
                "file_path": result.get("file", ""),
                "download_url": result.get("download_url", ""),
            }
        return {"status": "error", "message": result.get("message", "PPT generation failed.")}
    except ModuleNotFoundError as exc:
        return {
            "status": "error",
            "message": f"PPT generation dependencies are missing: {exc}. Run dependency installer and retry.",
        }
    except Exception as exc:
        return {"status": "error", "message": f"PPT generation failed: {exc}"}


def _extract_topic(text: str) -> str:
    lowered = text.lower()
    subject_match = re.search(r"(.+?)\s+ke bare mein", lowered, flags=re.IGNORECASE)
    if subject_match:
        return _clean_topic(subject_match.group(1))

    patterns = [
        r"(?:on|about|for|regarding)\s+(.+?)(?:\s+for\s+.+)?$",
        r"(?:की|के बारे में|par|pe|पर)\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered, flags=re.IGNORECASE)
        if match:
            return _clean_topic(match.group(1).strip(" .,:;!?"))

    cleaned = re.sub(
        r"\b(?:create|make|generate|design|build|prepare|draft|ppt|powerpoint|presentation|slides|deck|about|on|for|bna do|bana do|banado|banao)\b",
        "",
        lowered,
        flags=re.IGNORECASE,
    )
    return _clean_topic(cleaned)


def _clean_topic(value: str) -> str:
    value = re.sub(r"\b(?:in|with)\s+(?:modern|business|education|futuristic|dark)\b", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\b(?:style|theme|slides?|pages?)\b", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\b(?:ke bare mein|bare mein|par|pe|for students|for investors)\b", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\b\d+\b", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+", " ", value).strip(" .,:;!?-")
    return value.title()[:100]
