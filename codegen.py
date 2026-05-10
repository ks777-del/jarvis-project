from __future__ import annotations

import shlex
from pathlib import Path

from modules.code_engine import JarvisCodeEngine


class CodeGenerator:
    def __init__(self, workspace: str = "."):
        self.workspace = Path(workspace).resolve()
        self.engine = JarvisCodeEngine(self.workspace)

    def create_project(self, spec):
        prompt = str(spec or "").strip()
        if not prompt:
            return "No project spec provided."

        result = self.engine.create_project(prompt)
        written = result.get("written_files", [])
        if not written:
            return f"Project generation failed: {result}"
        if result.get("status") != "success":
            return f"Project created with warnings. Files generated: {len(written)}"
        return f"Project created. Files generated: {len(written)}"

    def run_project(self, command):
        clean_command = str(command or "").strip()
        if not clean_command:
            return "No run command provided."
        parts = shlex.split(clean_command, posix=False)
        if not parts:
            return "No run command provided."
        result = self.engine.run_command(parts, timeout_sec=120)
        output = (result.get("stdout", "") + result.get("stderr", "")).strip()
        return output or "Executed with no output."

    def auto_debug(self, command, max_attempts=3):
        clean_command = str(command or "").strip()
        if not clean_command:
            return "No debug command provided."
        parts = shlex.split(clean_command, posix=False)
        if not parts:
            return "No debug command provided."

        outcome = self.engine.auto_debug(parts)
        runtime = outcome.get("runtime", {})
        status = runtime.get("status")
        if status == "success":
            output = (runtime.get("stdout", "") + runtime.get("stderr", "")).strip()
            return output or "Execution succeeded with no output."
        return f"Debug probe failed: {runtime.get('stderr') or runtime.get('stdout') or runtime}"
