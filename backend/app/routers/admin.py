"""Administrator API: user & role management, system information."""
from __future__ import annotations

import base64
import binascii
import platform
import re
import subprocess

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import require_admin
from ..models import Exercise, Module, Submission, TestCase, User
from ..sandbox import LANGUAGES, get_sandbox
from ..schemas import UserCreate, UserImportIn, UserUpdate
from ..security import hash_password
from ..serializers import user_out
from ..services import user_import

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return [user_out(u) for u in db.scalars(select(User).order_by(User.role, User.full_name))]


@router.post("/users", status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.scalar(select(User).where(func.lower(User.username) == body.username.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already exists")
    u = User(username=body.username, full_name=body.full_name, email=body.email, role=body.role,
             password_hash=hash_password(body.password))
    db.add(u)
    db.commit()
    return user_out(u)


@router.get("/users/import/template")
def import_template(format: str = "csv", _: User = Depends(require_admin)):
    """Empty sheet with the expected columns, for Excel or CSV."""
    if format == "xlsx":
        return Response(user_import.template_xlsx(),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="students-template.xlsx"'})
    return Response(user_import.template_csv(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="students-template.csv"'})


@router.post("/users/import")
def import_users(body: UserImportIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Create accounts in bulk from a CSV / .xlsx file.

    dry_run=true only validates and returns what would happen, row by row. The real
    import is all-or-nothing: if any row has an error nothing is written. Passwords
    (given or generated) are returned once so the admin can hand them out."""
    try:
        data = base64.b64decode(body.content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file could not be uploaded (invalid encoding).")
    try:
        rows = user_import.parse_rows(body.filename, data)
    except user_import.ImportFileError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))

    existing = {u.username.lower(): u for u in db.scalars(
        select(User).where(func.lower(User.username).in_([r.username.lower() for r in rows if r.username])))}
    out = []
    for r in rows:
        u = existing.get(r.username.lower())
        if u is not None and not r.errors and u.role == "admin":
            r.errors.append("an administrator account has this username")
        action = "error" if r.errors else ("create" if u is None else ("update" if body.on_existing == "update" else "skip"))
        out.append({"line": r.line, "username": r.username, "full_name": r.full_name, "email": r.email, "role": r.role,
                    "password_generated": r.password_generated, "action": action, "errors": r.errors, "_row": r, "_user": u})

    summary = {k: sum(1 for o in out if o["action"] == k) for k in ("create", "update", "skip", "error")}
    if not body.dry_run:
        if summary["error"]:
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                f"{summary['error']} row(s) have errors. Fix the file and try again - nothing was imported.")
        for o in out:
            r, u = o["_row"], o["_user"]
            if o["action"] == "create":
                db.add(User(username=r.username, full_name=r.full_name, email=r.email, role=r.role,
                            password_hash=hash_password(r.password)))
            elif o["action"] == "update":
                u.full_name = r.full_name
                if r.role_given:
                    u.role = r.role
                if r.email:
                    u.email = r.email
                u.password_hash = hash_password(r.password)
                u.is_active = True
        db.commit()
    for o in out:
        r = o.pop("_row")
        o.pop("_user")
        # passwords are only revealed for accounts actually written
        o["password"] = r.password if (not body.dry_run and o["action"] in ("create", "update")) else None
    return {"dry_run": body.dry_run, "summary": summary, "rows": out}


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db), me: User = Depends(require_admin)):
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    data = body.model_dump(exclude_unset=True)
    if u.id == me.id and (data.get("role", "admin") != "admin" or data.get("is_active") is False):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot demote or disable your own account")
    if "password" in data:
        pw = data.pop("password")
        if pw:
            u.password_hash = hash_password(pw)
    for k, v in data.items():
        setattr(u, k, v)
    db.commit()
    return user_out(u)


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), me: User = Depends(require_admin)):
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if u.id == me.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete your own account")
    db.delete(u)
    db.commit()
    return {"ok": True}


def _toolchain_version(cmd: str) -> str | None:
    try:
        out = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=5)
        return (out.stdout or out.stderr).splitlines()[0]
    except Exception:
        return None


@router.get("/system")
def system_info(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return {
        "python": platform.python_version(), "platform": platform.platform(),
        "database": re.sub(r"//([^:/]+):([^@]+)@", r"//\1:***@", settings.database_url),
        "sandbox": {"backend": get_sandbox().name, "time_limit_s": settings.run_timeout_s,
                    "memory_limit_mb": settings.memory_limit_mb, "max_output_bytes": settings.max_output_bytes,
                    "max_parallel": settings.max_parallel_runs},
        "languages": [{"key": k, "name": l.name, "available": l.available,
                       "version": _toolchain_version(l.toolchain) if l.available else None}
                      for k, l in LANGUAGES.items()],
        "counts": {"users": db.scalar(select(func.count(User.id))), "modules": db.scalar(select(func.count(Module.id))),
                   "exercises": db.scalar(select(func.count(Exercise.id))),
                   "tests": db.scalar(select(func.count(TestCase.id))),
                   "submissions": db.scalar(select(func.count(Submission.id)))},
    }
