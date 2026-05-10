import os
import subprocess
import sys


def build():
    cmd = [
        "py",
        "-3.11",
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name",
        "JarvisAI",
        "--add-data",
        "ui;ui",
        "--add-data",
        "games;games",
        "--add-data",
        "modules;modules",
        "--hidden-import",
        "PyQt5.QtWebEngineWidgets",
        "--hidden-import",
        "PyQt5.QtWebEngineCore",
        "--hidden-import",
        "PyQt5.QtWebEngine",
        "--hidden-import",
        "PyQt5.QtWebChannel",
        "--hidden-import",
        "win32com",
        "--hidden-import",
        "win32com.client",
        "--hidden-import",
        "pythoncom",
        "--hidden-import",
        "pywintypes",
        "--hidden-import",
        "pyaudio",
        "--hidden-import",
        "speech_recognition",
        "--hidden-import",
        "cryptography",
        "--hidden-import",
        "memory",
        "--hidden-import",
        "codegen",
        "--hidden-import",
        "planner",
        "--hidden-import",
        "encryption_manager",
        "--hidden-import",
        "dependency_installer",
        "--hidden-import",
        "pptx",
        "--hidden-import",
        "matplotlib",
        "--hidden-import",
        "PIL",
        "--hidden-import",
        "requests",
    ]

    if os.path.exists("jarvis.ico"):
        cmd.extend(["--icon", "jarvis.ico"])

    cmd.append("main.py")
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(build())
