"""Request bodies (validated by Pydantic). Responses are built by app/serializers.py so
that what each role may see is decided in exactly one place."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

RoleName = Literal["student", "teacher", "admin"]
DifficultyName = Literal["easy", "medium", "hard"]
CompareMode = Literal["exact", "normalized", "tokens", "numeric"]


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=6, max_length=128)
    email: str | None = Field(default=None, max_length=255)


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class CodeIn(BaseModel):
    code: str = Field(max_length=64 * 1024)


class RunIn(CodeIn):
    stdin: str = Field(default="", max_length=64 * 1024)


class TestCaseIn(BaseModel):
    name: str = Field(default="", max_length=128)
    input: str = ""
    expected: str = ""
    hidden: bool = True
    enabled: bool = True
    compare_mode: CompareMode = "normalized"
    weight: int = Field(default=1, ge=0, le=100)
    order: int | None = None
    failure_hint: str = ""


class TestCaseUpdate(BaseModel):
    name: str | None = None
    input: str | None = None
    expected: str | None = None
    hidden: bool | None = None
    enabled: bool | None = None
    compare_mode: CompareMode | None = None
    weight: int | None = Field(default=None, ge=0, le=100)
    order: int | None = None
    failure_hint: str | None = None


class ExerciseIn(BaseModel):
    module_id: int
    code: str = Field(min_length=1, max_length=16)
    title: str = Field(min_length=1, max_length=160)
    difficulty: DifficultyName = "easy"
    order: int | None = None
    language: str = "c"
    statement: str = ""
    concept: str = ""
    objectives: list[str] = []
    examples: list[dict] = []
    constraints: list[str] = []
    hints: list[str] = []
    starter_code: str = ""
    solution_code: str = ""
    is_published: bool = True
    tests: list[TestCaseIn] = []


class ExerciseUpdate(BaseModel):
    module_id: int | None = None
    code: str | None = Field(default=None, min_length=1, max_length=16)
    title: str | None = None
    difficulty: DifficultyName | None = None
    order: int | None = None
    language: str | None = None
    statement: str | None = None
    concept: str | None = None
    objectives: list[str] | None = None
    examples: list[dict] | None = None
    constraints: list[str] | None = None
    hints: list[str] | None = None
    starter_code: str | None = None
    solution_code: str | None = None
    is_published: bool | None = None


class ModuleIn(BaseModel):
    code: str = Field(min_length=1, max_length=16)
    title: str = Field(min_length=1, max_length=128)
    description: str = ""
    topics: list[str] = []
    order: int | None = None
    language: str = "c"
    icon: str = "📦"


class ModuleUpdate(BaseModel):
    code: str | None = None
    title: str | None = None
    description: str | None = None
    topics: list[str] | None = None
    order: int | None = None
    icon: str | None = None


class ImportIn(BaseModel):
    modules: list[dict]
    overwrite: bool = False   # replace exercises that already exist (matched by code)


class ValidateIn(BaseModel):
    fill_expected: bool = False  # overwrite expected outputs with the reference solution's output


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=6, max_length=128)
    role: RoleName = "student"
    email: str | None = None


class UserImportIn(BaseModel):
    filename: str = Field(max_length=255)
    content_base64: str = Field(max_length=3 * 1024 * 1024)
    on_existing: Literal["skip", "update"] = "skip"
    dry_run: bool = True


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: RoleName | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)
    email: str | None = None
