import json
import os
import subprocess
import webbrowser

import psutil

from codegen import CodeGenerator
from memory import Memory
from planner import Planner
from translator import translate_to_english
from utils import get_live_context, get_news, get_weather


class ToolSystem:
    def __init__(self, root_dir, memory, codegen, planner):
        self.root_dir = os.path.abspath(root_dir)
        self.memory = memory
        self.codegen = codegen
        self.planner = planner

    def _safe_path(self, path):
        relative = str(path or "").strip() or "."
        full = os.path.abspath(os.path.join(self.root_dir, relative))
        if not full.startswith(self.root_dir):
            raise ValueError("Path is outside workspace.")
        return full

    def _dangerous_command(self, command):
        danger = [
            "shutdown",
            "reboot",
            "format",
            "rm ",
            "del ",
            "rd ",
            "rmdir ",
            "mkfs",
            "diskpart",
        ]
        lower = str(command or "").lower()
        return any(item in lower for item in danger)

    def tool_definitions(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "live_search",
                    "description": "Get live web info for a query.",
                    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "weather",
                    "description": "Get current weather for a city.",
                    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "news",
                    "description": "Get top headlines.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "translate",
                    "description": "Translate text to English if needed.",
                    "parameters": {"type": "object", "properties": {"text": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "system_status",
                    "description": "Get CPU, RAM, Disk usage.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "run_python",
                    "description": "Run a short Python snippet in a subprocess.",
                    "parameters": {"type": "object", "properties": {"code": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "run_command",
                    "description": "Run a terminal command if safe.",
                    "parameters": {"type": "object", "properties": {"command": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "Create or overwrite a file in the workspace.",
                    "parameters": {
                        "type": "object",
                        "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Read a file from the workspace.",
                    "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_files",
                    "description": "List files in a workspace directory.",
                    "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "open_website",
                    "description": "Open a website in the browser.",
                    "parameters": {"type": "object", "properties": {"url": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "open_app",
                    "description": "Open a local app by name.",
                    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "remember_fact",
                    "description": "Store an important fact in memory.",
                    "parameters": {
                        "type": "object",
                        "properties": {"text": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}},
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "recall_facts",
                    "description": "Recall stored facts by query.",
                    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "plan_and_execute",
                    "description": "Break a goal into steps and execute them.",
                    "parameters": {"type": "object", "properties": {"goal": {"type": "string"}}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "create_project",
                    "description": "Generate a project from a spec.",
                    "parameters": {"type": "object", "properties": {"spec": {"type": "string"}}},
                },
            },
        ]

    def execute(self, name, args=None):
        args = args or {}
        if not isinstance(args, dict):
            args = {}

        if name == "live_search":
            return get_live_context(str(args.get("query", "") or "").strip()) or "No live results found."

        if name == "weather":
            city = str(args.get("city", "") or "").strip()
            if not city:
                return "No city provided."
            try:
                return get_weather(city)
            except Exception as exc:
                return f"Weather failed: {exc}"

        if name == "news":
            try:
                headlines = get_news()
                return " | ".join(headlines) if headlines else "No news found."
            except Exception as exc:
                return f"News failed: {exc}"

        if name == "translate":
            text = str(args.get("text", "") or "").strip()
            if not text:
                return "No text provided."
            try:
                translated, lang = translate_to_english(text)
                if lang != "en":
                    return f"Translation (from {lang}): {translated}"
                return f"Already in English: {translated}"
            except Exception as exc:
                return f"Translation failed: {exc}"

        if name == "system_status":
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            drive = os.path.splitdrive(self.root_dir)[0] or "/"
            if drive and not drive.endswith("\\"):
                drive += "\\"
            disk = psutil.disk_usage(drive).percent
            return f"CPU {cpu}%, RAM {ram}%, Disk {disk}%"

        if name == "run_python":
            code = str(args.get("code", "") or "").strip()
            if not code:
                return "No code provided."
            try:
                result = subprocess.run(
                    ["python", "-I", "-c", code],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                output = (result.stdout + result.stderr).strip()
                return output or "No output."
            except Exception as exc:
                return f"Python execution failed: {exc}"

        if name == "run_command":
            command = str(args.get("command", "") or "").strip()
            if not command:
                return "No command provided."
            if self._dangerous_command(command):
                return "Command blocked for safety."
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                output = (result.stdout + result.stderr).strip()
                return output or "Command completed."
            except Exception as exc:
                return f"Command failed: {exc}"

        if name == "write_file":
            try:
                path = self._safe_path(args.get("path", ""))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(str(args.get("content", "") or ""))
                return f"Wrote {path}"
            except Exception as exc:
                return f"Write failed: {exc}"

        if name == "read_file":
            try:
                path = self._safe_path(args.get("path", ""))
                if not os.path.exists(path):
                    return "File not found."
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
            except Exception as exc:
                return f"Read failed: {exc}"

        if name == "list_files":
            try:
                path = self._safe_path(args.get("path", "."))
                if not os.path.isdir(path):
                    return "Not a directory."
                return json.dumps(sorted(os.listdir(path)))
            except Exception as exc:
                return f"List failed: {exc}"

        if name == "open_website":
            url = str(args.get("url", "") or "").strip()
            if not url:
                return "No URL provided."
            try:
                webbrowser.open(url)
                return f"Opening {url}"
            except Exception as exc:
                return f"Open website failed: {exc}"

        if name == "open_app":
            name_arg = str(args.get("name", "") or "").strip()
            if not name_arg:
                return "No app name provided."
            try:
                os.system(f"start {name_arg}")
                return f"Opening {name_arg}"
            except Exception as exc:
                return f"Open app failed: {exc}"

        if name == "remember_fact":
            return self.memory.remember_fact(args.get("text", ""), args.get("tags", []))

        if name == "recall_facts":
            facts = self.memory.recall_facts(args.get("query", ""))
            return " | ".join(facts) if facts else "No matching memories."

        if name == "plan_and_execute":
            return self.planner.plan_and_execute(args.get("goal", ""))

        if name == "create_project":
            return self.codegen.create_project(args.get("spec", ""))

        return "Unknown tool."


tool_system = ToolSystem(
    root_dir=".",
    memory=Memory(),
    codegen=CodeGenerator(),
    planner=Planner(),
)

codegen = tool_system.codegen
