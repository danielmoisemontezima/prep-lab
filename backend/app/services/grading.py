"""Automatic grading engine: policy check -> compile -> run every enabled test -> compare -> report."""
from __future__ import annotations

import math
import time
from collections import Counter

from ..config import settings
from ..models import Exercise, Submission, TestCase
from ..sandbox import Limits, check_source, default_limits, get_language, get_sandbox

FAIL_STATUSES = ("wrong_answer", "runtime_error", "timeout", "memory_limit", "output_limit")


# ------------------------------------------------------------- comparison
def _normalize(text: str) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def _is_number(tok: str) -> bool:
    try:
        float(tok)
        return True
    except ValueError:
        return False


def outputs_match(expected: str, actual: str, mode: str = "normalized") -> bool:
    """exact: byte-for-byte | normalized: ignore trailing spaces & blank lines at the end
    tokens: ignore all whitespace differences | numeric: tokens, numbers within 1e-2 (rel 1e-6)"""
    if mode == "exact":
        return expected == actual
    if mode == "normalized":
        return _normalize(expected) == _normalize(actual)
    exp_t, act_t = expected.split(), actual.split()
    if mode == "tokens":
        return exp_t == act_t
    if mode == "numeric":
        if len(exp_t) != len(act_t):
            return False
        for e, a in zip(exp_t, act_t):
            if _is_number(e) and _is_number(a):
                if not math.isclose(float(e), float(a), rel_tol=1e-6, abs_tol=1e-2):
                    return False
            elif e != a:
                return False
        return True
    return _normalize(expected) == _normalize(actual)


def diff_hint(expected: str, actual: str) -> str:
    """Short, beginner-friendly explanation of how two outputs differ."""
    e, a = _normalize(expected), _normalize(actual)
    if not a:
        return "Your program printed nothing. Did you forget printf?"
    if e.lower() == a.lower():
        return "Almost! Only upper/lower case differs."
    if e.split() == a.split():
        return "Almost! Only spacing or line breaks differ."
    el, al = e.split("\n"), a.split("\n")
    for i, (x, y) in enumerate(zip(el, al), 1):
        if x != y:
            return f"First difference on line {i}."
    if len(al) < len(el):
        return f"Your output is missing {len(el) - len(al)} line(s)."
    return f"Your output has {len(al) - len(el)} extra line(s)."


# ------------------------------------------------------------- helpers
def _compile_limits() -> Limits:
    return Limits(time_s=settings.compile_timeout_s, memory_mb=1024)


def precheck(language: str, code: str) -> list[str]:
    if len(code.encode()) > settings.max_source_bytes:
        return [f"Source code is too large (max {settings.max_source_bytes // 1024} KB)."]
    return check_source(get_language(language).policy, code)


def compile_only(language: str, code: str) -> dict:
    problems = precheck(language, code)
    if problems:
        return {"ok": False, "status": "policy_violation", "output": "\n".join(problems), "duration_ms": 0}
    spec = get_language(language)
    with get_sandbox().build(spec, code, _compile_limits()) as prog:
        c = prog.compile
        return {"ok": c.ok, "status": "compiled" if c.ok else "compile_error", "output": c.output,
                "duration_ms": c.duration_ms}


def run_custom(language: str, code: str, stdin: str) -> dict:
    """'Run' button: compile then execute once with the student's own input."""
    problems = precheck(language, code)
    if problems:
        return {"status": "policy_violation", "compile_output": "\n".join(problems), "stdout": "", "stderr": "",
                "exit_code": None, "time_ms": 0, "message": "Your code uses features that are blocked in the sandbox."}
    spec = get_language(language)
    with get_sandbox().build(spec, code, _compile_limits()) as prog:
        if not prog.compile.ok:
            return {"status": "compile_error", "compile_output": prog.compile.output, "stdout": "", "stderr": "",
                    "exit_code": None, "time_ms": 0, "message": "Compilation failed."}
        r = get_sandbox().run(prog, stdin, default_limits())
        return {"status": r.status, "compile_output": prog.compile.output, "stdout": r.stdout, "stderr": r.stderr,
                "exit_code": r.exit_code, "time_ms": r.time_ms, "message": r.message}


# ------------------------------------------------------------- grading
def grade(exercise: Exercise, code: str, tests: list[TestCase] | None = None) -> dict:
    """Grade code against the exercise's enabled tests. Returns the full (teacher-level)
    report; use `student_view()` before sending it to a student."""
    started = time.perf_counter()
    tests = [t for t in (tests if tests is not None else exercise.tests) if t.enabled]
    total_weight = sum(max(t.weight, 0) for t in tests) or 1
    report = {"status": "", "score": 0.0, "passed": 0, "total": len(tests), "compile_output": "", "results": [],
              "duration_ms": 0}

    problems = precheck(exercise.language, code)
    if problems:
        report.update(status="policy_violation", compile_output="\n".join(problems))
        return report

    spec = get_language(exercise.language)
    sandbox = get_sandbox()
    with sandbox.build(spec, code, _compile_limits()) as prog:
        report["compile_output"] = prog.compile.output
        if not prog.compile.ok:
            report["status"] = "compile_error"
            report["duration_ms"] = int((time.perf_counter() - started) * 1000)
            return report
        earned = 0
        for idx, t in enumerate(tests, 1):
            r = sandbox.run(prog, t.input, default_limits())
            ok = r.status == "ok" and outputs_match(t.expected, r.stdout, t.compare_mode)
            status = "passed" if ok else ("wrong_answer" if r.status == "ok" else r.status)
            if ok:
                earned += max(t.weight, 0)
                report["passed"] += 1
            report["results"].append({
                "index": idx, "test_id": t.id, "name": t.name or f"Test {idx}", "hidden": t.hidden,
                "passed": ok, "status": status, "input": t.input, "expected": t.expected,
                "actual": r.stdout[:4000], "stderr": r.stderr[:2000], "exit_code": r.exit_code,
                "time_ms": r.time_ms,
                "message": r.message or ("" if ok else diff_hint(t.expected, r.stdout)),
                "failure_hint": "" if ok else t.failure_hint,
            })
    report["score"] = round(100.0 * earned / total_weight, 1) if tests else 0.0
    if tests and report["passed"] == len(tests):
        report["status"] = "accepted"
    elif report["passed"] > 0:
        report["status"] = "partial"
    elif tests:
        fails = Counter(r["status"] for r in report["results"])
        report["status"] = fails.most_common(1)[0][0]
    else:
        report["status"] = "no_tests"
    report["duration_ms"] = int((time.perf_counter() - started) * 1000)
    return report


def student_view(results: list[dict]) -> list[dict]:
    """Strip hidden-test data. Students learn *that* a hidden test failed and why in
    general terms (timeout, crash, teacher hint) - never its input or expected output."""
    out = []
    for r in results:
        if r.get("hidden"):
            out.append({
                "index": r["index"], "name": f"Hidden test {r['index']}", "hidden": True, "passed": r["passed"],
                "status": r["status"], "time_ms": r.get("time_ms", 0),
                "message": "" if r["passed"] else _hidden_message(r),
                "failure_hint": r.get("failure_hint", ""),
            })
        else:
            out.append({k: r.get(k) for k in ("index", "name", "hidden", "passed", "status", "input", "expected",
                                              "actual", "stderr", "exit_code", "time_ms", "message", "failure_hint")})
    return out


def _hidden_message(r: dict) -> str:
    if r["status"] == "wrong_answer":
        return "Wrong answer on a hidden case. Think about edge cases (zero, negative numbers, limits)."
    return r.get("message") or r["status"].replace("_", " ")


def submission_from_report(user_id: int, exercise: Exercise, code: str, report: dict) -> Submission:
    return Submission(
        user_id=user_id, exercise_id=exercise.id, language=exercise.language, code=code,
        status=report["status"], score=report["score"], passed=report["passed"], total=report["total"],
        compile_output=report["compile_output"], results=report["results"], duration_ms=report["duration_ms"],
    )
