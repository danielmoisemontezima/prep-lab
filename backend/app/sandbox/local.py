"""Local process sandbox.

Isolation layers for every execution:
  * fresh temporary working directory, deleted afterwards
  * minimal environment (no inherited secrets), stdin fed from the test only
  * wall-clock timeout, kills the whole process tree (infinite loops)
  * output cap (programs printing forever are killed)
  * Windows : Job Object - memory cap, 1 active process (no child processes / shells),
              CPU-time cap, kill-on-close, no crash dialogs
  * POSIX   : setrlimit (address space, CPU, file size, no new processes, no core
              dumps), new session, and a private network namespace via `unshare -n`
              when the kernel allows it
  * static source policy (sandbox/policy.py) rejects file/network/process APIs

For multi-tenant production use, switch to the Docker backend (PREPITD_SANDBOX=docker)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time

from .base import CompileResult, Limits, Program, RunResult, Sandbox, describe_exit_code
from .languages import EXE_NAME, IS_WINDOWS, LanguageSpec

if IS_WINDOWS:  # pragma: no cover - platform specific
    import ctypes
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _ntdll = ctypes.WinDLL("ntdll")

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class _BASIC_LIMIT(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD)]

    class _EXT_LIMIT(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _BASIC_LIMIT), ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]

    _JobObjectExtendedLimitInformation = 9
    _LIMIT_PROCESS_TIME = 0x2
    _LIMIT_ACTIVE_PROCESS = 0x8
    _LIMIT_PROCESS_MEMORY = 0x100
    _LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x400
    _LIMIT_KILL_ON_JOB_CLOSE = 0x2000
    _CREATE_SUSPENDED = 0x4
    _CREATE_NO_WINDOW = 0x08000000
    # No "program has stopped working" dialogs for crashing student programs.
    _k32.SetErrorMode(0x0001 | 0x0002 | 0x8000)

    class _Job:
        def __init__(self, memory_mb: int, cpu_s: float):
            self.handle = _k32.CreateJobObjectW(None, None)
            if not self.handle:
                raise OSError(ctypes.get_last_error(), "CreateJobObject failed")
            info = _EXT_LIMIT()
            b = info.BasicLimitInformation
            b.LimitFlags = (_LIMIT_PROCESS_MEMORY | _LIMIT_ACTIVE_PROCESS | _LIMIT_KILL_ON_JOB_CLOSE
                            | _LIMIT_DIE_ON_UNHANDLED_EXCEPTION | _LIMIT_PROCESS_TIME)
            b.ActiveProcessLimit = 1
            b.PerProcessUserTimeLimit = int(cpu_s * 10_000_000)  # 100ns units
            info.ProcessMemoryLimit = memory_mb * 1024 * 1024
            if not _k32.SetInformationJobObject(self.handle, _JobObjectExtendedLimitInformation,
                                                ctypes.byref(info), ctypes.sizeof(info)):
                raise OSError(ctypes.get_last_error(), "SetInformationJobObject failed")

        def assign_and_resume(self, proc: subprocess.Popen) -> None:
            h = wintypes.HANDLE(int(proc._handle))  # type: ignore[attr-defined]
            if not _k32.AssignProcessToJobObject(self.handle, h):
                raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
            _ntdll.NtResumeProcess(h)

        def peak_memory(self) -> int:
            info = _EXT_LIMIT()
            _k32.QueryInformationJobObject(self.handle, _JobObjectExtendedLimitInformation,
                                           ctypes.byref(info), ctypes.sizeof(info), None)
            return int(info.PeakProcessMemoryUsed)

        def kill(self) -> None:
            _k32.TerminateJobObject(self.handle, 1)

        def close(self) -> None:
            if self.handle:
                _k32.CloseHandle(self.handle)
                self.handle = None
else:
    import resource

_UNSHARE = None if IS_WINDOWS else shutil.which("unshare")
_unshare_ok: bool | None = None


def _unshare_works() -> bool:
    """Check once whether unprivileged network namespaces are permitted."""
    global _unshare_ok
    if _unshare_ok is None:
        _unshare_ok = False
        if _UNSHARE:
            try:
                r = subprocess.run([_UNSHARE, "-rn", "true"], capture_output=True, timeout=3)
                _unshare_ok = r.returncode == 0
            except Exception:
                _unshare_ok = False
    return _unshare_ok


def _child_env(workdir: str) -> dict[str, str]:
    env = {"PATH": os.environ.get("PATH", ""), "TEMP": workdir, "TMP": workdir, "HOME": workdir, "LANG": "C"}
    if IS_WINDOWS:
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
    return env


class _CappedReader(threading.Thread):
    """Drains a pipe, keeping at most `cap` bytes; signals when the cap is exceeded."""

    def __init__(self, stream, cap: int, on_overflow):
        super().__init__(daemon=True)
        self.stream, self.cap, self.on_overflow = stream, cap, on_overflow
        self.chunks: list[bytes] = []
        self.size = 0
        self.overflow = False

    def run(self) -> None:
        try:
            while True:
                chunk = self.stream.read1(8192) if hasattr(self.stream, "read1") else self.stream.read(8192)
                if not chunk:
                    break
                if self.size < self.cap:
                    self.chunks.append(chunk[: self.cap - self.size])
                self.size += len(chunk)
                if self.size > self.cap and not self.overflow:
                    self.overflow = True
                    self.on_overflow()
        except (OSError, ValueError):
            pass

    def text(self) -> str:
        return b"".join(self.chunks).decode("utf-8", errors="replace").replace("\r\n", "\n")


def _resolve_run_as(username: str) -> tuple[int, int] | None:
    """(uid, gid) of the dedicated sandbox account, when configured and usable.

    Running student code under its own unprivileged uid means it cannot read the
    server's secrets, database or the hidden tests even if it slips past the static
    policy. Requires POSIX and a server process allowed to switch uid (root, or
    CAP_SETUID/CAP_SETGID as in the provided Docker image)."""
    if not username or IS_WINDOWS:
        return None
    import pwd
    try:
        pw = pwd.getpwnam(username)
    except KeyError:
        print(f"[sandbox] user '{username}' does not exist - running student code as the server user", flush=True)
        return None
    if os.geteuid() != 0:
        print("[sandbox] PREPITD_SANDBOX_USER needs a root server process - ignoring", flush=True)
        return None
    return pw.pw_uid, pw.pw_gid


class LocalSandbox(Sandbox):
    name = "local"

    def __init__(self, max_parallel: int = 4, run_as_user: str = ""):
        self._slots = threading.BoundedSemaphore(max_parallel)
        self._run_as = _resolve_run_as(run_as_user)

    def _as_sandbox_user(self) -> dict:
        if not self._run_as:
            return {}
        uid, gid = self._run_as
        return {"user": uid, "group": gid, "extra_groups": []}

    def _lock_down(self, workdir) -> None:
        """After compiling: workdir owned by the server again; the sandbox user may only
        execute/read the program, not modify it or list the directory."""
        if not self._run_as:
            return
        try:
            os.chown(workdir, 0, 0)          # take the directory back first, then its files
            os.chmod(workdir, 0o711)
            for f in workdir.iterdir():
                os.chown(f, 0, 0, follow_symlinks=False)
                if not f.is_symlink():
                    os.chmod(f, 0o755)
        except OSError as e:  # pragma: no cover - misconfigured capabilities
            print(f"[sandbox] could not lock down {workdir}: {e}", flush=True)

    # ---------------------------------------------------------------- build
    def build(self, language: LanguageSpec, source: str, limits: Limits) -> Program:
        workdir = self.new_workdir()
        program = Program(language=language, workdir=workdir)
        (workdir / language.source_file).write_text(source, encoding="utf-8")
        if self._run_as:  # the compiler itself also runs as the sandbox user
            os.chown(workdir, *self._run_as)
            os.chown(workdir / language.source_file, *self._run_as)
        if language.compile_cmd is None:
            program.compile = CompileResult(ok=True)
            self._lock_down(workdir)
            return program
        cmd = self._expand(language.compile_cmd, program)
        start = time.perf_counter()
        try:
            with self._slots:
                # LC_ALL=C: plain ASCII quotes in diagnostics (the tutor's rules match on them)
                r = subprocess.run(cmd, cwd=workdir, capture_output=True, timeout=limits.time_s,
                                   env={**os.environ, "LC_ALL": "C", "LANG": "C"},
                                   creationflags=_CREATE_NO_WINDOW if IS_WINDOWS else 0,
                                   **self._as_sandbox_user())
            out = (r.stdout + r.stderr).decode("utf-8", errors="replace").replace("\r\n", "\n")
            out = out.replace(str(workdir) + os.sep, "").replace(str(workdir), ".")
            program.compile = CompileResult(ok=r.returncode == 0, output=out.strip(),
                                            duration_ms=int((time.perf_counter() - start) * 1000))
        except subprocess.TimeoutExpired:
            program.compile = CompileResult(ok=False, output="Compilation timed out.")
        except FileNotFoundError:
            program.compile = CompileResult(
                ok=False, output=f"Compiler '{language.toolchain}' not found on the server. Ask your teacher to install it.")
        finally:
            self._lock_down(workdir)
        return program

    # ------------------------------------------------------------------ run
    def run(self, program: Program, stdin: str, limits: Limits) -> RunResult:
        if not program.compile.ok:
            return RunResult(status="internal_error", message="Program was not compiled")
        cmd = self._expand(program.language.run_cmd, program)
        if not IS_WINDOWS and _unshare_works():
            cmd = [_UNSHARE, "-rn", "--", *cmd]  # private, empty network namespace
        with self._slots:
            return self._run_isolated(cmd, str(program.workdir), stdin, limits)

    def _run_isolated(self, cmd: list[str], workdir: str, stdin: str, limits: Limits) -> RunResult:
        job = None
        popen_kwargs: dict = dict(cwd=workdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, env=_child_env(workdir))
        if IS_WINDOWS:
            job = _Job(limits.memory_mb, limits.time_s + 0.5)
            popen_kwargs["creationflags"] = _CREATE_SUSPENDED | _CREATE_NO_WINDOW
        else:
            popen_kwargs["preexec_fn"] = self._posix_limits(limits)
            popen_kwargs["start_new_session"] = True
            popen_kwargs.update(self._as_sandbox_user())

        start = time.perf_counter()
        try:
            proc = subprocess.Popen(cmd, **popen_kwargs)
        except OSError as e:
            if job:
                job.close()
            return RunResult(status="internal_error", message=f"Could not start program: {e}")

        killed = {"reason": ""}

        def kill(reason: str) -> None:
            if not killed["reason"]:
                killed["reason"] = reason
            try:
                if job:
                    job.kill()
                else:
                    os.killpg(proc.pid, 9)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

        try:
            if job:
                job.assign_and_resume(proc)
        except OSError as e:
            proc.kill()
            job.close()
            return RunResult(status="internal_error", message=f"Sandbox setup failed: {e}")

        out_r = _CappedReader(proc.stdout, limits.max_output_bytes, lambda: kill("output_limit"))
        err_r = _CappedReader(proc.stderr, limits.max_output_bytes, lambda: kill("output_limit"))
        out_r.start()
        err_r.start()

        def feed() -> None:
            try:
                data = stdin if stdin.endswith("\n") or not stdin else stdin + "\n"
                proc.stdin.write(data.encode())
                proc.stdin.close()
            except (OSError, ValueError):
                pass

        feeder = threading.Thread(target=feed, daemon=True)
        feeder.start()
        try:
            proc.wait(timeout=limits.time_s)
        except subprocess.TimeoutExpired:
            kill("timeout")
            proc.wait()
        elapsed = int((time.perf_counter() - start) * 1000)
        out_r.join(1)
        err_r.join(1)

        peak = 0
        if job:
            peak = job.peak_memory()
            job.close()

        code = proc.returncode
        stdout, stderr = out_r.text(), err_r.text()
        if killed["reason"] == "timeout":
            return RunResult("timeout", stdout, stderr, code, elapsed,
                             f"Time limit exceeded ({limits.time_s:g}s). Is there an infinite loop, "
                             "or is your program waiting for input that never comes?")
        if killed["reason"] == "output_limit":
            return RunResult("output_limit", stdout, stderr, code, elapsed,
                             "Output limit exceeded: your program printed too much (infinite loop with printf?).")
        mem_limit = limits.memory_mb * 1024 * 1024
        if code != 0 and (peak >= mem_limit * 0.95 or (not IS_WINDOWS and code == -9)):
            return RunResult("memory_limit", stdout, stderr, code, elapsed,
                             f"Memory limit exceeded ({limits.memory_mb} MB).")
        if IS_WINDOWS and code is not None and (code & 0xFFFFFFFF) == 0xC0000044:
            return RunResult("timeout", stdout, stderr, code, elapsed, "CPU time limit exceeded.")
        if code != 0:
            return RunResult("runtime_error", stdout, stderr, code, elapsed, describe_exit_code(code))
        return RunResult("ok", stdout, stderr, code, elapsed)

    @staticmethod
    def _posix_limits(limits: Limits):  # pragma: no cover - runs in the child
        mem = limits.memory_mb * 1024 * 1024
        cpu = int(limits.time_s) + 1

        def apply() -> None:
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
            if hasattr(resource, "RLIMIT_NPROC") and os.getuid() != 0:
                # fork() fails once the per-user process count reaches the limit; exec()
                # (which starts the student program) is unaffected -> no fork bombs.
                try:
                    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
                except (ValueError, OSError):
                    pass
        return apply

    @staticmethod
    def _expand(cmd: list[str], program: Program) -> list[str]:
        exe = str(program.workdir / EXE_NAME)
        src = program.language.source_file
        return [c.replace("{src}", src).replace("{exe}", exe).replace("{dir}", str(program.workdir)) for c in cmd]


def default_python() -> str:
    return sys.executable
