"""Launching without demo data removes the seeded test accounts - and only those."""
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Submission, User
from app.security import hash_password
from app.seed.seed import DEMO_STUDENTS, init_db


def test_init_without_demo_removes_only_seeded_test_accounts(client):
    with SessionLocal() as db:
        # a real student who happens to use a demo username, but with another name
        real = db.scalar(select(User).where(User.username == DEMO_STUDENTS[-1][0]))
        real.full_name = "Lucie Désir-Real"
        db.add(User(username="real.student", full_name="Real Student", password_hash=hash_password("abcdef"), role="student"))
        db.commit()
        marie_id = db.scalar(select(User.id).where(User.username == "marie.jean"))
        assert db.scalar(select(Submission.id).where(Submission.user_id == marie_id)) is not None

    created = init_db(demo=False)
    assert "student" in created["removed_demo"] and "marie.jean" in created["removed_demo"]
    assert DEMO_STUDENTS[-1][0] not in created["removed_demo"]

    with SessionLocal() as db:
        names = set(db.scalars(select(User.username)))
        assert {"admin", "teacher", "real.student", DEMO_STUDENTS[-1][0]} <= names
        assert "student" not in names and "marie.jean" not in names
        assert db.scalar(select(Submission.id).where(Submission.user_id == marie_id)) is None  # history removed too
    assert init_db(demo=False)["removed_demo"] == []  # idempotent
