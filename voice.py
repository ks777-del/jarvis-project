import os
import threading
import time

import speech_recognition as sr
from langdetect import detect

try:
    import win32com.client
except Exception:
    win32com = None


DEBUG = os.getenv("JARVIS_DEBUG", "0") == "1"
MIC_INDEX = int(os.getenv("MIC_INDEX", "-1"))
USE_WHISPER = os.getenv("JARVIS_USE_WHISPER", "0") == "1"
VOICE_DISABLED = False

LANG_MAP = {"en": "en-IN", "hi": "hi-IN", "fr": "fr-FR"}
SPEECH_LANGS = ["en-IN", "hi-IN", "fr-FR", "en-US"]

_speak_lock = threading.Lock()
recognizer = sr.Recognizer()
recognizer.energy_threshold = 280
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold = 0.7
recognizer.non_speaking_duration = 0.35

stop_flag = False

speaker = None
voices = None
try:
    if win32com:
        speaker = win32com.client.Dispatch("SAPI.SpVoice")
        voices = speaker.GetVoices()
        speaker.Rate = 1
except Exception:
    speaker = None
    voices = None


def voice_available() -> bool:
    return _microphone_available() and not VOICE_DISABLED


def _microphone_available() -> bool:
    try:
        return bool(sr.Microphone.list_microphone_names())
    except Exception:
        return False


def _resolve_mic_index():
    if MIC_INDEX >= 0:
        return MIC_INDEX
    return None


def detect_language(text: str) -> str:
    try:
        code = detect(text)
        if code in LANG_MAP:
            return code
    except Exception:
        pass
    return "en"


def set_voice(lang: str):
    if not speaker or not voices:
        return
    try:
        selected = voices.Item(0)
        if lang == "fr":
            for i in range(voices.Count):
                v = voices.Item(i)
                d = v.GetDescription().lower()
                if "french" in d or "fr" in d:
                    selected = v
                    break
        speaker.Voice = selected
    except Exception:
        pass


def request_stop_flag():
    global stop_flag
    stop_flag = True


def clear_stop_flag():
    global stop_flag
    stop_flag = False


def is_stop_flag_set() -> bool:
    return stop_flag


def speak(text: str, lang: str = "en"):
    if stop_flag:
        return
    clean_text = str(text or "").strip()
    if not clean_text:
        return
    try:
        with _speak_lock:
            if stop_flag:
                return
            if not speaker:
                print(f"[Jarvis] {clean_text}")
                return
            set_voice(lang)
            speaker.Speak(clean_text)
    except Exception:
        print(f"[Jarvis] {clean_text}")


def stop_speaking():
    request_stop_flag()
    if not speaker:
        return
    try:
        with _speak_lock:
            speaker.Speak("", 3)
    except Exception:
        pass


def _recognize_google(audio) -> str:
    for lang in SPEECH_LANGS:
        try:
            return recognizer.recognize_google(audio, language=lang)
        except sr.UnknownValueError:
            continue
        except Exception:
            continue
    return ""


def _recognize_whisper(audio) -> str:
    if not USE_WHISPER:
        return ""
    try:
        return recognizer.recognize_whisper(audio)
    except Exception:
        return ""


def _recognize_audio(audio) -> str:
    text = _recognize_google(audio)
    if text:
        return text
    return _recognize_whisper(audio)


def _capture_audio(timeout=5, phrase_limit=8):
    global VOICE_DISABLED
    try:
        with sr.Microphone(device_index=_resolve_mic_index()) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.8)
            return recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
    except OSError:
        VOICE_DISABLED = True
        return None
    except Exception as exc:
        if DEBUG:
            print(f"[voice] capture error: {exc}")
        return None


def _listen_once(timeout=5, phrase_limit=8) -> str:
    if not _microphone_available() or VOICE_DISABLED:
        return ""
    audio = _capture_audio(timeout=timeout, phrase_limit=phrase_limit)
    if audio is None:
        return ""
    try:
        text = _recognize_audio(audio).strip().lower()
        if DEBUG and text:
            print(f"[voice] heard: {text}")
        return text
    except Exception:
        return ""


def listen_wake_word() -> bool:
    heard = _listen_once(timeout=6, phrase_limit=3)
    return "jarvis" in heard


def listen_command(retries: int = 2) -> str:
    global VOICE_DISABLED
    for attempt in range(max(1, retries) + 1):
        heard = _listen_once(timeout=6, phrase_limit=10)
        if heard:
            VOICE_DISABLED = False
            return heard
        if attempt < retries:
            time.sleep(0.35 + (attempt * 0.2))
    if not _microphone_available():
        VOICE_DISABLED = True
    return ""


def listen() -> str:
    return listen_command()
