import os
import shutil
import subprocess
import time

import requests

from config import OLLAMA_HOST


LOCAL_OLLAMA_URL = "http://127.0.0.1:11434"


def start_ollama():
    if _ollama_healthy():
        return

    ollama_exe = shutil.which("ollama")
    if not ollama_exe:
        return

    try:
        subprocess.Popen(
            [ollama_exe, "serve"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_creation_flags(),
            close_fds=True,
        )
    except Exception:
        pass


def ensure_ollama_running():
    if _ollama_healthy():
        return True

    start_ollama()

    deadline = time.time() + 3.5
    while time.time() < deadline:
        time.sleep(0.4)
        if _ollama_healthy():
            return True
    return False


def _ollama_healthy():
    for url in (LOCAL_OLLAMA_URL, OLLAMA_HOST):
        try:
            response = requests.get(url, timeout=1.0)
            if response.status_code < 500:
                return True
        except Exception:
            continue
    return False


def _creation_flags():
    if os.name != "nt":
        return 0

    detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    new_group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
    return detached | no_window | new_group
