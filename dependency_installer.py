import importlib.util
import subprocess
import sys
import threading


DEPENDENCIES = [
    ("cryptography", "cryptography"),
    ("duckduckgo_search", "duckduckgo-search"),
    ("psutil", "psutil"),
    ("pyautogui", "pyautogui"),
    ("speech_recognition", "speechrecognition"),
    ("pyaudio", "pyaudio"),
    ("PyQt5", "PyQt5"),
    ("PyQt5.QtWebEngineWidgets", "PyQtWebEngine"),
    ("langdetect", "langdetect"),
    ("pygetwindow", "pygetwindow"),
    ("win32com.client", "pywin32"),
    ("pptx", "python-pptx"),
    ("matplotlib", "matplotlib"),
    ("requests", "requests"),
    ("PIL", "Pillow"),
    ("PyInstaller", "pyinstaller"),
    ("pyglet", "pyglet<2"),
]

STRICT_IMPORT_CHECKS = {
    "pyaudio",
    "speech_recognition",
    "PyQt5",
    "PyQt5.QtWebEngineWidgets",
    "win32com.client",
}


def _missing_packages():
    missing = []
    for module_name, package_name in DEPENDENCIES:
        if importlib.util.find_spec(module_name) is None:
            missing.append(package_name)
            continue
        if module_name in STRICT_IMPORT_CHECKS and not _can_import_module(module_name):
            missing.append(package_name)
    return missing


def _can_import_module(module_name):
    try:
        result = subprocess.run(
            [sys.executable, "-c", f"import {module_name}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=20,
        )
        return result.returncode == 0
    except Exception:
        return False


def _install_missing():
    packages = list(dict.fromkeys(_missing_packages()))
    if not packages:
        return True

    for package in packages:
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", package],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=300,
            )
        except Exception:
            continue
    return not _missing_packages()


def ensure_dependencies(background=False):
    if getattr(sys, "frozen", False):
        return True
    if background:
        threading.Thread(target=_install_missing, daemon=True).start()
        return True
    return _install_missing()
