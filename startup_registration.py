import os
import sys
from pathlib import Path


def register_autostart(app_name="JarvisAI"):
    if getattr(sys, "frozen", False):
        command = sys.executable
    else:
        command = f'"{sys.executable}" "{os.path.abspath("main.py")}"'

    if _register_registry(app_name, command):
        return True
    return _register_startup_bat(app_name, command)


def _register_registry(app_name, command):
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        )
        with key:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, command)
        return True
    except Exception:
        return False


def _register_startup_bat(app_name, command):
    try:
        startup_dir = Path(os.getenv("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        startup_dir.mkdir(parents=True, exist_ok=True)
        bat = startup_dir / f"{app_name}.bat"
        bat.write_text(f'@echo off\nstart "" {command}\n', encoding="utf-8")
        return True
    except Exception:
        return False
