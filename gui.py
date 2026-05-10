import os
import sys

from PyQt5.QtCore import QObject, Qt, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import QFileDialog, QMainWindow


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class Bridge(QObject):
    statusChanged = pyqtSignal(str)
    taskChanged = pyqtSignal(str)
    messageAdded = pyqtSignal(str, str)
    loaderChanged = pyqtSignal(bool, str)
    downloadReady = pyqtSignal(str, str)
    progressChanged = pyqtSignal(int)

    def __init__(self, on_submit=None):
        super().__init__()
        self.on_submit = on_submit

    @pyqtSlot(str)
    def submitText(self, text):
        if not self.on_submit:
            return
        value = str(text or "").strip()
        if not value:
            return

        # Keep callback on Qt event loop for UI safety.
        QTimer.singleShot(0, lambda: self.on_submit(value))

    @pyqtSlot(str)
    def openLocalFile(self, path):
        target = str(path or "").strip()
        if not target:
            return
        try:
            os.startfile(target)
        except Exception:
            pass

    @pyqtSlot()
    def requestFileUpload(self):
        if not self.on_submit:
            return
        try:
            selected, _ = QFileDialog.getOpenFileName(
                None,
                "Select a file",
                "",
                "All Files (*.*)",
            )
        except Exception:
            selected = ""
        if not selected:
            return
        QTimer.singleShot(0, lambda: self.on_submit(f"analyze file {selected}"))


class JarvisGUI(QMainWindow):
    def __init__(self, on_submit=None):
        super().__init__()
        self.on_submit = on_submit

        self.setWindowTitle("Jarvis HUD")
        self.setMinimumSize(1200, 720)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self.view = QWebEngineView(self)
        self.view.setAttribute(Qt.WA_TranslucentBackground, True)
        self.view.page().setBackgroundColor(QColor(0, 0, 0, 0))
        self.setCentralWidget(self.view)

        self.channel = QWebChannel(self.view.page())
        self.bridge = Bridge(on_submit=self.on_submit)
        self.channel.registerObject("bridge", self.bridge)
        self.view.page().setWebChannel(self.channel)

        self._load_web_ui()

    def _load_web_ui(self):
        html_path = resource_path("ui/index.html")
        self.view.load(QUrl.fromLocalFile(html_path))

    def _js_string(self, text):
        return str(text or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")

    def _run_js(self, script):
        self.view.page().runJavaScript(script)

    def update_status(self, text):
        value = str(text or "Idle")
        self.bridge.statusChanged.emit(value)
        self._run_js(f"setStatus('{self._js_string(value)}')")

    def show_task(self, text):
        value = str(text or "")
        self.bridge.taskChanged.emit(value)
        self._run_js(f"setTask('{self._js_string(value)}')")

    def add_message(self, sender, text):
        sender_text = str(sender or "System")
        content = str(text or "")
        self.bridge.messageAdded.emit(sender_text, content)
        self._run_js(
            f"addMessage('{self._js_string(sender_text)}', '{self._js_string(content)}')"
        )

        # Keep task area useful during conversation.
        if sender_text.lower() == "jarvis":
            self.show_task(content)

    def set_loader(self, active, text=""):
        self.bridge.loaderChanged.emit(bool(active), str(text or ""))
        self._run_js(f"setLoader({str(bool(active)).lower()}, '{self._js_string(text)}')")

    def set_download(self, label, path):
        self.bridge.downloadReady.emit(str(label or "Download"), str(path or ""))
        self._run_js(
            f"setDownload('{self._js_string(label)}', '{self._js_string(path)}')"
        )

    def set_progress(self, value):
        level = max(0, min(int(value or 0), 100))
        self.bridge.progressChanged.emit(level)
        self._run_js(f"setProgress({level})")

    def set_speaking(self, val):
        if val:
            self.update_status("Speaking")
        else:
            self.update_status("Idle")

    def set_listening(self, val):
        if val:
            self.update_status("Listening")
        else:
            self.update_status("Idle")

    def run(self):
        self.showFullScreen()


JarvisUI = JarvisGUI
