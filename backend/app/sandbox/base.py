"""Sandbox abstraction. The grader only talks to `Sandbox`, so the execution backend
(local process isolation today, Docker/remote workers later) is swappable via the
PREPITD_SANDBOX setting."""
from __future__ import annotations

import shutil
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from .languages import LanguageSpec


@dataclass
class Limits:
    time_s: float = 2.0
    memory_mb: int = 128
    max_output_bytes: int = 64 * 1024


@dataclass
class CompileResult:
    ok: bool
    output: str = ""
    duration_ms: int = 0


@dataclass
class RunResult:
    # ok | runtime_error | timeout | memory_limit | output_limit | internal_error
    status: str
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    time_ms: int = 0
    message: str = ""


@dataclass
class Program:
    """A compiled (or ready-to-interpret) program living in an isolated temp directory."""
    language: LanguageSpec
    workdir: Path
    compile: CompileResult = field(default_factory=lambda: CompileResult(ok=False))

    def cleanup(self) -> None:
        shutil.rmtree(self.workdir, ignore_errors=True)

    def __enter__(self) -> Program:
        return self

    def __exit__(self, *exc) -> None:
        self.cleanup()


class Sandbox(ABC):
    name = "abstract"

    def new_workdir(self) -> Path:
        return Path(tempfile.mkdtemp(prefix="prepitd_"))

    @abstractmethod
    def build(self, language: LanguageSpec, source: str, limits: Limits) -> Program:
        """Write the source to a fresh directory and compile it."""

    @abstractmethod
    def run(self, program: Program, stdin: str, limits: Limits) -> RunResult:
        """Execute the program once with the given stdin under the limits."""


def describe_exit_code(code: int | None) -> str:
    """Translate crash codes into messages a beginner can act on."""
    if code is None:
        return ""
    windows = {
        0xC0000005: "Segmentation fault: your program accessed invalid memory (check array indexes and pointers).",
        0xC00000FD: "Stack overflow: probably infinite recursion or a huge local array.",
        0xC0000094: "Division by zero.",
        0xC0000409: "Buffer overrun detected (writing past the end of an array/string).",
        0xC0000374: "Heap corruption detected.",
        0xC000001D: "Illegal instruction.",
    }
    posix = {
        -11: "Segmentation fault: your program accessed invalid memory (check array indexes and pointers).",
        -8: "Floating point exception (often an integer division by zero).",
        -6: "Program aborted (assertion failed or memory corruption).",
        -9: "Program was killed (time or memory limit).",
        -24: "CPU time limit exceeded.",
        -25: "Output file size limit exceeded.",
    }
    ucode = code & 0xFFFFFFFF
    if ucode in windows:
        return windows[ucode]
    if code in posix:
        return posix[code]
    return f"Program exited with code {code}. A successful program ends with exit code 0 (in C: return 0; at the end of main)."
