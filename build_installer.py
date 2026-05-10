import shutil
import subprocess
from pathlib import Path


def find_iscc():
    candidates = [
        shutil.which("iscc"),
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        str(Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def build():
    iscc = find_iscc()
    if not iscc:
        print("Inno Setup compiler not found.")
        return 1
    return subprocess.run([iscc, "installer.iss"], check=False).returncode


if __name__ == "__main__":
    raise SystemExit(build())
