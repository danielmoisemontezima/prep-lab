"""Teacher dashboard API: students, submissions review, exercise + hidden test management, analytics."""
from __future__ import annotations

import datetime as dt
import re
from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_teacher
from ..models import Exercise, Module, Progress, Submission, TestCase, User, UserBadge, utcnow
from ..sandbox import LANGUAGES
from ..schemas import (ExerciseIn, ExerciseUpdate, ImportIn, ModuleIn, ModuleUpdate, TestCaseIn, TestCaseUpdate,
                       ValidateIn)
from ..serializers import (exercise_export, exercise_summary, exercise_teacher, iso, module_out, submission_brief,
                           submission_teacher, test_out, user_out)
from ..services import gamification, grading
from .learn import leaderboard_rows, user_stats

router = APIRouter(prefix="/api/teacher", tags=["teacher"], dependencies=[Depends(require_teacher)])


def _get(db: Session, model, obj_id: int, what: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{what} not found")
    return obj


# =================================================================== overview
@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    students = db.scalars(select(User).where(User.role == "student")).all()
    student_ids = [s.id for s in students]
    week_ago = utcnow() - dt.timedelta(days=7)
    subs = db.execute(select(Submission.created_at, Submission.status, Submission.score)
                      .where(Submission.user_id.in_(student_ids))).all() if student_ids else []
    per_day: Counter = Counter()
    start = dt.date.today() - dt.timedelta(days=13)
    for created, _, _ in subs:
        if created.date() >= start:
            per_day[created.date().isoformat()] += 1
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    mod_stats = []
    comps = {s.id: gamification.module_completion(db, s.id) for s in students}
    for m in modules:
        values = [comps[s.id][m.id]["completion"] for s in students]
        mod_stats.append({**module_out(m),
                          "avg_completion": round(sum(values) / len(values), 1) if values else 0.0,
                          "students_passed": sum(1 for v in values if v >= 80)})
    return {
        "students": len(students),
        "active_7d": sum(1 for s in students if s.last_active_at and s.last_active_at >= week_ago),
        "submissions": len(subs),
        "submissions_7d": sum(1 for c, _, _ in subs if c >= week_ago),
        "avg_score": round(sum(s for _, _, s in subs) / len(subs), 1) if subs else 0.0,
        "acceptance_rate": round(100.0 * sum(1 for _, st, _ in subs if st == "accepted") / len(subs), 1) if subs else 0.0,
        "status_breakdown": dict(Counter(st for _, st, _ in subs)),
        "per_day": [{"day": (start + dt.timedelta(days=i)).isoformat(),
                     "count": per_day.get((start + dt.timedelta(days=i)).isoformat(), 0)} for i in range(14)],
        "modules": mod_stats,
        "top_students": leaderboard_rows(db)[:5],
    }


# =================================================================== students
@router.get("/students")
def students(db: Session = Depends(get_db)):
    rows = {r["user_id"]: r for r in leaderboard_rows(db)}
    out = []
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    for u in db.scalars(select(User).where(User.role == "student").order_by(User.full_name)):
        unlocked = gamification.module_unlock_map(db, u)
        current = next((m for m in reversed(modules) if unlocked.get(m.id)), None)
        stats = user_stats(db, u.id)
        cur, _ = gamification.current_streak(db, u.id)
        out.append({**user_out(u), **stats, "rank": rows.get(u.id, {}).get("rank"), "streak": cur,
                    "current_module": current.code if current else None})
    return out


@router.get("/students/{user_id}")
def student_detail(user_id: int, db: Session = Depends(get_db)):
    u = _get(db, User, user_id, "Student")
    prog = {p.exercise_id: p for p in db.scalars(select(Progress).where(Progress.user_id == u.id))}
    comp = gamification.module_completion(db, u.id)
    unlocked = gamification.module_unlock_map(db, u)
    modules = []
    for m in db.scalars(select(Module).order_by(Module.order)):
        modules.append({**module_out(m), **comp[m.id], "unlocked": unlocked[m.id], "exercises": [{
            **exercise_summary(e), "best_score": prog[e.id].best_score if e.id in prog else None,
            "attempts": prog[e.id].attempts if e.id in prog else 0,
            "solved_at": iso(prog[e.id].solved_at) if e.id in prog else None} for e in m.exercises]})
    owned = {b.badge_key: b.awarded_at for b in db.scalars(select(UserBadge).where(UserBadge.user_id == u.id))}
    subs = db.scalars(select(Submission).where(Submission.user_id == u.id)
                      .order_by(Submission.created_at.desc()).limit(100)).all()
    cur, longest = gamification.current_streak(db, u.id)
    return {"user": user_out(u), "stats": user_stats(db, u.id), "streak": {"current": cur, "longest": longest},
            "modules": modules,
            "badges": [gamification.badge_dict(gamification.BADGES[k], at) for k, at in owned.items()
                       if k in gamification.BADGES],
            "submissions": [{**submission_brief(s), "exercise_code": s.exercise.code,
                             "exercise_title": s.exercise.title} for s in subs]}


# =================================================================== submissions
@router.get("/submissions")
def list_submissions(exercise_id: int | None = None, user_id: int | None = None, status_: str | None = Query(None, alias="status"),
                     limit: int = Query(50, le=500), offset: int = 0, db: Session = Depends(get_db)):
    q = select(Submission)
    if exercise_id:
        q = q.where(Submission.exercise_id == exercise_id)
    if user_id:
        q = q.where(Submission.user_id == user_id)
    if status_:
        q = q.where(Submission.status == status_)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    subs = db.scalars(q.order_by(Submission.created_at.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "items": [{
        **submission_brief(s), "user": {"id": s.user.id, "full_name": s.user.full_name, "username": s.user.username},
        "exercise": {"id": s.exercise.id, "code": s.exercise.code, "title": s.exercise.title}} for s in subs]}


@router.get("/submissions/{submission_id}")
def get_submission(submission_id: int, db: Session = Depends(get_db)):
    return submission_teacher(_get(db, Submission, submission_id, "Submission"))


@router.post("/submissions/{submission_id}/regrade")
def regrade(submission_id: int, db: Session = Depends(get_db)):
    """Re-run a submission against the current tests (after a teacher fixes a test).
    The stored submission is not changed; the fresh report is returned for comparison."""
    s = _get(db, Submission, submission_id, "Submission")
    return grading.grade(s.exercise, s.code)


# =================================================================== modules
@router.get("/modules")
def modules(db: Session = Depends(get_db)):
    out = []
    counts = dict(db.execute(select(Submission.exercise_id, func.count(Submission.id))
                             .group_by(Submission.exercise_id)).all())
    for m in db.scalars(select(Module).order_by(Module.order)):
        out.append({**module_out(m), "exercises": [{
            **exercise_summary(e), "tests": len(e.tests), "hidden_tests": sum(1 for t in e.tests if t.hidden),
            "disabled_tests": sum(1 for t in e.tests if not t.enabled), "submissions": counts.get(e.id, 0),
            "updated_at": iso(e.updated_at)} for e in m.exercises]})
    return {"modules": out, "languages": [{"key": k, "name": v.name, "available": v.available}
                                          for k, v in LANGUAGES.items()]}


@router.post("/modules", status_code=201)
def create_module(body: ModuleIn, db: Session = Depends(get_db)):
    if db.scalar(select(Module).where(Module.code == body.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Module {body.code} already exists")
    order = body.order or (db.scalar(select(func.max(Module.order))) or 0) + 1
    m = Module(**body.model_dump(exclude={"order"}), order=order)
    db.add(m)
    db.commit()
    return module_out(m)


@router.put("/modules/{module_id}")
def update_module(module_id: int, body: ModuleUpdate, db: Session = Depends(get_db)):
    m = _get(db, Module, module_id, "Module")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit()
    return module_out(m)


@router.delete("/modules/{module_id}")
def delete_module(module_id: int, db: Session = Depends(get_db)):
    m = _get(db, Module, module_id, "Module")
    if m.exercises:
        raise HTTPException(status.HTTP_409_CONFLICT, "Delete or move the module's exercises first")
    db.delete(m)
    db.commit()
    return {"ok": True}


# =================================================================== exercises
def _check_language(lang: str) -> None:
    if lang not in LANGUAGES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown language '{lang}'")


@router.get("/exercises/{exercise_id}")
def get_exercise(exercise_id: int, db: Session = Depends(get_db)):
    return exercise_teacher(_get(db, Exercise, exercise_id, "Exercise"))


@router.post("/exercises", status_code=201)
def create_exercise(body: ExerciseIn, db: Session = Depends(get_db)):
    _get(db, Module, body.module_id, "Module")
    _check_language(body.language)
    if db.scalar(select(Exercise).where(Exercise.code == body.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"An exercise with code {body.code} already exists")
    order = body.order or (db.scalar(select(func.max(Exercise.order)).where(Exercise.module_id == body.module_id)) or 0) + 1
    ex = Exercise(**body.model_dump(exclude={"tests", "order"}), order=order)
    db.add(ex)
    db.flush()
    for i, t in enumerate(body.tests, 1):
        db.add(TestCase(exercise_id=ex.id, **t.model_dump(exclude={"order"}), order=t.order or i))
    db.commit()
    db.refresh(ex)
    return exercise_teacher(ex)


@router.put("/exercises/{exercise_id}")
def update_exercise(exercise_id: int, body: ExerciseUpdate, db: Session = Depends(get_db)):
    ex = _get(db, Exercise, exercise_id, "Exercise")
    data = body.model_dump(exclude_unset=True)
    if "code" in data and data["code"] != ex.code and db.scalar(select(Exercise).where(Exercise.code == data["code"])):
        raise HTTPException(status.HTTP_409_CONFLICT, f"An exercise with code {data['code']} already exists")
    if "module_id" in data:
        _get(db, Module, data["module_id"], "Module")
    if "language" in data:
        _check_language(data["language"])
    for k, v in data.items():
        setattr(ex, k, v)
    db.commit()
    db.refresh(ex)
    return exercise_teacher(ex)


@router.delete("/exercises/{exercise_id}")
def delete_exercise(exercise_id: int, db: Session = Depends(get_db)):
    ex = _get(db, Exercise, exercise_id, "Exercise")
    db.delete(ex)
    db.commit()
    return {"ok": True}


def _unique_code(db: Session, base: str) -> str:
    i = 1
    while True:
        code = f"{base}-copy{'' if i == 1 else i}"[:16]
        if not db.scalar(select(Exercise).where(Exercise.code == code)):
            return code
        i += 1


@router.post("/exercises/{exercise_id}/duplicate", status_code=201)
def duplicate_exercise(exercise_id: int, db: Session = Depends(get_db)):
    src = _get(db, Exercise, exercise_id, "Exercise")
    data = exercise_export(src)
    tests = data.pop("tests")
    data.update(code=_unique_code(db, src.code), title=f"{src.title} (copy)", is_published=False,
                order=(db.scalar(select(func.max(Exercise.order)).where(Exercise.module_id == src.module_id)) or 0) + 1)
    ex = Exercise(module_id=src.module_id, **data)
    db.add(ex)
    db.flush()
    for t in tests:
        db.add(TestCase(exercise_id=ex.id, **t))
    db.commit()
    db.refresh(ex)
    return exercise_teacher(ex)


@router.post("/exercises/{exercise_id}/validate")
def validate_exercise(exercise_id: int, body: ValidateIn, db: Session = Depends(get_db)):
    """Grade the reference solution against all tests (enabled or not). With
    fill_expected, expected outputs are (re)generated from the solution."""
    ex = _get(db, Exercise, exercise_id, "Exercise")
    if not ex.solution_code.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This exercise has no reference solution")
    if body.fill_expected:
        from ..sandbox import Limits, default_limits, get_language, get_sandbox
        sb = get_sandbox()
        with sb.build(get_language(ex.language), ex.solution_code, Limits(time_s=30)) as prog:
            if not prog.compile.ok:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Reference solution does not compile:\n" + prog.compile.output)
            for t in ex.tests:
                r = sb.run(prog, t.input, default_limits())
                if r.status == "ok":
                    t.expected = r.stdout
        db.commit()
    # validate every test, including disabled ones (transient copies, never persisted)
    return grading.grade(ex, ex.solution_code, tests=[_enabled_copy(t) for t in ex.tests])


def _enabled_copy(t: TestCase) -> TestCase:
    return TestCase(id=t.id, name=t.name, input=t.input, expected=t.expected, hidden=t.hidden, enabled=True,
                    compare_mode=t.compare_mode, weight=t.weight, order=t.order, failure_hint=t.failure_hint)


# =================================================================== tests
@router.post("/exercises/{exercise_id}/tests", status_code=201)
def add_test(exercise_id: int, body: TestCaseIn, db: Session = Depends(get_db)):
    ex = _get(db, Exercise, exercise_id, "Exercise")
    order = body.order or (max((t.order for t in ex.tests), default=0) + 1)
    t = TestCase(exercise_id=ex.id, **body.model_dump(exclude={"order"}), order=order)
    if not t.name:
        t.name = f"Test {order}"
    db.add(t)
    db.commit()
    return test_out(t)


@router.put("/tests/{test_id}")
def update_test(test_id: int, body: TestCaseUpdate, db: Session = Depends(get_db)):
    t = _get(db, TestCase, test_id, "Test")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(t, k, v)
    db.commit()
    return test_out(t)


@router.delete("/tests/{test_id}")
def delete_test(test_id: int, db: Session = Depends(get_db)):
    t = _get(db, TestCase, test_id, "Test")
    db.delete(t)
    db.commit()
    return {"ok": True}


# =================================================================== import / export
@router.get("/export")
def export(module_id: int | None = None, db: Session = Depends(get_db)):
    q = select(Module).order_by(Module.order)
    if module_id:
        q = q.where(Module.id == module_id)
    mods = db.scalars(q).all()
    return {"format": "prepitd-exercises", "version": 1, "exported_at": iso(utcnow()),
            "modules": [{**{k: v for k, v in module_out(m).items() if k not in ("id", "order")},
                         "exercises": [exercise_export(e) for e in m.exercises]} for m in mods]}


@router.post("/import")
def import_exercises(body: ImportIn, db: Session = Depends(get_db)):
    created, updated, skipped = [], [], []
    for mdata in body.modules:
        if "code" not in mdata or "title" not in mdata:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Each module needs a 'code' and a 'title'")
        mod = db.scalar(select(Module).where(Module.code == mdata["code"]))
        if mod is None:
            mod = Module(code=mdata["code"], title=mdata["title"], description=mdata.get("description", ""),
                         topics=mdata.get("topics", []), language=mdata.get("language", "c"),
                         icon=mdata.get("icon", "📦"), order=(db.scalar(select(func.max(Module.order))) or 0) + 1)
            db.add(mod)
            db.flush()
        for i, edata in enumerate(mdata.get("exercises", []), 1):
            try:
                payload = ExerciseIn(module_id=mod.id, **{k: v for k, v in edata.items() if k != "module_id"})
            except Exception as e:  # pydantic validation error
                raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid exercise {edata.get('code', '?')}: {e}")
            existing = db.scalar(select(Exercise).where(Exercise.code == payload.code))
            if existing and not body.overwrite:
                skipped.append(payload.code)
                continue
            if existing:
                db.delete(existing)
                db.flush()
            ex = Exercise(**payload.model_dump(exclude={"tests", "order"}), order=payload.order or i)
            db.add(ex)
            db.flush()
            for j, t in enumerate(payload.tests, 1):
                db.add(TestCase(exercise_id=ex.id, **t.model_dump(exclude={"order"}), order=t.order or j))
            (updated if existing else created).append(payload.code)
    db.commit()
    return {"created": created, "updated": updated, "skipped": skipped}


# =================================================================== analytics
_ERR_RE = re.compile(r"error: (.*)")


def _compile_error_key(output: str) -> str | None:
    m = _ERR_RE.search(output or "")
    if not m:
        return None
    msg = re.sub(r"'[^']*'", "'…'", m.group(1)).strip()
    return msg[:90]


def _exercise_analytics(ex: Exercise, subs: list[Submission], progs: list[Progress]) -> dict:
    attempted = [p for p in progs if p.attempts > 0]
    solved = [p for p in attempted if p.best_score >= 100]
    test_fail: Counter = Counter()
    test_runs: Counter = Counter()
    statuses: Counter = Counter()
    compile_errors: Counter = Counter()
    for s in subs:
        statuses[s.status] += 1
        if s.status == "compile_error":
            key = _compile_error_key(s.compile_output)
            if key:
                compile_errors[key] += 1
        for r in s.results or []:
            tid = r.get("test_id")
            test_runs[tid] += 1
            if not r.get("passed"):
                test_fail[tid] += 1
    names = {t.id: t for t in ex.tests}
    failed_tests = [{"test_id": tid, "name": names[tid].name if tid in names else f"#{tid} (deleted)",
                     "hidden": names[tid].hidden if tid in names else None, "failures": n,
                     "runs": test_runs[tid], "fail_rate": round(100.0 * n / test_runs[tid], 1)}
                    for tid, n in test_fail.most_common()]
    return {
        **exercise_summary(ex), "module_code": ex.module.code,
        "submissions": len(subs), "students_attempted": len(attempted), "students_solved": len(solved),
        "success_rate": round(100.0 * len(solved) / len(attempted), 1) if attempted else 0.0,
        "avg_attempts": round(sum(p.attempts for p in attempted) / len(attempted), 2) if attempted else 0.0,
        "avg_score": round(sum(s.score for s in subs) / len(subs), 1) if subs else 0.0,
        "avg_best_score": round(sum(p.best_score for p in attempted) / len(attempted), 1) if attempted else 0.0,
        "common_failures": [{"status": k, "count": v} for k, v in statuses.most_common() if k != "accepted"],
        "common_compile_errors": [{"message": k, "count": v} for k, v in compile_errors.most_common(5)],
        "most_failed_tests": failed_tests[:5],
    }


@router.get("/analytics/exercises")
def analytics_all(db: Session = Depends(get_db)):
    subs_by_ex: dict[int, list[Submission]] = defaultdict(list)
    for s in db.scalars(select(Submission)):
        subs_by_ex[s.exercise_id].append(s)
    progs_by_ex: dict[int, list[Progress]] = defaultdict(list)
    for p in db.scalars(select(Progress)):
        progs_by_ex[p.exercise_id].append(p)
    out = []
    for m in db.scalars(select(Module).order_by(Module.order)):
        for e in m.exercises:
            a = _exercise_analytics(e, subs_by_ex[e.id], progs_by_ex[e.id])
            a["most_failed_tests"] = a["most_failed_tests"][:3]
            out.append(a)
    return out


@router.get("/analytics/exercises/{exercise_id}")
def analytics_one(exercise_id: int, db: Session = Depends(get_db)):
    ex = _get(db, Exercise, exercise_id, "Exercise")
    subs = db.scalars(select(Submission).where(Submission.exercise_id == ex.id)).all()
    progs = db.scalars(select(Progress).where(Progress.exercise_id == ex.id)).all()
    data = _exercise_analytics(ex, subs, progs)
    score_buckets = Counter(min(int(p.best_score // 20), 4) for p in progs if p.attempts > 0)
    data["best_score_distribution"] = [{"range": f"{i * 20}-{i * 20 + 19 if i < 4 else 100}%",
                                        "count": score_buckets.get(i, 0)} for i in range(5)]
    data["tests"] = [test_out(t) for t in ex.tests]
    return data
