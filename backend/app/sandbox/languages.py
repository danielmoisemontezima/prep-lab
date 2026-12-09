"""Language registry.

Adding a language = adding one LanguageSpec. Grading, the API and the UI read from this
registry; nothing else is C-specific. Placeholders `{src}` and `{exe}` are expanded by
the sandbox, `{dir}` is the working directory."""
from __future__ import annotations

import shutil
import sys
from dataclasses import dataclass, field

IS_WINDOWS = sys.platform.startswith("win")
EXE_NAME = "prog.exe" if IS_WINDOWS else "prog"
# In a Windows venv, python.exe is a launcher that spawns the real interpreter as a child
# process, which the sandbox's one-process job limit forbids: use the base interpreter.
PYTHON_EXE = getattr(sys, "_base_executable", None) or sys.executable


@dataclass(frozen=True)
class LanguageSpec:
    key: str                      # stored in DB ("c")
    name: str                     # display name
    source_file: str              # file the student code is written to
    compile_cmd: list[str] | None # None for interpreted languages
    run_cmd: list[str]
    monaco_id: str                # Monaco language id for the editor
    toolchain: str                # executable that must exist on PATH
    docker_image: str = ""
    policy: str = ""              # key into sandbox.policy rules
    extra: dict = field(default_factory=dict)

    @property
    def available(self) -> bool:
        return shutil.which(self.toolchain) is not None


_c_flags = ["-std=c11", "-O0", "-Wall", "-Wextra", "-fdiagnostics-color=never"]
if IS_WINDOWS:
    # Static runtime: the child process needs no DLL search through the user's PATH.
    _c_flags += ["-static"]

LANGUAGES: dict[str, LanguageSpec] = {
    "c": LanguageSpec(
        key="c", name="C (C11)", source_file="main.c",
        compile_cmd=["gcc", *_c_flags, "{src}", "-o", "{exe}", "-lm"],
        run_cmd=["{exe}"], monaco_id="c", toolchain="gcc", docker_image="gcc:13", policy="c",
    ),
    # --- Future expansion: registered but only enabled when the toolchain exists ---
    "cpp": LanguageSpec(
        key="cpp", name="C++ (C++17)", source_file="main.cpp",
        compile_cmd=["g++", "-std=c++17", "-O0", "-Wall", *(["-static"] if IS_WINDOWS else []), "{src}", "-o", "{exe}"],
        run_cmd=["{exe}"], monaco_id="cpp", toolchain="g++", docker_image="gcc:13", policy="c",
    ),
    "python": LanguageSpec(
        key="python", name="Python 3", source_file="main.py", compile_cmd=None,
        run_cmd=[PYTHON_EXE if IS_WINDOWS else "python3", "-I", "-S", "{src}"], monaco_id="python",
        toolchain="python" if IS_WINDOWS else "python3", docker_image="python:3.12-slim", policy="python",
    ),
    "java": LanguageSpec(
        key="java", name="Java 17", source_file="Main.java",
        compile_cmd=["javac", "{src}"], run_cmd=["java", "-Xmx96m", "-cp", "{dir}", "Main"],
        monaco_id="java", toolchain="javac", docker_image="eclipse-temurin:17", policy="java",
    ),
}


def get_language(key: str) -> LanguageSpec:
    try:
        return LANGUAGES[key]
    except KeyError:
        raise ValueError(f"Unsupported language: {key}") from None
