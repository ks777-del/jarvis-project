import os
import subprocess
import sys
import webbrowser
import difflib
import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


BASE_DIR = Path(__file__).resolve().parent
GAMES_ROOT = BASE_DIR / "games"
EXEC_ENGINE_PATH = BASE_DIR / "modules" / "execution_engine" / "executionEngine.py"


@dataclass(frozen=True)
class GameEntry:
    key: str
    title: str
    launch_type: str  # python | html | exe
    rel_path: str
    aliases: Tuple[str, ...]


GAME_CATALOG: List[GameEntry] = [
    GameEntry(
        key="minecraft-python",
        title="Minecraft In Python",
        launch_type="python",
        rel_path="minecraftinpython-mster/minecraftgamepy/main.py",
        aliases=("minecraft", "minecraft python", "minecraft game"),
    ),
    GameEntry(
        key="calculator",
        title="Calculator",
        launch_type="exe",
        rel_path="Calculator.exe",
        aliases=("calculator",),
    ),
    GameEntry(
        key="ai-robotics",
        title="AI and Robotics",
        launch_type="html",
        rel_path="AI and Robotics.html",
        aliases=("ai and robotics", "robotics"),
    ),
    GameEntry(
        key="christmas-2025",
        title="Christmas 2025",
        launch_type="html",
        rel_path="Christmas 2025.html",
        aliases=("christmas", "christmas 2025"),
    ),
]


def _normalize(text: str) -> str:
    return " ".join(str(text or "").strip().lower().replace("-", " ").split())


def _entry_path(entry: GameEntry) -> Path:
    return GAMES_ROOT / entry.rel_path


def list_games() -> List[Dict[str, str]]:
    result: List[Dict[str, str]] = []
    for entry in GAME_CATALOG:
        result.append(
            {
                "key": entry.key,
                "title": entry.title,
                "launch_type": entry.launch_type,
                "path": str(_entry_path(entry)),
                "available": "yes" if _entry_path(entry).exists() else "no",
            }
        )
    return result


def find_game_from_text(text: str) -> Optional[GameEntry]:
    q = _normalize(text)
    if not q:
        return None

    for entry in GAME_CATALOG:
        if entry.key in q or _normalize(entry.title) in q:
            return entry
        for alias in entry.aliases:
            if _normalize(alias) in q:
                return entry
    all_aliases = []
    alias_to_entry = {}
    for entry in GAME_CATALOG:
        for alias in (entry.key, entry.title, *entry.aliases):
            n = _normalize(alias)
            all_aliases.append(n)
            alias_to_entry[n] = entry
    fuzzy = difflib.get_close_matches(q, all_aliases, n=1, cutoff=0.6)
    if fuzzy:
        return alias_to_entry.get(fuzzy[0])
    return None


def launch_game(entry: GameEntry) -> str:
    target = _entry_path(entry)
    if not target.exists():
        return f"{entry.title} is not available. Missing file: {target}"

    try:
        execution_engine = _load_execution_engine()
        proc = None
        if entry.launch_type == "exe":
            proc = subprocess.Popen([str(target)], cwd=str(target.parent), shell=False)
        elif entry.launch_type == "python":
            # Run Python games directly to preserve local assets and relative paths.
            proc = subprocess.Popen([sys.executable, str(target)], cwd=str(target.parent), shell=False)
        elif entry.launch_type == "html":
            webbrowser.open(target.resolve().as_uri())
        else:
            return f"Unsupported launch type for {entry.title}."

        if proc is not None:
            try:
                code = proc.wait(timeout=2)
                if code != 0:
                    return f"Failed to launch {entry.title}. It exited with code {code}."
            except subprocess.TimeoutExpired:
                pass
    except Exception as exc:
        return f"Failed to launch {entry.title}: {exc}"

    return f"Launching {entry.title}."


def _load_execution_engine():
    if not EXEC_ENGINE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("jarvis_execution_engine", EXEC_ENGINE_PATH)
    if not spec or not spec.loader:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.UniversalExecutionEngine(base_dir=BASE_DIR)


def handle_game_command(text: str) -> Optional[str]:
    q = _normalize(text)
    if not q:
        return None

    if q in {"list games", "show games", "games list", "start game"}:
        games = list_games()
        available_titles = [g["title"] for g in games if g["available"] == "yes"]
        if not available_titles:
            return "No games are currently available."
        return "Available games: " + ", ".join(available_titles)

    if any(token in q for token in ("open", "play", "launch", "start")):
        entry = find_game_from_text(q)
        if entry:
            return launch_game(entry)
        if "game" in q:
            return "I could not find that game. Say 'list games' to see available titles."

    return None
