import atexit
import datetime
import threading
import time
import traceback

from dependency_installer import ensure_dependencies

ensure_dependencies(background=True)

from PyQt5.QtWidgets import QApplication

from encryption_manager import decrypt_file, encrypt_file
from gui import JarvisGUI
from startup import ensure_ollama_running
from startup_registration import register_autostart
from stop_actions import stop_everything
from stop_controller import clear_stop
from command_router import remember_command, route_command
from game_launcher import handle_game_command
from ppt_router import detect_ppt_request, generate_ppt_from_query, generate_ppt_from_query_with_progress
from voice import (
    clear_stop_flag,
    listen_command,
    listen_wake_word,
    request_stop_flag,
    speak,
    voice_available,
)

from brain import brain
from tool_system import codegen, tool_system


STOP_PHRASES = {"stop", "stop now", "stop everything", "jarvis stop"}
mode = "voice"
is_awake = False
gui = None
PROTECTED_FILES = [
    "memory.json",
    "chat_memory.json",
    "long_term_memory.json",
]


def prepare_protected_files():
    for path in PROTECTED_FILES:
        if not decrypt_file(path):
            return False
    return True


def protect_files_on_exit():
    for path in PROTECTED_FILES:
        encrypt_file(path)


def handle_realtime(query):
    query = str(query).lower()

    if "time" in query:
        return datetime.datetime.now().strftime("The time is %I:%M %p")

    if "date" in query or "day" in query:
        return datetime.datetime.now().strftime("Today is %A, %d %B %Y")

    return None


def handle_code_engine(query):
    q = query.lower()

    if "create project" in q or "build project" in q:
        return codegen.create_project(query)

    if "run project" in q:
        return codegen.run_project("python main.py")

    if "debug project" in q:
        return codegen.auto_debug("python main.py")

    return None


def search_duckduckgo(query):
    print("Using DuckDuckGo API...")
    print("Query:", query)
    return str(brain.chat(query))


def process_query(query):
    if detect_ppt_request(query):
        return generate_ppt_from_query(query)

    routed = route_command(query)
    if routed:
        return routed

    game_response = handle_game_command(query)
    if game_response:
        return game_response

    response = handle_code_engine(query)
    if response:
        return response

    response = handle_realtime(query)
    if response:
        return response

    return search_duckduckgo(query)


def run_stop_sequence():
    global is_awake

    print("STOP triggered")

    request_stop_flag()
    stop_everything()
    clear_stop()
    clear_stop_flag()

    if gui:
        gui.add_message("Jarvis", "Stopped.")
        gui.update_status("Idle")
        gui.set_speaking(False)
        gui.set_listening(False)

    is_awake = False


def process_command(user_input):
    global is_awake

    if not user_input:
        return

    print("Processing:", user_input)
    remember_command(user_input)

    if gui:
        gui.add_message("You", user_input)
        gui.show_task("Processing request...")
        gui.update_status("Thinking")
        gui.set_listening(False)

    time.sleep(0.4)

    ppt_request = detect_ppt_request(user_input)
    if ppt_request:
        def progress_update(event):
            if not gui:
                return
            gui.set_loader(True, str(event.get("message", "Generating presentation...")))
            gui.set_progress(int(event.get("progress", 0)))
            gui.show_task(str(event.get("message", "Generating presentation...")))

        response = generate_ppt_from_query_with_progress(user_input, progress_update)
    else:
        response = process_query(user_input)
    response_text = response if isinstance(response, str) else str(response.get("message", "Done."))

    print("Response:", response_text)

    if gui:
        gui.add_message("Jarvis", response_text)
        gui.show_task(response_text)
        if isinstance(response, dict) and response.get("status") == "success" and response.get("file_path"):
            gui.set_download("Download PPT", response.get("file_path"))
        elif ppt_request:
            gui.set_download("", "")
        gui.update_status("Speaking")
        gui.set_speaking(True)

    threading.Thread(target=speak, args=(response_text, "en"), daemon=True).start()

    time.sleep(min(len(response_text) * 0.03, 3))

    if gui:
        if ppt_request:
            gui.set_loader(False, "")
            gui.set_progress(0)
        gui.update_status("Idle")
        gui.set_speaking(False)

    is_awake = False


def voice_loop():
    global mode, is_awake

    print("Voice loop started")

    while True:
        if mode != "voice":
            time.sleep(0.2)
            continue

        if not voice_available():
            if gui:
                gui.show_task("Microphone unavailable. Use text input.")
                gui.update_status("Idle")
                gui.set_listening(False)
            time.sleep(1.0)
            continue

        if not is_awake:
            if gui:
                gui.show_task("Awaiting wake word...")
                gui.update_status("Listening")
                gui.set_listening(True)

            print("Waiting for wake word...")

            if listen_wake_word():
                print("Wake word detected")

                is_awake = True

                if gui:
                    gui.add_message("Jarvis", "Yes?")
                    gui.show_task("Wake word detected")
                    gui.update_status("Listening")

                threading.Thread(target=speak, args=("Yes?", "en"), daemon=True).start()

            continue

        if gui:
            gui.show_task("Listening for your command...")
            gui.update_status("Listening")

        print("Listening for command...")

        query = listen_command()

        if not query:
            print("No command heard")
            continue

        print("Heard command:", query)

        if any(p in query for p in STOP_PHRASES):
            run_stop_sequence()
            continue

        threading.Thread(target=process_command, args=(query,), daemon=True).start()


def handle_gui_submit(text):
    if not text:
        return

    print("Text input:", text)

    if any(p in text.lower() for p in STOP_PHRASES):
        run_stop_sequence()
        return

    threading.Thread(target=process_command, args=(text,), daemon=True).start()


def main():
    global gui

    if not prepare_protected_files():
        print("Unauthorized environment detected.")
        return 1

    atexit.register(protect_files_on_exit)

    app = QApplication.instance() or QApplication([])

    print("Starting Jarvis...")

    ensure_ollama_running()
    register_autostart()

    gui = JarvisGUI(handle_gui_submit)

    gui.add_message("Jarvis", "Jarvis is now online")
    gui.show_task("System ready.")
    gui.update_status("Idle")

    gui.set_speaking(True)
    threading.Thread(target=speak, args=("Jarvis is now online", "en"), daemon=True).start()

    threading.Thread(target=voice_loop, daemon=True).start()

    gui.run()
    return app.exec_()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        with open("error.log", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        raise
