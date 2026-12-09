"""Code execution sandbox package. Use `get_sandbox()`; never spawn student code directly."""
from __future__ import annotations

from functools import lru_cache

from ..config import settings
from .base import CompileResult, Limits, Program, RunResult, Sandbox
from .languages import LANGUAGES, LanguageSpec, get_language
from .policy import check_source

__all__ = ["CompileResult", "Limits", "Program", "RunResult", "Sandbox", "LANGUAGES", "LanguageSpec",
           "get_language", "check_source", "get_sandbox", "default_limits"]


@lru_cache(maxsize=1)
def get_sandbox() -> Sandbox:
    if settings.sandbox_backend == "docker":
        from .docker import DockerSandbox
        return DockerSandbox(settings.max_parallel_runs)
    from .local import LocalSandbox
    return LocalSandbox(settings.max_parallel_runs, settings.sandbox_user)


def default_limits() -> Limits:
    return Limits(time_s=settings.run_timeout_s, memory_mb=settings.memory_limit_mb,
                  max_output_bytes=settings.max_output_bytes)
