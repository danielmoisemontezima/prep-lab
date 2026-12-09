"""Student-facing API: curriculum, editor actions (compile/run/submit), dashboard, leaderboard."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user, is_staff
from ..models import ActivityDay, Exercise, Module, Progress, Submission, User, UserBadge, utcnow
from ..sandbox import LANGUAGES
from ..schemas import CodeIn, RunIn
from ..serializers import (exercise_student, iso, module_out, submission_brief, submission_student,
                           user_out)
from ..services import gamification, grading
from ..services.tutor import tutor

router = APIRouter(prefix="/api", tags=["learn"])


def _progress_map(db: Session, user_id: int) -> dict[int, Progress]:
    return {p.exercise_id: p for p in db.scalars(select(Progress).where(Progress.user_id == user_id))}


def _load_exercise(db: Session, user: User, exercise_id: int) -> Exercise:
    ex = db.get(Exercise, exercise_id)
    if ex is None or (not ex.is_published and not is_staff(user)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")
    if not gamification.module_unlock_map(db, user).get(ex.module_id, False):
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            f"This module is locked. Reach {settings.unlock_threshold:.0f}% in the previous module first.")
    return ex


# ---------------------------------------------------------------- curriculum
@router.get("/modules")
def list_modules(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    unlocked = gamification.module_unlock_map(db, user)
    comp = gamification.module_completion(db, user.id)
    prog = _progress_map(db, user.id)
    out = []
    for m in db.scalars(select(Module).order_by(Module.order)):
        exs = [e for e in m.exercises if e.is_published or is_staff(user)]
        out.append({
            **module_out(m), "unlocked": unlocked.get(m.id, False), **comp.get(m.id, {}),
            "exercises": [{
                "id": e.id, "code": e.code, "title": e.title, "difficulty": e.difficulty, "order": e.order,
                "is_published": e.is_published, "xp": gamification.xp_for(e.difficulty),
                "best_score": prog[e.id].best_score if e.id in prog else 0.0,
                "attempts": prog[e.id].attempts if e.id in prog else 0,
                "solved": bool(e.id in prog and prog[e.id].best_score >= 100),
            } for e in exs],
        })
    return {"modules": out, "unlock_threshold": settings.unlock_threshold}


@router.get("/exercises/{exercise_id}")
def get_exercise(exercise_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ex = _load_exercise(db, user, exercise_id)
    p = db.scalar(select(Progress).where(Progress.user_id == user.id, Progress.exercise_id == ex.id))
    siblings = [e for e in ex.module.exercises if e.is_published or is_staff(user)]
    idx = next((i for i, e in enumerate(siblings) if e.id == ex.id), 0)
    # next exercise may be in the next module
    nxt = siblings[idx + 1] if idx + 1 < len(siblings) else None
    if nxt is None:
        next_mod = db.scalar(select(Module).where(Module.order > ex.module.order).order_by(Module.order).limit(1))
        if next_mod and next_mod.exercises:
            nxt = next_mod.exercises[0]
    return {
        **exercise_student(ex),
        "xp": gamification.xp_for(ex.difficulty),
        "progress": {"best_score": p.best_score if p else 0.0, "attempts": p.attempts if p else 0,
                     "solved": bool(p and p.best_score >= 100), "xp_earned": p.xp_earned if p else 0,
                     "last_code": p.last_code if p and p.last_code else None},
        "prev_id": siblings[idx - 1].id if idx > 0 else None,
        "next_id": nxt.id if nxt else None,
        "limits": {"time_s": settings.run_timeout_s, "memory_mb": settings.memory_limit_mb},
    }


@router.put("/exercises/{exercise_id}/draft")
def save_draft(exercise_id: int, body: CodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ex = _load_exercise(db, user, exercise_id)
    p = db.scalar(select(Progress).where(Progress.user_id == user.id, Progress.exercise_id == ex.id))
    if p is None:
        p = Progress(user_id=user.id, exercise_id=ex.id, best_score=0.0, attempts=0, xp_earned=0)
        db.add(p)
    p.last_code = body.code
    db.commit()
    return {"ok": True}


@router.post("/exercises/{exercise_id}/compile")
def compile_code(exercise_id: int, body: CodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ex = _load_exercise(db, user, exercise_id)
    gamification.record_activity(db, user)
    db.commit()
    res = grading.compile_only(ex.language, body.code)
    return {**res, "tips": tutor.tips(body.code, res["output"], res["status"])}


@router.post("/exercises/{exercise_id}/run")
def run_code(exercise_id: int, body: RunIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ex = _load_exercise(db, user, exercise_id)
    gamification.record_activity(db, user)
    db.commit()
    res = grading.run_custom(ex.language, body.code, body.stdin)
    return {**res, "tips": tutor.tips(body.code, res["compile_output"], res["status"])}


@router.post("/exercises/{exercise_id}/submit")
def submit(exercise_id: int, body: CodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ex = _load_exercise(db, user, exercise_id)
    report = grading.grade(ex, body.code)
    sub = grading.submission_from_report(user.id, ex, body.code, report)
    db.add(sub)
    db.flush()
    rewards = gamification.apply_submission(db, user, ex, sub)
    db.commit()
    failed_status = next((r["status"] for r in report["results"] if not r["passed"]), report["status"])
    tips = tutor.tips(body.code, report["compile_output"], failed_status, report["results"])
    return {"submission": submission_student(sub), **rewards, "total_xp": user.xp, "tips": tips}


@router.get("/exercises/{exercise_id}/submissions")
def my_submissions(exercise_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subs = db.scalars(select(Submission).where(Submission.user_id == user.id, Submission.exercise_id == exercise_id)
                      .order_by(Submission.created_at.desc()).limit(50))
    return [submission_student(s) for s in subs]


@router.get("/submissions/{submission_id}")
def my_submission(submission_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(Submission, submission_id)
    if s is None or s.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")
    return submission_student(s)


# ---------------------------------------------------------------- dashboard
def user_stats(db: Session, user_id: int) -> dict:
    total_sub, sum_passed, sum_total = db.execute(
        select(func.count(Submission.id), func.coalesce(func.sum(Submission.passed), 0),
               func.coalesce(func.sum(Submission.total), 0)).where(Submission.user_id == user_id)).one()
    solved = db.scalar(select(func.count(Progress.id)).where(Progress.user_id == user_id, Progress.best_score >= 100))
    return {"submissions": total_sub, "tests_passed": int(sum_passed),
            "accuracy": round(100.0 * sum_passed / sum_total, 1) if sum_total else 0.0, "solved": solved}


@router.get("/me/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stats = user_stats(db, user.id)
    cur, longest = gamification.current_streak(db, user.id)
    comp = gamification.module_completion(db, user.id)
    unlocked = gamification.module_unlock_map(db, user)
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    prog = _progress_map(db, user.id)
    owned = {b.badge_key: b.awarded_at for b in db.scalars(select(UserBadge).where(UserBadge.user_id == user.id))}

    next_ex = None
    for m in modules:
        if not unlocked.get(m.id):
            break
        for e in m.exercises:
            if e.is_published and (e.id not in prog or prog[e.id].best_score < 100):
                next_ex = {"id": e.id, "code": e.code, "title": e.title, "difficulty": e.difficulty,
                           "module": m.title}
                break
        if next_ex:
            break

    recent = db.scalars(select(Submission).where(Submission.user_id == user.id)
                        .order_by(Submission.created_at.desc()).limit(8)).all()
    since = dt.date.today() - dt.timedelta(days=111)
    heat = {a.day.isoformat(): a.actions for a in db.scalars(
        select(ActivityDay).where(ActivityDay.user_id == user.id, ActivityDay.day >= since))}
    total_ex = sum(1 for m in modules for e in m.exercises if e.is_published)
    return {
        "user": user_out(user),
        "rank": _rank_of(db, user),
        "streak": {"current": cur, "longest": longest},
        "stats": {**stats, "total_exercises": total_ex,
                  "modules_completed": sum(1 for m in modules if comp[m.id]["total"] and
                                           comp[m.id]["completion"] >= settings.unlock_threshold),
                  "modules_total": len(modules)},
        "modules": [{**module_out(m), **comp[m.id], "unlocked": unlocked[m.id]} for m in modules],
        "badges": [gamification.badge_dict(b, owned.get(k)) for k, b in gamification.BADGES.items()],
        "next_exercise": next_ex,
        "recent_submissions": [{**submission_brief(s), "exercise_code": s.exercise.code,
                                "exercise_title": s.exercise.title} for s in recent],
        "activity": heat,
    }


# ---------------------------------------------------------------- leaderboard
def leaderboard_rows(db: Session, period: str = "all") -> list[dict]:
    students = db.scalars(select(User).where(User.role == "student", User.is_active.is_(True))).all()
    sub_q = select(Submission.user_id, func.count(Submission.id), func.coalesce(func.sum(Submission.passed), 0),
                   func.coalesce(func.sum(Submission.total), 0), func.coalesce(func.sum(Submission.xp_awarded), 0))
    if period == "week":
        sub_q = sub_q.where(Submission.created_at >= utcnow() - dt.timedelta(days=7))
    agg = {r[0]: r[1:] for r in db.execute(sub_q.group_by(Submission.user_id))}
    solved = dict(db.execute(select(Progress.user_id, func.count(Progress.id))
                             .where(Progress.best_score >= 100).group_by(Progress.user_id)).all())
    badges = dict(db.execute(select(UserBadge.user_id, func.count(UserBadge.id)).group_by(UserBadge.user_id)).all())
    rows = []
    for u in students:
        n, p, t, xp_window = agg.get(u.id, (0, 0, 0, 0))
        rows.append({"user_id": u.id, "username": u.username, "full_name": u.full_name,
                     "xp": u.xp if period == "all" else int(xp_window), "total_xp": u.xp,
                     "solved": solved.get(u.id, 0), "submissions": n,
                     "accuracy": round(100.0 * p / t, 1) if t else 0.0, "badges": badges.get(u.id, 0),
                     "last_active": iso(u.last_active_at)})
    rows.sort(key=lambda r: (-r["xp"], -r["solved"], -r["accuracy"], r["full_name"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


def _rank_of(db: Session, user: User) -> int | None:
    if user.role != "student":
        return None
    return 1 + (db.scalar(select(func.count(User.id)).where(
        User.role == "student", User.is_active.is_(True), User.xp > user.xp)) or 0)


@router.get("/leaderboard")
def leaderboard(period: str = Query("all", pattern="^(all|week)$"), user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    return {"period": period, "rows": leaderboard_rows(db, period), "me": user.id}


@router.get("/badges")
def badges(user: User = Depends(get_current_user)):
    return [gamification.badge_dict(b) for b in gamification.BADGES.values()]


@router.get("/languages")
def languages():
    return [{"key": k, "name": l.name, "monaco_id": l.monaco_id, "available": l.available}
            for k, l in LANGUAGES.items()]
