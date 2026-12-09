"""XP, module unlocking, streaks and badges."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import ActivityDay, Exercise, Module, Progress, Submission, User, UserBadge, utcnow


# ------------------------------------------------------------------ badges
@dataclass(frozen=True)
class Badge:
    key: str
    name: str
    description: str
    icon: str
    tier: str = "bronze"  # bronze | silver | gold


MODULE_BADGES = {
    "M1": Badge("master_m1", "Data Type Explorer", "Solve every exercise of M1 - Variables & Data Types", "🧮"),
    "M2": Badge("master_m2", "Expression Engineer", "Solve every exercise of M2 - Operators", "➗"),
    "M3": Badge("master_m3", "Condition Master", "Solve every exercise of M3 - Conditionals", "🔀", "silver"),
    "M4": Badge("master_m4", "Switch Specialist", "Solve every exercise of M4 - Switch", "🎛️", "silver"),
    "M5": Badge("master_m5", "Loop Master", "Solve every exercise of M5 - Loops", "🔁", "silver"),
    "M6": Badge("master_m6", "Function Builder", "Solve every exercise of M6 - Functions", "🧩", "silver"),
    "M7": Badge("master_m7", "Array Expert", "Solve every exercise of M7 - Arrays", "📊", "gold"),
    "M8": Badge("master_m8", "String Wizard", "Solve every exercise of M8 - Strings", "🔤", "gold"),
    "M9": Badge("master_m9", "Pointer Pro", "Solve every exercise of M9 - Pointers", "🎯", "gold"),
    "M10": Badge("master_m10", "Struct Architect", "Solve every exercise of M10 - Structures", "🏛️", "gold"),
}

BADGES: dict[str, Badge] = {b.key: b for b in [
    Badge("first_program", "First Program", "Get your first program accepted", "🚀"),
    Badge("perfect_score", "Perfect Score", "Score 100% on the very first attempt", "💯", "silver"),
    Badge("never_give_up", "Never Give Up", "Solve an exercise after 5 or more failed attempts", "💪", "silver"),
    Badge("tests_100", "100 Tests Passed", "Pass 100 test cases in total", "✅", "silver"),
    Badge("hard_5", "Challenge Seeker", "Solve 5 hard exercises", "🔥", "gold"),
    Badge("streak_3", "On Fire", "Code 3 days in a row", "📅"),
    Badge("streak_7", "Unstoppable", "Code 7 days in a row", "⚡", "gold"),
    Badge("xp_1000", "XP Collector", "Earn 1000 XP", "💎", "gold"),
    *MODULE_BADGES.values(),
]}


def badge_dict(b: Badge, awarded_at: dt.datetime | None = None) -> dict:
    return {"key": b.key, "name": b.name, "description": b.description, "icon": b.icon, "tier": b.tier,
            "awarded_at": awarded_at.isoformat() + "Z" if awarded_at else None}


# ------------------------------------------------------------- activity
def record_activity(db: Session, user: User) -> None:
    today = dt.date.today()
    row = db.scalar(select(ActivityDay).where(ActivityDay.user_id == user.id, ActivityDay.day == today))
    if row is None:
        db.add(ActivityDay(user_id=user.id, day=today, actions=1))
    else:
        row.actions += 1
    user.last_active_at = utcnow()


def current_streak(db: Session, user_id: int) -> tuple[int, int]:
    """(current streak, longest streak) in days."""
    days = sorted(db.scalars(select(ActivityDay.day).where(ActivityDay.user_id == user_id)).all())
    if not days:
        return 0, 0
    longest = run = 1
    for a, b in zip(days, days[1:]):
        run = run + 1 if (b - a).days == 1 else 1
        longest = max(longest, run)
    today = dt.date.today()
    if (today - days[-1]).days > 1:
        return 0, longest
    cur = 1
    for a, b in zip(reversed(days[:-1]), reversed(days)):
        if (b - a).days == 1:
            cur += 1
        else:
            break
    return cur, longest


# ------------------------------------------------------------- modules
def module_completion(db: Session, user_id: int) -> dict[int, dict]:
    """Per module: completion (% = mean best score over published exercises), solved count."""
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    best = {p.exercise_id: p.best_score for p in db.scalars(select(Progress).where(Progress.user_id == user_id))}
    out: dict[int, dict] = {}
    for m in modules:
        exs = [e for e in m.exercises if e.is_published]
        if not exs:
            out[m.id] = {"completion": 100.0, "solved": 0, "total": 0}
            continue
        scores = [best.get(e.id, 0.0) for e in exs]
        out[m.id] = {"completion": round(sum(scores) / len(exs), 1),
                     "solved": sum(1 for s in scores if s >= 100), "total": len(exs)}
    return out


def module_unlock_map(db: Session, user: User) -> dict[int, bool]:
    """M(n+1) unlocks once M(n) reaches the threshold (80%). Staff see everything."""
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    if user.role != "student":
        return {m.id: True for m in modules}
    comp = module_completion(db, user.id)
    unlocked: dict[int, bool] = {}
    prev_ok = True
    for m in modules:
        unlocked[m.id] = prev_ok
        prev_ok = prev_ok and comp[m.id]["completion"] >= settings.unlock_threshold
    return unlocked


def xp_for(difficulty: str) -> int:
    return settings.xp_by_difficulty.get(difficulty, 10)


# ------------------------------------------------------------- awarding
def apply_submission(db: Session, user: User, exercise: Exercise, sub: Submission) -> dict:
    """Update progress/XP after a graded submission. XP is earned proportionally to the
    *best* score so re-submitting the same solution never farms XP."""
    before_unlock = module_unlock_map(db, user)
    prog = db.scalar(select(Progress).where(Progress.user_id == user.id, Progress.exercise_id == exercise.id))
    if prog is None:
        prog = Progress(user_id=user.id, exercise_id=exercise.id, best_score=0.0, attempts=0, xp_earned=0)
        db.add(prog)
    prog.attempts += 1
    prog.last_code = sub.code
    xp_gain = 0
    if sub.score > prog.best_score:
        prog.best_score = sub.score
        target = round(xp_for(exercise.difficulty) * sub.score / 100)
        xp_gain = max(0, target - prog.xp_earned)
        prog.xp_earned += xp_gain
        user.xp += xp_gain
    if sub.score >= 100 and prog.solved_at is None:
        prog.solved_at = utcnow()
    sub.xp_awarded = xp_gain
    record_activity(db, user)
    db.flush()
    new_badges = evaluate_badges(db, user, last_submission=sub, progress=prog)
    after_unlock = module_unlock_map(db, user)
    newly_unlocked = [mid for mid, ok in after_unlock.items() if ok and not before_unlock.get(mid)]
    unlocked_modules = [db.get(Module, mid) for mid in newly_unlocked]
    return {
        "xp_gained": xp_gain,
        "new_badges": [badge_dict(BADGES[k]) for k in new_badges],
        "unlocked_modules": [{"id": m.id, "code": m.code, "title": m.title} for m in unlocked_modules if m],
        "best_score": prog.best_score,
    }


def evaluate_badges(db: Session, user: User, last_submission: Submission | None = None,
                    progress: Progress | None = None) -> list[str]:
    owned = set(db.scalars(select(UserBadge.badge_key).where(UserBadge.user_id == user.id)))
    earned: list[str] = []

    def grant(key: str) -> None:
        if key not in owned and key not in earned:
            earned.append(key)

    solved = db.execute(
        select(Exercise.difficulty, Exercise.module_id).join(Progress, Progress.exercise_id == Exercise.id)
        .where(Progress.user_id == user.id, Progress.best_score >= 100)).all()
    if solved:
        grant("first_program")
    if sum(1 for d, _ in solved if d == "hard") >= 5:
        grant("hard_5")
    if last_submission is not None and progress is not None and last_submission.score >= 100:
        if progress.attempts == 1:
            grant("perfect_score")
        if progress.attempts >= 6:
            grant("never_give_up")
    total_passed = db.scalar(select(func.coalesce(func.sum(Submission.passed), 0)).where(Submission.user_id == user.id))
    if total_passed >= 100:
        grant("tests_100")
    cur, longest = current_streak(db, user.id)
    if max(cur, longest) >= 3:
        grant("streak_3")
    if max(cur, longest) >= 7:
        grant("streak_7")
    if user.xp >= 1000:
        grant("xp_1000")
    comp = module_completion(db, user.id)
    for m in db.scalars(select(Module)):
        b = MODULE_BADGES.get(m.code)
        c = comp.get(m.id)
        if b and c and c["total"] and c["solved"] == c["total"]:
            grant(b.key)
    for key in earned:
        db.add(UserBadge(user_id=user.id, badge_key=key))
    db.flush()
    return earned
