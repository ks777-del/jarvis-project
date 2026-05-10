import os
import subprocess
import time

import pyautogui
import pygetwindow as gw
import requests

from config import OLLAMA_HOST, OLLAMA_MODEL
from startup import ensure_ollama_running
from stop_controller import clear_stop, is_stop_requested
from stop_actions import stop_everything
from window_control import close_window, minimize_window


FACTUAL_HINTS = ("who is", "what is", "latest", "news", "information about")
DEBUG = False
LONG_ANSWER_HINTS = ("explain", "tell me more", "details", "in depth")
UNCLEAR_INPUTS = {"how", "why", "what", "who", "when", "where", "which", "huh", "hmm"}


def ask_phi(prompt):
    if is_stop_requested():
        return ""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "options": {"num_predict": 768, "temperature": 0.4},
    }

    for _ in range(3):
        ensure_ollama_running()
        try:
            response = requests.post(
                f"{OLLAMA_HOST.rstrip('/')}/api/chat",
                json=payload,
                timeout=45,
            )
            response.raise_for_status()
            if is_stop_requested():
                return ""
            data = response.json()
            clean = _clean_response_text(data.get("message", {}).get("content", ""))
            if DEBUG:
                print("[DEBUG] Response received:", clean)
            return clean
        except Exception:
            time.sleep(1)
    return ""


def search_ddg(query):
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
            return data["AbstractText"]

        if data.get("RelatedTopics"):
            for topic in data["RelatedTopics"]:
                if isinstance(topic, dict) and topic.get("Text"):
                    return topic["Text"]

        return "I couldn't find a good answer."
    except Exception:
        return "Search failed"


def ask_search(query):
    if is_stop_requested():
        return ""
    result = search_ddg(query)
    if is_stop_requested():
        return ""
    if result == "Search failed":
        return ""
    clean = _clean_response_text(result)
    if DEBUG:
        print("[DEBUG] Response received:", clean)
    return clean


def handle_system_commands(command):
    lowered = command.lower().strip()

    if lowered in {"stop", "stop now", "stop everything", "jarvis stop"}:
        return stop_everything()

    if "open this file" in lowered:
        os.startfile(os.getcwd())
        return "Opened current folder"

    if "open" in lowered and "folder" in lowered:
        folder_name = lowered.replace("open", "").replace("folder", "").strip()
        path = _find_path(folder_name, want_dir=True)
        if path:
            os.startfile(path)
            return f"Opened {os.path.basename(path) or path}"
        return "Folder not found"

    if "open" in lowered and "file" in lowered:
        file_name = lowered.replace("open", "").replace("file", "").strip()
        path = _find_path(file_name, want_dir=False)
        if path:
            os.startfile(path)
            return f"Opened {os.path.basename(path)}"
        return "File not found"

    if "open" in lowered and "explorer" in lowered:
        subprocess.Popen(["explorer"], **_spawn_kwargs())
        return "Opened File Explorer"

    if "minimize" in lowered:
        target = lowered.replace("minimize", "").replace("window", "").strip()
        if target:
            return minimize_window(target)
        return _with_active_window("minimize", "Window minimized")

    if "maximize" in lowered:
        return _with_active_window("maximize", "Window maximized")

    if "restore down" in lowered or "restore" in lowered:
        return _with_active_window("restore", "Window restored")

    if "close window" in lowered:
        return _with_active_window("close", "Window closed")

    if lowered.startswith("close "):
        target = lowered.replace("close", "", 1).strip()
        if target:
            return close_window(target)

    return None


def ask_ai(user_input):
    if user_input.lower().strip() not in {"stop", "stop now", "stop everything", "jarvis stop"}:
        clear_stop()
    system_result = handle_system_commands(user_input)
    if system_result is not None:
        return _style_response(user_input, system_result)

    if _is_factual_query(user_input):
        search_result = ask_search(user_input)
        if search_result:
            return _style_response(user_input, search_result)
        phi_result = ask_phi(user_input)
        if phi_result:
            return _style_response(user_input, phi_result)
        return "System is not available right now"

    phi_result = ask_phi(_build_prompt(user_input))
    if phi_result:
        return _style_response(user_input, phi_result)

    search_result = ask_search(user_input)
    if search_result:
        return _style_response(user_input, search_result)

    return "System is not available right now"


def _clean_response_text(response):
    text = str(response or "").strip()
    if not text:
        return ""
    while "..." in text:
        text = text.replace("...", " ")
    return " ".join(text.split()).strip()


def _is_factual_query(query):
    lowered = query.lower().strip()
    return any(hint in lowered for hint in FACTUAL_HINTS)


def _with_active_window(action, success_message):
    try:
        window = gw.getActiveWindow()
        if window is None:
            return "No active window found"
        getattr(window, action)()
        return success_message
    except Exception:
        return "Window action failed"


def _find_path(name, want_dir):
    search_roots = [
        os.getcwd(),
        os.path.expanduser("~/Desktop"),
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/Downloads"),
    ]
    target = name.lower().strip()
    if not target:
        return None

    for root in search_roots:
        if not os.path.exists(root):
            continue
        for current_root, dirs, files in os.walk(root):
            items = dirs if want_dir else files
            for item in items:
                if target in item.lower():
                    return os.path.join(current_root, item)
    return None


def _spawn_kwargs():
    kwargs = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return kwargs


def _build_prompt(user_input):
    if _wants_more_detail(user_input):
        style = (
            "Reply naturally like a smart human assistant. "
            "Think step-by-step and provide a structured answer with: "
            "1) Short answer, 2) Key points, 3) Practical next step. "
            "Keep it clear and friendly. Give 4 to 8 lines max."
        )
    else:
        style = (
            "Reply naturally like a smart human assistant. "
            "Keep it short, direct, and friendly in 1 to 2 lines max. "
            "Do not sound like Wikipedia. If the input is unclear, ask for clarification. "
            "Never answer with None."
        )
    return f"{style}\n\nUser: {user_input}"


def _style_response(user_input, response):
    clean = _clean_response_text(response)
    if not clean or clean.lower() == "none":
        return "Could you be a bit more specific?"
    if user_input.lower().strip() in UNCLEAR_INPUTS:
        return "Could you be a bit more specific?"
    return clean


def _wants_more_detail(user_input):
    lowered = user_input.lower()
    return any(hint in lowered for hint in LONG_ANSWER_HINTS)
