"""Bulk account import from a CSV or Excel (.xlsx) file.

Accepted columns (header names are case/accent-insensitive, English or French):

    username   (required)  username, login, user, identifiant, matricule, student_id
    full_name  (required*) full_name, name, nom_complet, student      *or first_name + last_name
    first_name             first_name, firstname, prenom, given_name
    last_name              last_name, lastname, surname, nom, family_name
    password   (optional)  password, mot_de_passe, mdp, pass  - generated when empty
    email      (optional)  email, e-mail, mail, courriel
    role       (optional)  role, type - "student" (default) or "teacher"

CSV files may use ',', ';' or tab separators and UTF-8 or Windows-1252 encoding
(the default when Excel saves a CSV in French).
"""
from __future__ import annotations

import csv
import io
import re
import secrets
import unicodedata
from dataclasses import dataclass, field

MAX_ROWS = 2000
MAX_BYTES = 2 * 1024 * 1024
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_ALIASES = {
    "username": {"username", "user", "user_name", "login", "identifiant", "matricule", "student_id", "code_etudiant", "nom_utilisateur", "utilisateur"},
    "full_name": {"full_name", "fullname", "name", "nom_complet", "student", "etudiant", "nom_et_prenom", "nom_prenom", "display_name"},
    "first_name": {"first_name", "firstname", "first", "prenom", "prenoms", "given_name"},
    "last_name": {"last_name", "lastname", "last", "surname", "nom", "nom_de_famille", "family_name"},
    "password": {"password", "pass", "pwd", "mot_de_passe", "motdepasse", "mdp"},
    "email": {"email", "e_mail", "mail", "courriel", "adresse_email"},
    "role": {"role", "type", "profil"},
}
_ROLE_VALUES = {"student": "student", "etudiant": "student", "eleve": "student", "teacher": "teacher",
                "enseignant": "teacher", "professeur": "teacher", "prof": "teacher"}
# Unambiguous characters only: no 0/O, 1/l/I.
_PW_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"


class ImportFileError(ValueError):
    """The file as a whole cannot be read (wrong format, no header...)."""


@dataclass
class ImportRow:
    line: int
    username: str = ""
    full_name: str = ""
    email: str | None = None
    role: str = "student"
    role_given: bool = False
    password: str = ""
    password_generated: bool = False
    errors: list[str] = field(default_factory=list)


def _norm(header: object) -> str:
    s = unicodedata.normalize("NFKD", str(header or "")).encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _cell(v: object) -> str:
    """Excel gives numbers as floats (2026001.0) - turn whole numbers back into plain text."""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def generate_password(length: int = 8) -> str:
    return "".join(secrets.choice(_PW_ALPHABET) for _ in range(length))


def _read_csv(data: bytes) -> list[list[str]]:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - cp1252 decodes almost anything
        raise ImportFileError("Could not read the file's text encoding. Save it as 'CSV UTF-8'.")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
        if sample.count(";") > sample.count(","):
            dialect = type("semi", (csv.excel,), {"delimiter": ";"})
    return [row for row in csv.reader(io.StringIO(text), dialect)]


def _read_xlsx(data: bytes) -> list[list[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError as e:  # pragma: no cover
        raise ImportFileError("Excel support is not installed on the server (pip install openpyxl). Use a CSV file.") from e
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as e:
        raise ImportFileError("This is not a valid .xlsx file. In Excel use File > Save As > Excel Workbook (.xlsx).") from e
    ws = wb.worksheets[0]
    rows = [[_cell(c) for c in row] for row in ws.iter_rows(values_only=True)]
    wb.close()
    return rows


def read_table(filename: str, data: bytes) -> list[list[str]]:
    if len(data) > MAX_BYTES:
        raise ImportFileError("The file is too large (maximum 2 MB).")
    name = filename.lower()
    if name.endswith(".xlsx") or data[:2] == b"PK":
        return _read_xlsx(data)
    if name.endswith(".xls"):
        raise ImportFileError("Old .xls files are not supported. In Excel use File > Save As > Excel Workbook (.xlsx) or CSV.")
    if name.endswith((".csv", ".txt", ".tsv")) or not name:
        return _read_csv(data)
    raise ImportFileError("Unsupported file type. Upload a .csv or .xlsx file.")


def parse_rows(filename: str, data: bytes) -> list[ImportRow]:
    table = [[_cell(c) for c in r] for r in read_table(filename, data)]
    # first non-empty row is the header
    start = next((i for i, r in enumerate(table) if any(c for c in r)), None)
    if start is None:
        raise ImportFileError("The file is empty.")
    header = [_norm(h) for h in table[start]]
    cols: dict[str, int] = {}
    for i, h in enumerate(header):
        for key, names in _ALIASES.items():
            if h in names and key not in cols:
                cols[key] = i
    if "username" not in cols:
        raise ImportFileError("Missing a 'username' column. The first row must contain the column names "
                              "(username, full_name, password, email). Download the template to see the format.")
    if "full_name" not in cols and not ("first_name" in cols or "last_name" in cols):
        raise ImportFileError("Missing a 'full_name' column (or 'first_name' and 'last_name' columns).")

    body = table[start + 1:]
    if len(body) > MAX_ROWS:
        raise ImportFileError(f"Too many rows ({len(body)}). Import at most {MAX_ROWS} accounts at a time.")

    get = lambda r, k: r[cols[k]].strip() if k in cols and cols[k] < len(r) else ""  # noqa: E731
    rows: list[ImportRow] = []
    for offset, r in enumerate(body):
        if not any(c.strip() for c in r):
            continue  # skip blank lines
        row = ImportRow(line=start + offset + 2)
        row.username = get(r, "username")
        row.full_name = get(r, "full_name") or " ".join(x for x in (get(r, "first_name"), get(r, "last_name")) if x)
        row.email = get(r, "email") or None
        row.password = get(r, "password")
        role = _norm(get(r, "role"))
        if role:
            if role in _ROLE_VALUES:
                row.role, row.role_given = _ROLE_VALUES[role], True
            else:
                row.errors.append(f"unknown role '{get(r, 'role')}' (use student or teacher)")
        if not row.username:
            row.errors.append("username is empty")
        elif not USERNAME_RE.match(row.username):
            row.errors.append("username must be 3-64 characters: letters, digits, '.', '_' or '-' (no spaces or accents)")
        if not row.full_name:
            row.errors.append("name is empty")
        elif len(row.full_name) > 128:
            row.errors.append("name is longer than 128 characters")
        if row.email and not EMAIL_RE.match(row.email):
            row.errors.append(f"'{row.email}' is not a valid email")
        if row.password and len(row.password) < 6:
            row.errors.append("password must be at least 6 characters (leave it empty to generate one)")
        if not row.password:
            row.password = generate_password()
            row.password_generated = True
        rows.append(row)

    if not rows:
        raise ImportFileError("No accounts found below the header row.")
    seen: dict[str, int] = {}
    for row in rows:
        key = row.username.lower()
        if key and key in seen:
            row.errors.append(f"duplicate of line {seen[key]} in this file")
        elif key:
            seen[key] = row.line
    return rows


TEMPLATE_HEADER = ["username", "full_name", "password", "email"]
TEMPLATE_ROWS = [["se2026001", "Ana Santos", "", "ana.santos@example.edu"],
                 ["se2026002", "Bob Reyes", "mypass123", ""]]


def template_csv() -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(TEMPLATE_HEADER)
    w.writerows(TEMPLATE_ROWS)
    return buf.getvalue().encode("utf-8-sig")


def template_xlsx() -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Students"
    ws.append(TEMPLATE_HEADER)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in TEMPLATE_ROWS:
        ws.append(r)
    for col, width in zip("ABCD", (16, 28, 16, 30)):
        ws.column_dimensions[col].width = width
        # keep usernames/passwords as text so Excel does not turn 001 into 1
        for cell in ws[col]:
            cell.number_format = "@"
    ws2 = wb.create_sheet("Instructions")
    for line in ("username: required, 3-64 characters (letters, digits, . _ -)",
                 "full_name: required (or use first_name and last_name columns)",
                 "password: optional, at least 6 characters - generated when empty",
                 "email: optional", "role: optional column, student (default) or teacher",
                 "Only the first sheet is imported."):
        ws2.append([line])
    ws2.column_dimensions["A"].width = 70
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
