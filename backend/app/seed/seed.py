"""Database initialisation + demo data. Idempotent: only seeds an empty database."""
from __future__ import annotations

import datetime as dt
import random

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import Base, SessionLocal, engine
from ..models import ActivityDay, Exercise, Module, Progress, Role, Submission, TestCase, User
from ..security import hash_password
from ..services import gamification
from . import curriculum

DEFAULT_ACCOUNTS = [
    ("admin", "Platform Administrator", "admin123", Role.admin),
    ("teacher", "Prof. Ada Lovelace", "teacher123", Role.teacher),
]
TEST_STUDENT = ("student", "Demo Student", "student123", Role.student)

# (username, full name, skill 0..1, days since last activity)
DEMO_STUDENTS = [
    ("marie.jean", "Marie Jean", 0.97, 0),
    ("pierre.louis", "Pierre Louis", 0.93, 0),
    ("daniel.moise", "Daniel Moïse", 0.90, 1),
    ("sophie.laurent", "Sophie Laurent", 0.82, 2),
    ("jean.baptiste", "Jean Baptiste", 0.74, 1),
    ("nadia.charles", "Nadia Charles", 0.66, 4),
    ("kevin.toussaint", "Kevin Toussaint", 0.55, 6),
    ("lucie.desir", "Lucie Désir", 0.45, 3),
]


def create_schema() -> None:
    Base.metadata.create_all(engine)


def reset_schema() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def load_curriculum(db: Session, modules: list[dict]) -> None:
    for mi, m in enumerate(modules, 1):
        mod = Module(code=m["code"], title=m["title"], description=m["description"], topics=m["topics"],
                     order=mi, language=m.get("language", "c"), icon=m.get("icon", "📦"))
        db.add(mod)
        db.flush()
        for ei, e in enumerate(m["exercises"], 1):
            ex = Exercise(module_id=mod.id, code=e["code"], title=e["title"], difficulty=e["difficulty"],
                          order=e.get("order", ei), language=e.get("language", "c"), statement=e["statement"],
                          concept=e.get("concept", ""), objectives=e.get("objectives", []),
                          examples=e.get("examples", []), constraints=e.get("constraints", []),
                          hints=e.get("hints", []), starter_code=e.get("starter_code", ""),
                          solution_code=e.get("solution_code", ""), is_published=e.get("is_published", True))
            db.add(ex)
            db.flush()
            for ti, t in enumerate(e["tests"], 1):
                db.add(TestCase(exercise_id=ex.id, name=t.get("name", f"Test {ti}"), input=t["input"],
                                expected=t["expected"], hidden=t.get("hidden", True), enabled=t.get("enabled", True),
                                compare_mode=t.get("compare_mode", "normalized"), weight=t.get("weight", 1),
                                order=ti, failure_hint=t.get("failure_hint", "")))
    db.flush()


def _fake_results(tests: list[TestCase], passed_mask: list[bool], status: str) -> list[dict]:
    res = []
    for i, (t, ok) in enumerate(zip(tests, passed_mask), 1):
        st = "passed" if ok else status
        res.append({"index": i, "test_id": t.id, "name": t.name, "hidden": t.hidden, "passed": ok, "status": st,
                    "input": t.input, "expected": t.expected,
                    "actual": t.expected if ok else ("" if st != "wrong_answer" else t.expected.strip()[:-1] + "?\n"),
                    "stderr": "", "exit_code": 0 if st in ("passed", "wrong_answer") else 3221225477 if st == "runtime_error" else None,
                    "time_ms": random.randint(4, 40) if st != "timeout" else 2000,
                    "message": "" if ok else {"wrong_answer": "First difference on line 1.",
                                              "runtime_error": "Segmentation fault: your program accessed invalid memory.",
                                              "timeout": "Time limit exceeded (2s)."}.get(st, ""),
                    "failure_hint": "" if ok else t.failure_hint})
    return res


def seed_demo_activity(db: Session) -> None:
    """Simulate a few weeks of class activity so dashboards are meaningful on first launch."""
    rng = random.Random(42)
    random.seed(42)
    modules = db.scalars(select(Module).order_by(Module.order)).all()
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    for username, name, skill, idle in DEMO_STUDENTS:
        u = User(username=username, full_name=name, password_hash=hash_password("student123"), role="student",
                 email=None, created_at=now - dt.timedelta(days=40))
        db.add(u)
        db.flush()
        t = now - dt.timedelta(days=60)
        max_modules = max(2, round(skill * 10))  # weaker students are further behind
        for mod in modules:
            if mod.order > max_modules or not gamification.module_unlock_map(db, u)[mod.id]:
                break
            for ex in mod.exercises:
                tests = [tc for tc in ex.tests if tc.enabled]
                difficulty_penalty = {"easy": 0.0, "medium": 0.08, "hard": 0.18}[ex.difficulty]
                p_success = max(0.05, skill - difficulty_penalty - 0.02 * mod.order)
                attempts = 0
                t += dt.timedelta(hours=rng.randint(1, 20))
                while True:
                    attempts += 1
                    t += dt.timedelta(minutes=rng.randint(3, 40))
                    success = rng.random() < p_success
                    if success:
                        mask, status = [True] * len(tests), "accepted"
                    elif rng.random() < 0.25:
                        mask, status = [False] * len(tests), "compile_error"
                    else:
                        status = rng.choice(["wrong_answer", "wrong_answer", "wrong_answer", "runtime_error", "timeout"])
                        k = rng.randint(0, len(tests) - 1)
                        mask = [rng.random() < (0.75 if i < 2 else 0.45) for i in range(len(tests))]
                        mask[max(k, 2) if len(tests) > 2 else k] = False
                    passed = sum(mask) if status != "compile_error" else 0
                    score = round(100.0 * passed / len(tests), 1)
                    final_status = status if status in ("accepted", "compile_error") else ("partial" if passed else status)
                    sub = Submission(user_id=u.id, exercise_id=ex.id, language="c",
                                     code=ex.solution_code if success else ex.starter_code,
                                     status=final_status, score=score, passed=passed, total=len(tests),
                                     compile_output="" if status != "compile_error" else
                                     "main.c: In function 'main':\nmain.c:6:5: error: expected ';' before 'return'",
                                     results=[] if status == "compile_error" else _fake_results(tests, mask, status),
                                     duration_ms=rng.randint(300, 1500), created_at=t)
                    db.add(sub)
                    db.flush()
                    gamification.apply_submission(db, u, ex, sub)
                    if success or attempts >= 5 or rng.random() > skill + 0.35:
                        break  # solved, or gave up with a partial score
                db.flush()
        # Shift the simulated timeline so the student's last action was `idle` days ago,
        # then rebuild activity days from the real submission dates.
        subs = db.scalars(select(Submission).where(Submission.user_id == u.id)).all()
        if subs:
            last = max(s.created_at for s in subs)
            end = now - dt.timedelta(days=idle, hours=rng.randint(0, 6), minutes=rng.randint(0, 59))
            delta = end - last
            for s in subs:
                s.created_at += delta
            for p in db.scalars(select(Progress).where(Progress.user_id == u.id, Progress.solved_at.is_not(None))):
                p.solved_at += delta
            u.last_active_at = end
        for row in db.scalars(select(ActivityDay).where(ActivityDay.user_id == u.id)):
            db.delete(row)
        db.flush()
        per_day: dict[dt.date, int] = {}
        for s in subs:
            per_day[s.created_at.date()] = per_day.get(s.created_at.date(), 0) + 1
        # the most active students also practised every day recently (streaks)
        for d in range(idle, idle + int(skill * 9)):
            day = dt.date.today() - dt.timedelta(days=d)
            per_day[day] = per_day.get(day, 0) + rng.randint(1, 6)
        for day, n in per_day.items():
            db.add(ActivityDay(user_id=u.id, day=day, actions=n))
        db.flush()
        gamification.evaluate_badges(db, u)
    db.flush()


def remove_demo_accounts(db: Session) -> list[str]:
    """Delete the test student and the demo class, with their submissions, progress and badges.

    Only accounts that still look exactly like the seeded ones (same username *and*
    same seeded full name, student role) are removed, so a real student who happens
    to have one of these usernames is never touched."""
    seeded = {TEST_STUDENT[0]: TEST_STUDENT[1], **{u: n for u, n, _, _ in DEMO_STUDENTS}}
    removed = []
    for u in db.scalars(select(User).where(User.username.in_(list(seeded)), User.role == Role.student.value)):
        if u.full_name == seeded[u.username]:
            db.execute(delete(ActivityDay).where(ActivityDay.user_id == u.id))
            db.delete(u)  # cascades to submissions, progress and badges
            removed.append(u.username)
    return removed


def init_db(reset: bool = False, demo: bool | None = None) -> dict:
    """Create the schema and seed an empty database. With demo off (the default, see
    PREPITD_DEMO) any demo/test student accounts left from an earlier run are removed."""
    demo = settings.demo_data if demo is None else demo
    if reset:
        reset_schema()
    else:
        create_schema()
    created = {"accounts": [], "curriculum": False, "demo": False, "removed_demo": []}
    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)) is None:
            for username, name, pw, role in DEFAULT_ACCOUNTS + ([TEST_STUDENT] if demo else []):
                db.add(User(username=username, full_name=name, password_hash=hash_password(pw), role=role.value))
                created["accounts"].append((username, pw, role.value))
        if not demo:
            created["removed_demo"] = remove_demo_accounts(db)
        if db.scalar(select(Module).limit(1)) is None:
            load_curriculum(db, curriculum.load())
            created["curriculum"] = True
            if demo:
                seed_demo_activity(db)
                created["demo"] = True
        db.commit()
    return created

