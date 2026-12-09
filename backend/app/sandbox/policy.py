"""Static source policy - the first of several defence layers.

Before compiling, student code is scanned (with comments and string literals removed)
for headers and calls that a first-year exercise never needs but that could touch the
file system, the network or spawn processes. The OS-level sandbox (job objects /
rlimits / Docker) still applies even if something slips past this filter."""
from __future__ import annotations

import re

_C_FORBIDDEN_HEADERS = {
    "windows.h", "winsock.h", "winsock2.h", "ws2tcpip.h", "wininet.h", "winhttp.h", "process.h",
    "io.h", "direct.h", "unistd.h", "fcntl.h", "dirent.h", "signal.h", "pthread.h", "spawn.h",
    "sys/socket.h", "sys/types.h", "sys/stat.h", "sys/wait.h", "sys/mman.h", "sys/ptrace.h",
    "netinet/in.h", "arpa/inet.h", "netdb.h", "dlfcn.h", "threads.h", "shellapi.h",
}
_C_FORBIDDEN_CALLS = {
    "system", "popen", "_popen", "fork", "vfork", "execl", "execlp", "execle", "execv", "execvp",
    "execve", "_execl", "_execv", "_spawnl", "_spawnv", "spawnl", "spawnv", "remove", "rename",
    "unlink", "_unlink", "rmdir", "_rmdir", "mkdir", "_mkdir", "chdir", "fopen", "freopen",
    "fopen_s", "_wfopen", "open", "_open", "creat", "tmpfile", "tmpnam", "socket", "connect",
    "bind", "listen", "accept", "kill", "raise", "signal", "dlopen", "LoadLibrary", "LoadLibraryA",
    "CreateProcess", "CreateProcessA", "ShellExecute", "ShellExecuteA", "WinExec", "DeleteFile",
    "DeleteFileA", "ptrace", "mmap", "VirtualAlloc", "CreateThread", "pthread_create", "setjmp", "longjmp",
}

_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.MULTILINE)
_LOCAL_INCLUDE_RE = re.compile(r'^\s*#\s*(include\s*"|include_next|embed|line)', re.MULTILINE)
_SUSPICIOUS_PP_RE = re.compile(r"__has_include|\.incbin|_Pragma|#\s*pragma\s+(GCC\s+)?(push_options|optimize|system_header)")
_IDENT_CALL_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_ASM_RE = re.compile(r"\b(__asm__|__asm|asm)\b")


def strip_c_comments_and_strings(src: str) -> str:
    """Replace comments, string and char literals with spaces (keeps line numbers)."""
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i < n and not (src[i] == "*" and i + 1 < n and src[i + 1] == "/"):
                out.append("\n" if src[i] == "\n" else " ")
                i += 1
            i += 2
        elif c in "\"'":
            quote = c
            out.append(quote)
            i += 1
            while i < n and src[i] != quote and src[i] != "\n":
                if src[i] == "\\":
                    i += 1
                i += 1
            out.append(quote)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def check_c(source: str) -> list[str]:
    problems: list[str] = []
    for m in _LOCAL_INCLUDE_RE.finditer(source):
        problems.append(f"line {_line_of(source, m.start())}: only standard headers like #include <stdio.h> are allowed")
    if _SUSPICIOUS_PP_RE.search(source):
        problems.append("this preprocessor feature is not allowed in exercises")
    for m in _INCLUDE_RE.finditer(source):
        header = m.group(1).strip().lower()
        if header.startswith("/") or ".." in header or ":" in header or "\\" in header:
            problems.append(f"line {_line_of(source, m.start())}: include paths must be standard headers")
        elif header in _C_FORBIDDEN_HEADERS:
            problems.append(f"line {_line_of(source, m.start())}: #include <{header}> is not allowed in exercises")
    clean = strip_c_comments_and_strings(source)
    clean_no_pp = re.sub(r"^\s*#.*$", "", clean, flags=re.MULTILINE)
    for m in _IDENT_CALL_RE.finditer(clean_no_pp):
        name = m.group(1)
        if name in _C_FORBIDDEN_CALLS:
            problems.append(f"line {_line_of(clean_no_pp, m.start())}: call to '{name}()' is not allowed in the sandbox")
    if _ASM_RE.search(clean_no_pp):
        problems.append("inline assembly is not allowed")
    # de-duplicate, keep order
    return list(dict.fromkeys(problems))


def check_python(source: str) -> list[str]:
    banned = re.compile(r"\b(import\s+(os|subprocess|socket|shutil|ctypes|sys)|from\s+(os|subprocess|socket|shutil|ctypes)\b|open\s*\(|__import__|eval\s*\(|exec\s*\()")
    return [f"line {_line_of(source, m.start())}: '{m.group(0).strip()}' is not allowed" for m in banned.finditer(source)]


def check_java(source: str) -> list[str]:
    banned = re.compile(r"\b(Runtime|ProcessBuilder|java\.io\.File|java\.nio|java\.net|Socket|System\.exit)\b")
    return [f"line {_line_of(source, m.start())}: '{m.group(0)}' is not allowed" for m in banned.finditer(source)]


POLICIES = {"c": check_c, "python": check_python, "java": check_java}


def check_source(policy: str, source: str) -> list[str]:
    fn = POLICIES.get(policy)
    return fn(source) if fn else []
