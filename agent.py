import os
import webbrowser
import pyautogui
import time

from ai import ask_ai
from memory import remember
from window_control import minimize_window, close_window
from utils import get_weather, get_news, get_live_context
from translator import translate_to_english
from monitor import check_system


def run_agent(user_input):

    # 🔥 MULTI-COMMAND SUPPORT
    if " and " in user_input:
        parts = user_input.split(" and ")
        responses = []

        for part in parts:
            res = run_agent(part.strip())
            if res:
                responses.append(res)

        return " | ".join(responses)

    user_input = user_input.lower()

    # =========================
    # 🪟 WINDOW CONTROL
    # =========================
    if "minimize" in user_input:
        app = user_input.replace("minimize", "").strip()
        return minimize_window(app)

    elif "close" in user_input:
        app = user_input.replace("close", "").strip()
        return close_window(app)

    # =========================
    # 🔥 SYSTEM COMMANDS
    # =========================
    elif any(word in user_input for word in ["restart", "reboot"]):
        os.system("shutdown /r /t 1")
        return "Restarting your computer"

    elif "shutdown" in user_input:
        os.system("shutdown /s /t 1")
        return "Shutting down"

    # =========================
    # 🧠 OPEN ANYTHING
    # =========================
    elif "open" in user_input:
        name = user_input.replace("open", "").strip()

        # 🌐 Websites
        if "youtube" in name:
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube"

        elif "google" in name:
            webbrowser.open("https://www.google.com")
            return "Opening Google"

        # 🖥️ System tools
        elif "task manager" in name:
            os.system("taskmgr")
            return "Opening Task Manager"

        elif "file explorer" in name:
            os.system("explorer")
            return "Opening File Explorer"

        elif "control panel" in name:
            os.system("control")
            return "Opening Control Panel"

        # 📂 Folders
        elif "documents" in name:
            os.startfile(os.path.expanduser("~/Documents"))
            return "Opening Documents"

        elif "downloads" in name:
            os.startfile(os.path.expanduser("~/Downloads"))
            return "Opening Downloads"

        elif "desktop" in name:
            os.startfile(os.path.expanduser("~/Desktop"))
            return "Opening Desktop"

        # 🧠 Other apps
        else:
            try:
                os.system(f"start {name}")
                return f"Opening {name}"
            except:
                return "I couldn't find that application"

    # =========================
    # 🌐 GOOGLE SEARCH
    # =========================
    elif "live search" in user_input or "search live" in user_input or "web search" in user_input:
        query = user_input.replace("live", "").replace("search", "").replace("web", "").strip()
        if not query:
            return "Please say live search <topic>."
        try:
            context = get_live_context(query)
            if context:
                return f"Live info: {context}"
            return "I couldn't fetch live info right now."
        except:
            return "I couldn't fetch live info right now."

    elif "search" in user_input or "google" in user_input:
        query = user_input.replace("search", "").replace("google", "").strip()
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching {query}"

    elif "weather" in user_input:
        city = user_input.replace("weather", "").replace("in", "").strip()
        if not city:
            return "Please say weather in <city>."
        try:
            return f"Weather in {city}: {get_weather(city)}"
        except:
            return "I couldn't fetch the weather right now."

    elif "news" in user_input:
        try:
            headlines = get_news()
            if not headlines:
                return "No news found right now."
            return "Top headlines: " + " | ".join(headlines)
        except:
            return "I couldn't fetch the news right now."

    elif "translate" in user_input:
        text = user_input.replace("translate", "").strip()
        if not text:
            return "Please say translate <text>."
        try:
            translated, lang = translate_to_english(text)
            if lang != "en":
                return f"Translation (from {lang}): {translated}"
            return f"Already in English: {translated}"
        except:
            return "I couldn't translate that right now."

    elif any(word in user_input for word in ["system status", "cpu usage", "cpu"]):
        warning = check_system()
        if warning:
            return warning
        return "System looks stable."

    # =========================
    # ▶️ PLAY YOUTUBE (FIXED)
    # =========================
    elif "play" in user_input:
        song = user_input.replace("play", "").strip()

        url = f"https://www.youtube.com/results?search_query={song}"
        webbrowser.open(url)

        time.sleep(3)

        # 🔥 bring chrome to front
        try:
            import pygetwindow as gw
            for w in gw.getAllTitles():
                if "chrome" in w.lower():
                    win = gw.getWindowsWithTitle(w)[0]
                    win.activate()
                    break
        except:
            pass

        time.sleep(2)
        pyautogui.press("tab")
        pyautogui.press("enter")

        return f"Playing {song}"

    # =========================
    # 🖱️ MOUSE CONTROL
    # =========================
    elif "move mouse" in user_input:
        pyautogui.moveTo(500, 500)
        return "Mouse moved"

    elif "click" in user_input:
        pyautogui.click()
        return "Clicked"

    # =========================
    # ⌨️ KEYBOARD CONTROL
    # =========================
    elif "type" in user_input:
        text = user_input.replace("type", "").strip()
        pyautogui.write(text)
        return f"Typing {text}"

    elif "enter" in user_input:
        pyautogui.press("enter")
        return "Pressed Enter"

    # =========================
    # 🧠 MEMORY
    # =========================
    elif "remember" in user_input:
        remember(user_input.replace("remember", "").strip())
        return "Noted"

    # =========================
    # 🤖 AI FALLBACK
    # =========================
    try:
        return ask_ai(user_input)
    except:
        return "Sorry, I couldn't process that."
