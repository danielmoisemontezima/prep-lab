"""Docker sandbox backend (PREPITD_SANDBOX=docker).

Each compile and each test run happens in a throw-away container:
  --network none        no network at all
  --memory / --pids-limit / --cpus   resource caps (fork bombs, memory hogs)
  --read-only + tmpfs    immutable filesystem; the code directory is mounted read-only at run time
  --cap-drop ALL, no-new-privileges, unprivileged user
The program/limit/result contract is identical to the local backend, so graders
and the API do not change. A remote worker pool can implement the same interface."""
from __future__ import annotations

import shutil
import subprocess
import threading
import time

from .base import CompileResult, Limits, Program, RunResult, Sandbox, describe_exit_code
from .languages import LanguageSpec

_COMMON = ["--rm", "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
           "--pids-limit", "32", "--cpus", "1", "--user", "65534:65534"]


class DockerSandbox(Sandbox):
    name = "docker"

    def __init__(self, max_parallel: int = 4):
        if not shutil.which("docker"):
            raise RuntimeError("PREPITD_SANDBOX=docker but the 'docker' CLI is not installed")
        self._slots = threading.BoundedSemaphore(max_parallel)

    def _image(self, language: LanguageSpec) -> str:
        return language.docker_image or "gcc:13"

    def build(self, language: LanguageSpec, source: str, limits: Limits) -> Program:
        workdir = self.new_workdir()
        workdir.chmod(0o777)
        program = Program(language=language, workdir=workdir)
        (workdir / language.source_file).write_text(source, encoding="utf-8")
        if language.compile_cmd is None:
            program.compile = CompileResult(ok=True)
            return program
        inner = [c.replace("{src}", language.source_file).replace("{exe}", "/box/prog").replace("{dir}", "/box")
                 for c in language.compile_cmd if c != "-static"]
        cmd = ["docker", "run", *_COMMON, "-e", "LC_ALL=C", "--memory", "512m", "-v", f"{workdir}:/box", "-w", "/box",
               self._image(language), *inner]
        start = time.perf_counter()
        try:
            with self._slots:
                r = subprocess.run(cmd, capture_output=True, timeout=limits.time_s + 30)
            out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
            program.compile = CompileResult(ok=r.returncode == 0, output=out.strip(),
                                            duration_ms=int((time.perf_counter() - start) * 1000))
        except subprocess.TimeoutExpired:
            program.compile = CompileResult(ok=False, output="Compilation timed out.")
        return program

    def run(self, program: Program, stdin: str, limits: Limits) -> RunResult:
        inner = [c.replace("{exe}", "/box/prog").replace("{src}", program.language.source_file).replace("{dir}", "/box")
                 for c in program.language.run_cmd]
        cmd = ["docker", "run", "-i", *_COMMON, "--read-only", "--tmpfs", "/tmp:size=8m",
               "--memory", f"{limits.memory_mb}m", "--memory-swap", f"{limits.memory_mb}m",
               "-v", f"{program.workdir}:/box:ro", "-w", "/box", self._image(program.language),
               "timeout", "-s", "KILL", f"{limits.time_s:g}", *inner]
        start = time.perf_counter()
        try:
            with self._slots:
                r = subprocess.run(cmd, input=stdin.encode(), capture_output=True, timeout=limits.time_s + 10)
        except subprocess.TimeoutExpired:
            return RunResult("timeout", message=f"Time limit exceeded ({limits.time_s:g}s).")
        elapsed = int((time.perf_counter() - start) * 1000)
        stdout = r.stdout[: limits.max_output_bytes].decode("utf-8", errors="replace")
        stderr = r.stderr[: limits.max_output_bytes].decode("utf-8", errors="replace")
        if len(r.stdout) > limits.max_output_bytes:
            return RunResult("output_limit", stdout, stderr, r.returncode, elapsed, "Output limit exceeded.")
        if r.returncode == 137:
            return RunResult("timeout", stdout, stderr, r.returncode, elapsed,
                             f"Time or memory limit exceeded ({limits.time_s:g}s / {limits.memory_mb} MB).")
        if r.returncode != 0:
            return RunResult("runtime_error", stdout, stderr, r.returncode, elapsed,
                             describe_exit_code(r.returncode - 256 if r.returncode > 128 else r.returncode))
        return RunResult("ok", stdout, stderr, 0, elapsed)
