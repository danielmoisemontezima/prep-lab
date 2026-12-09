"""Model -> JSON. The *only* place deciding what each role may see.

Rule: student-facing serializers never include hidden tests, expected outputs of hidden
tests, or reference solutions."""
from __future__ import annotations

import datetime as dt

from .models import Exercise, Module, Submission, TestCase, User
from .services.grading import student_view


def iso(d: dt.datetime | dt.date | None) -> str | None:
    if d is None:
        return None
    if isinstance(d, dt.datetime):
        return d.isoformat() + "Z"
    return d.isoformat()


def level_for_xp(xp: int) -> dict:
    """Level n needs 50*n*(n+1)/2 XP total: 0, 50, 150, 300, 500 ..."""
    level, need = 1, 50
    total = 0
    while xp >= total + need:
        total += need
        level += 1
        need = 50 * level
    return {"level": level, "xp_into_level": xp - total, "xp_for_next": need}


def user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "email": u.email, "role": u.role,
            "is_active": u.is_active, "xp": u.xp, "created_at": iso(u.created_at),
            "last_active_at": iso(u.last_active_at), **level_for_xp(u.xp)}


def module_out(m: Module) -> dict:
    return {"id": m.id, "code": m.code, "title": m.title, "description": m.description, "topics": m.topics,
            "order": m.order, "language": m.language, "icon": m.icon}


def public_examples(e: Exercise) -> list[dict]:
    """Examples shown in the instructions: explicit examples + visible sample tests."""
    out = [dict(x) for x in (e.examples or [])]
    for t in e.tests:
        if not t.hidden and t.enabled:
            out.append({"input": t.input, "output": t.expected, "explanation": ""})
    return out


def exercise_summary(e: Exercise) -> dict:
    return {"id": e.id, "code": e.code, "title": e.title, "difficulty": e.difficulty, "order": e.order,
            "language": e.language, "is_published": e.is_published, "module_id": e.module_id}


def exercise_student(e: Exercise) -> dict:
    enabled = [t for t in e.tests if t.enabled]
    return {**exercise_summary(e), "statement": e.statement, "concept": e.concept, "objectives": e.objectives,
            "constraints": e.constraints, "hints": e.hints, "starter_code": e.starter_code,
            "examples": public_examples(e), "test_count": len(enabled),
            "hidden_test_count": sum(1 for t in enabled if t.hidden),
            "module": {"id": e.module.id, "code": e.module.code, "title": e.module.title}}


def test_out(t: TestCase) -> dict:
    return {"id": t.id, "name": t.name, "input": t.input, "expected": t.expected, "hidden": t.hidden,
            "enabled": t.enabled, "compare_mode": t.compare_mode, "weight": t.weight, "order": t.order,
            "failure_hint": t.failure_hint}


def exercise_teacher(e: Exercise) -> dict:
    return {**exercise_summary(e), "statement": e.statement, "concept": e.concept, "objectives": e.objectives,
            "examples": e.examples, "constraints": e.constraints, "hints": e.hints,
            "starter_code": e.starter_code, "solution_code": e.solution_code,
            "created_at": iso(e.created_at), "updated_at": iso(e.updated_at),
            "tests": [test_out(t) for t in e.tests],
            "module": {"id": e.module.id, "code": e.module.code, "title": e.module.title}}


def exercise_export(e: Exercise) -> dict:
    return {"code": e.code, "title": e.title, "difficulty": e.difficulty, "order": e.order, "language": e.language,
            "statement": e.statement, "concept": e.concept, "objectives": e.objectives, "examples": e.examples,
            "constraints": e.constraints, "hints": e.hints, "starter_code": e.starter_code,
            "solution_code": e.solution_code, "is_published": e.is_published,
            "tests": [{k: v for k, v in test_out(t).items() if k != "id"} for t in e.tests]}


def submission_brief(s: Submission) -> dict:
    return {"id": s.id, "exercise_id": s.exercise_id, "status": s.status, "score": s.score, "passed": s.passed,
            "total": s.total, "xp_awarded": s.xp_awarded, "created_at": iso(s.created_at),
            "duration_ms": s.duration_ms}


def submission_student(s: Submission) -> dict:
    return {**submission_brief(s), "code": s.code, "compile_output": s.compile_output,
            "results": student_view(s.results or [])}


def submission_teacher(s: Submission) -> dict:
    return {**submission_brief(s), "code": s.code, "language": s.language, "compile_output": s.compile_output,
            "results": s.results or [],
            "user": {"id": s.user.id, "username": s.user.username, "full_name": s.user.full_name},
            "exercise": {"id": s.exercise.id, "code": s.exercise.code, "title": s.exercise.title}}
