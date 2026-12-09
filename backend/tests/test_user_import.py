"""Bulk student import from CSV / Excel."""
import base64
import io
import uuid

from openpyxl import Workbook


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def _import(client, admin, filename, data, dry_run=True, on_existing="skip"):
    return client.post("/api/admin/users/import", headers=admin, json={
        "filename": filename, "content_base64": _b64(data), "dry_run": dry_run, "on_existing": on_existing})


def _login(client, username, password):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_import_requires_admin(client, teacher):
    r = client.post("/api/admin/users/import", headers=teacher, json={"filename": "a.csv", "content_base64": ""})
    assert r.status_code == 403


def test_csv_preview_then_import_and_login(client, admin):
    p = uuid.uuid4().hex[:6]
    csv_text = f"username,full_name,password,email\nst{p}a,Ana Santos,,ana@example.edu\nst{p}b,Bob Reyes,mypass123,\n"
    r = _import(client, admin, "students.csv", csv_text.encode())
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["summary"] == {"create": 2, "update": 0, "skip": 0, "error": 0}
    assert all(row["password"] is None for row in body["rows"])          # dry run never reveals passwords
    assert _login(client, f"st{p}a", "x" * 8).status_code == 401           # nothing written yet

    body = _import(client, admin, "students.csv", csv_text.encode(), dry_run=False).json()
    rows = {row["username"]: row for row in body["rows"]}
    assert rows[f"st{p}a"]["password_generated"] and len(rows[f"st{p}a"]["password"]) == 8
    assert rows[f"st{p}b"]["password"] == "mypass123"
    me = _login(client, f"st{p}a", rows[f"st{p}a"]["password"])
    assert me.status_code == 200 and me.json()["user"]["role"] == "student"

    # second import: existing accounts are skipped by default, or updated on request
    again = _import(client, admin, "students.csv", csv_text.encode(), dry_run=False).json()
    assert again["summary"]["skip"] == 2
    upd = _import(client, admin, "students.csv", csv_text.replace("Bob Reyes", "Robert Reyes").encode(),
                  dry_run=False, on_existing="update").json()
    assert upd["summary"]["update"] == 2
    assert _login(client, f"st{p}b", "mypass123").json()["user"]["full_name"] == "Robert Reyes"


def test_french_excel_csv_semicolon_cp1252_first_last_name(client, admin):
    p = uuid.uuid4().hex[:6]
    text = f"Matricule;Nom;Prénom;Mot de passe\nfr{p}1;Désir;Lucie;secret12\n\nfr{p}2;Noël;Jean-Marc;\n"
    body = _import(client, admin, "classe.csv", text.encode("cp1252")).json()
    assert body["summary"]["create"] == 2
    names = [r["full_name"] for r in body["rows"]]
    assert names == ["Lucie Désir", "Jean-Marc Noël"]


def test_xlsx_with_numeric_ids(client, admin):
    base = int(uuid.uuid4().int % 10**8) + 10**8
    wb = Workbook()
    ws = wb.active
    ws.append(["Username", "Full Name", "Email", "Role"])
    ws.append([base, "Ana Santos", "ana@example.edu", "student"])
    ws.append([base + 1, "Prof Smith", None, "Teacher"])
    buf = io.BytesIO()
    wb.save(buf)
    body = _import(client, admin, "class.xlsx", buf.getvalue(), dry_run=False).json()
    assert body["summary"]["create"] == 2
    assert [r["username"] for r in body["rows"]] == [str(base), str(base + 1)]     # no "123.0"
    assert body["rows"][1]["role"] == "teacher"


def test_row_errors_block_the_whole_import(client, admin):
    p = uuid.uuid4().hex[:6]
    text = (f"username,full_name,password,email\nok{p},Good Row,,\nbad name,Spaces,,\nab,Too Short,,\n"
            f"ok{p},Duplicate,,\nnm{p},,,\npw{p},Short Pw,123,\nem{p},Bad Mail,,not-an-email\nadmin,Clash,,\n")
    body = _import(client, admin, "x.csv", text.encode()).json()
    errs = {r["line"]: r["errors"] for r in body["rows"] if r["errors"]}
    assert body["summary"]["create"] == 1 and body["summary"]["error"] == 7, body
    assert any("duplicate of line 2" in e for e in errs[5])
    assert any("administrator" in e for e in errs[9])
    r = _import(client, admin, "x.csv", text.encode(), dry_run=False)
    assert r.status_code == 400 and "nothing was imported" in r.json()["detail"]
    assert _import(client, admin, "x.csv", f"username,full_name\nok{p},Good Row\n".encode()).json()["summary"]["create"] == 1


def test_bad_files_are_explained(client, admin):
    assert "username" in _import(client, admin, "a.csv", b"name,email\nAna,a@b.co\n").json()["detail"]
    assert ".xlsx" in _import(client, admin, "old.xls", b"\xd0\xcf\x11\xe0").json()["detail"]
    assert "empty" in _import(client, admin, "a.csv", b"").json()["detail"]


def test_templates(client, admin):
    csv_t = client.get("/api/admin/users/import/template?format=csv", headers=admin)
    assert csv_t.status_code == 200 and csv_t.content.decode("utf-8-sig").startswith("username,full_name,password,email")
    x = client.get("/api/admin/users/import/template?format=xlsx", headers=admin)
    assert x.status_code == 200 and x.content[:2] == b"PK"
    # the template itself imports cleanly
    assert _import(client, admin, "students-template.xlsx", x.content).json()["summary"]["error"] == 0
