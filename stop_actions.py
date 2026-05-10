import pyautogui

from stop_controller import request_stop
from voice import stop_speaking


def stop_everything():
    request_stop()
    stop_speaking()

    try:
        pyautogui.press("esc")
    except Exception:
        pass

    try:
        pyautogui.press("playpause")
    except Exception:
        pass

    return "Stopped"
