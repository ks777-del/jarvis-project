import difflib
import os
import shutil
import subprocess
import webbrowser
from pathlib import Path

import psutil

from startup_registration import register_autostart
from window_control import close_window, maximize_window, minimize_window
import importlib.util


BASE_DIR = Path(__file__).resolve().parent
RECENT_LIMIT = 20
RECENT_COMMANDS = []
EXEC_ENGINE_PATH = BASE_DIR / "modules" / "execution_engine" / "executionEngine.py"


def _load_execution_engine():
    if not EXEC_ENGINE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("jarvis_execution_engine", EXEC_ENGINE_PATH)
    if not spec or not spec.loader:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.UniversalExecutionEngine(base_dir=BASE_DIR)


def _normalize(text: str) -> str:
    return " ".join(str(text or "").strip().lower().split())


def remember_command(command: str):
    value = _normalize(command)
    if not value:
        return
    RECENT_COMMANDS.append(value)
    del RECENT_COMMANDS[:-RECENT_LIMIT]


def recent_commands():
    return list(RECENT_COMMANDS[-5:])


def corrected_query(query: str) -> str:
    raw = _normalize(query)
    tokens = raw.split()
    vocab = [
        "who", "what", "when", "where", "why", "play", "open", "youtube", "spotify",
        "minimize", "maximize", "close", "jarvis", "game", "system", "status",
        "repeat", "again", "recent", "commands", "presentation", "ppt",
    ]
    fixed = []
    for token in tokens:
        candidate = difflib.get_close_matches(token, vocab, n=1, cutoff=0.84)
        fixed.append(candidate[0] if candidate else token)
    return " ".join(fixed)


def _open_spotify(query: str) -> str:
    if shutil.which("spotify"):
        subprocess.Popen(["spotify"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Opening Spotify."
    encoded = query.replace(" ", "%20")
    webbrowser.open(f"https://open.spotify.com/search/{encoded}")
    return "Spotify app not found, opening Spotify web search."


def _youtube_search(query: str) -> str:
    encoded = query.replace(" ", "+")
    webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")
    return f"Opening YouTube for {query}."


def _terminal_run(command: str, admin: bool) -> str:
    if not command.strip():
        return "No terminal command provided."
    blocked = ("format ", "diskpart", "del /f /s", "rd /s", "shutdown", "reboot")
    lowered = command.lower()
    if any(x in lowered for x in blocked):
        return "Command blocked for safety."
    if admin and os.name == "nt":
        quoted = command.replace("'", "''")
        ps = f"Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -Command \"{quoted}\"'"
        subprocess.Popen(["powershell", "-NoProfile", "-Command", ps])
        return "Started terminal command with admin prompt."
    result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=25)
    out = (result.stdout + result.stderr).strip()
    return out or "Command completed."


def _find_app(name: str):
    hints = {
        "notepad": "notepad",
        "calculator": "calc",
        "chrome": "chrome",
        "edge": "msedge",
        "explorer": "explorer",
        "cmd": "cmd",
    }
    if name in hints:
        return hints[name]
    return name


def _search_path(name: str):
    q = _normalize(name)
    if not q:
        return None
    roots = [
        BASE_DIR,
        Path.home() / "Desktop",
        Path.home() / "Documents",
        Path.home() / "Downloads",
    ]
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if q in p.name.lower():
                return p
    return None


def _system_info() -> str:
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage(str(Path.home().anchor or "C:\\")).percent
    return f"CPU {cpu}%, RAM {ram}%, Disk {disk}%."


def _antivirus_status() -> str:
    try:
        cmd = "Get-MpComputerStatus | Select-Object -ExpandProperty AntivirusEnabled"
        result = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=10)
        value = result.stdout.strip()
        return f"Antivirus enabled: {value or 'unknown'}"
    except Exception:
        return "Unable to check antivirus status."


def route_command(query: str):
    q = corrected_query(query)
    execution_engine = _load_execution_engine()

    if q in {"repeat", "repeat that", "do that again", "again"}:
        if len(RECENT_COMMANDS) < 2:
            return "No previous command available to repeat."
        return f"Previous command: {RECENT_COMMANDS[-2]}"

    if "recent commands" in q:
        items = recent_commands()
        return ("Recent commands: " + ", ".join(items)) if items else "No recent commands yet."

    if "minimize jarvis" in q:
        return minimize_window("jarvis")
    if "maximize jarvis" in q:
        return maximize_window("jarvis")
    if "close jarvis" in q:
        return close_window("jarvis")

    if q.startswith("play ") and "song" in q:
        song = q.replace("play", "", 1).replace("song", "").strip()
        return _youtube_search(song or "songs")
    if "open youtube channel" in q:
        channel = q.split("channel", 1)[-1].strip()
        return _youtube_search(channel or "youtube channel")
    if "play video" in q:
        return _youtube_search(q.replace("play video", "").strip() or "videos")
    if "spotify" in q:
        return _open_spotify(q.replace("spotify", "").strip() or "music")

    if q.startswith("open app "):
        app = _find_app(q.replace("open app ", "", 1).strip())
        subprocess.Popen(app, shell=True)
        return f"Opening app: {app}"

    if q.startswith("search file ") or q.startswith("search folder "):
        target = q.split(" ", 2)[-1]
        found = _search_path(target)
        if not found:
            return "No matching file or folder found."
        os.startfile(str(found))
        return f"Opened {found.name}"

    if q.startswith("run admin command "):
        return _terminal_run(q.replace("run admin command ", "", 1), admin=True)
    if q.startswith("run command "):
        return _terminal_run(q.replace("run command ", "", 1), admin=False)
    if q.startswith("run "):
        if execution_engine:
            result = execution_engine.run_executable(q.replace("run ", "", 1).strip())
            return result.get("message", "Execution failed.")
        return "Execution engine is unavailable."

    if q.startswith("build exe "):
        if not execution_engine:
            return "Execution engine is unavailable."
        source = q.replace("build exe ", "", 1).strip()
        candidate = Path(source)
        if not candidate.is_absolute():
            candidate = BASE_DIR / source
        result = execution_engine.build_executable(candidate)
        return result.get("message", "Build failed.")

    if "system info" in q or "system status" in q:
        return _system_info()
    if "antivirus status" in q:
        return _antivirus_status()
    if "enable startup" in q:
        return "Startup enabled." if register_autostart() else "Failed to enable startup."

    return None
