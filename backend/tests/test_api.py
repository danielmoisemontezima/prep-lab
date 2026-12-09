"""End-to-end API tests (real compiler, real sandbox)."""
from __future__ import annotations

from app.services.grading import outputs_match


def _modules(client, h):
    return client.get("/api/modules", headers=h).json()["modules"]


def _exercise_id(client, h, code):
    for m in _modules(client, h):
        for e in m["exercises"]:
            if e["code"] == code:
                return e["id"]
    raise KeyError(code)


def _solution(client, teacher, ex_id):
    return client.get(f"/api/teacher/exercises/{ex_id}", headers=teacher).json()["solution_code"]


# ------------------------------------------------------------------ auth
def test_login_rejects_bad_password(client):
    assert client.post("/api/auth/login", json={"username": "teacher", "password": "nope"}).status_code == 401


def test_requires_token(client):
    assert client.get("/api/modules").status_code == 401
    assert client.get("/api/modules", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_role_guards(client, new_student, teacher):
    assert client.get("/api/teacher/overview", headers=new_student).status_code == 403
    assert client.get("/api/admin/users", headers=new_student).status_code == 403
    assert client.get("/api/admin/users", headers=teacher).status_code == 403
    assert client.get("/api/teacher/overview", headers=teacher).status_code == 200


# ------------------------------------------------------------------ hidden tests
def test_student_never_sees_hidden_tests_or_solution(client, new_student, teacher):
    ex_id = _exercise_id(client, new_student, "M1.2")
    data = client.get(f"/api/exercises/{ex_id}", headers=new_student).json()
    full = client.get(f"/api/teacher/exercises/{ex_id}", headers=teacher).json()
    hidden = [t for t in full["tests"] if t["hidden"]]
    assert hidden and data["hidden_test_count"] == len(hidden)
    assert "solution_code" not in data and "tests" not in data
    shown_inputs = {e["input"] for e in data["examples"]}
    assert not ({t["input"] for t in hidden} & shown_inputs)
    # submit a wrong program: hidden results must not leak input/expected/actual
    bad = '#include <stdio.h>\nint main(void){int a,b;scanf("%d %d",&a,&b);printf("%d\\n",a+b+(a==0));return 0;}'
    res = client.post(f"/api/exercises/{ex_id}/submit", json={"code": bad}, headers=new_student).json()
    for r in res["submission"]["results"]:
        if r["hidden"]:
            assert "input" not in r and "expected" not in r and "actual" not in r
    hist = client.get(f"/api/exercises/{ex_id}/submissions", headers=new_student).json()
    assert all("expected" not in r for s in hist for r in s["results"] if r["hidden"])


# ------------------------------------------------------------------ grading + gamification
def test_correct_submission_scores_100_and_awards_xp_and_badges(client, new_student, teacher):
    ex_id = _exercise_id(client, new_student, "M1.1")
    res = client.post(f"/api/exercises/{ex_id}/submit", json={"code": _solution(client, teacher, ex_id)},
                      headers=new_student).json()
    assert res["submission"]["status"] == "accepted"
    assert res["submission"]["score"] == 100
    assert res["xp_gained"] == 10
    keys = {b["key"] for b in res["new_badges"]}
    assert {"first_program", "perfect_score"} <= keys
    # resubmitting doesn't farm XP
    again = client.post(f"/api/exercises/{ex_id}/submit", json={"code": _solution(client, teacher, ex_id)},
                        headers=new_student).json()
    assert again["xp_gained"] == 0


def test_locked_module_is_forbidden(client, new_student):
    ex_id = _exercise_id(client, new_student, "M3.2")
    assert client.get(f"/api/exercises/{ex_id}", headers=new_student).status_code == 403
    sub = client.post(f"/api/exercises/{ex_id}/submit", json={"code": "int main(void){return 0;}"}, headers=new_student)
    assert sub.status_code == 403  # M3 is locked for a new student


def test_partial_score_on_unlocked_module(client, new_student):
    ex_id = _exercise_id(client, new_student, "M1.2")
    code = '#include <stdio.h>\nint main(void){int a,b;scanf("%d %d",&a,&b);if(a<0||b<0)return 0;printf("%d\\n",a+b);return 0;}'
    res = client.post(f"/api/exercises/{ex_id}/submit", json={"code": code}, headers=new_student).json()
    s = res["submission"]
    assert s["status"] == "partial" and 0 < s["score"] < 100
    assert s["passed"] == sum(1 for r in s["results"] if r["passed"])
    assert res["xp_gained"] == round(10 * s["score"] / 100)


def test_compile_error_and_tips(client, new_student):
    ex_id = _exercise_id(client, new_student, "M1.2")
    r = client.post(f"/api/exercises/{ex_id}/compile", json={"code": "int main(void){ int x = 3 return 0; }"},
                    headers=new_student).json()
    assert r["status"] == "compile_error" and "error" in r["output"]
    assert any("semicolon" in t for t in r["tips"])


def test_run_with_custom_input(client, new_student):
    ex_id = _exercise_id(client, new_student, "M1.2")
    code = '#include <stdio.h>\nint main(void){int a,b;scanf("%d %d",&a,&b);printf("%d\\n",a*b);return 0;}'
    r = client.post(f"/api/exercises/{ex_id}/run", json={"code": code, "stdin": "6 7"}, headers=new_student).json()
    assert r["status"] == "ok" and r["stdout"].strip() == "42"


def test_sandbox_infinite_loop_and_policy(client, new_student):
    ex_id = _exercise_id(client, new_student, "M1.2")
    r = client.post(f"/api/exercises/{ex_id}/run", json={"code": "int main(void){for(;;);}", "stdin": ""},
                    headers=new_student).json()
    assert r["status"] == "timeout"
    r = client.post(f"/api/exercises/{ex_id}/run",
                    json={"code": '#include <stdio.h>\nint main(void){remove("x.txt");return 0;}', "stdin": ""},
                    headers=new_student).json()
    assert r["status"] == "policy_violation"
    r = client.post(f"/api/exercises/{ex_id}/run",
                    json={"code": '#include <stdlib.h>\nint main(void){int*p=0;return *p;}', "stdin": ""},
                    headers=new_student).json()
    assert r["status"] == "runtime_error" and "memory" in r["message"].lower()


def test_module_unlocking_at_80_percent(client, new_student, teacher):
    mods = _modules(client, new_student)
    assert mods[0]["unlocked"] and not mods[1]["unlocked"]
    m1 = mods[0]["exercises"]
    for e in m1[:4]:  # 4 of 5 exercises at 100% -> 80%
        r = client.post(f"/api/exercises/{e['id']}/submit", json={"code": _solution(client, teacher, e["id"])},
                        headers=new_student).json()
        assert r["submission"]["score"] == 100
    assert any(u["code"] == "M2" for u in r["unlocked_modules"])
    mods = _modules(client, new_student)
    assert mods[0]["completion"] == 80.0 and mods[1]["unlocked"] and not mods[2]["unlocked"]


def test_dashboard_and_leaderboard(client, new_student):
    d = client.get("/api/me/dashboard", headers=new_student).json()
    assert {"user", "streak", "stats", "badges", "modules"} <= d.keys()
    lb = client.get("/api/leaderboard", headers=new_student).json()["rows"]
    assert lb[0]["rank"] == 1 and lb[0]["xp"] >= lb[-1]["xp"]
    assert {"full_name", "xp", "solved", "accuracy", "last_active"} <= lb[0].keys()


# ------------------------------------------------------------------ teacher tools
def test_exercise_crud_tests_duplicate_and_export_import(client, teacher, new_student):
    mod_id = client.get("/api/teacher/modules", headers=teacher).json()["modules"][0]["id"]
    body = {"module_id": mod_id, "code": "T9.9", "title": "Triple", "difficulty": "easy",
            "statement": "Print 3*n", "solution_code": '#include <stdio.h>\nint main(void){int n;scanf("%d",&n);printf("%d\\n",3*n);return 0;}',
            "tests": [{"input": "2", "expected": "6", "hidden": False}, {"input": "5", "expected": "", "hidden": True}]}
    ex = client.post("/api/teacher/exercises", json=body, headers=teacher)
    assert ex.status_code == 201, ex.text
    ex = ex.json()
    # fill expected outputs from the solution, then validate = 100%
    rep = client.post(f"/api/teacher/exercises/{ex['id']}/validate", json={"fill_expected": True}, headers=teacher).json()
    assert rep["score"] == 100
    full = client.get(f"/api/teacher/exercises/{ex['id']}", headers=teacher).json()
    assert full["tests"][1]["expected"].strip() == "15"
    # add / modify / disable a test
    t = client.post(f"/api/teacher/exercises/{ex['id']}/tests", json={"input": "0", "expected": "0"}, headers=teacher).json()
    assert client.put(f"/api/teacher/tests/{t['id']}", json={"enabled": False}, headers=teacher).json()["enabled"] is False
    # duplicate
    dup = client.post(f"/api/teacher/exercises/{ex['id']}/duplicate", headers=teacher).json()
    assert dup["code"].startswith("T9.9-copy") and len(dup["tests"]) == 3 and dup["is_published"] is False
    # export -> delete -> import
    exported = client.get("/api/teacher/export", headers=teacher).json()
    assert exported["format"] == "prepitd-exercises"
    assert client.delete(f"/api/teacher/exercises/{dup['id']}", headers=teacher).json()["ok"]
    res = client.post("/api/teacher/import", json={"modules": exported["modules"]}, headers=teacher).json()
    assert dup["code"] in res["created"] and "T9.9" in res["skipped"]
    # analytics
    a = client.get(f"/api/teacher/analytics/exercises/{ex['id']}", headers=teacher).json()
    assert {"success_rate", "avg_attempts", "avg_score", "common_failures", "most_failed_tests"} <= a.keys()
    client.delete(f"/api/teacher/exercises/{ex['id']}", headers=teacher)


def test_teacher_submission_review_shows_hidden_details(client, teacher):
    subs = client.get("/api/teacher/submissions?limit=5", headers=teacher).json()
    assert subs["total"] > 0
    detail = client.get(f"/api/teacher/submissions/{subs['items'][0]['id']}", headers=teacher).json()
    assert {"code", "compile_output", "results", "created_at", "user"} <= detail.keys()
    hidden = [r for r in detail["results"] if r["hidden"]]
    assert all("expected" in r for r in hidden)


def test_analytics_overview(client, teacher):
    rows = client.get("/api/teacher/analytics/exercises", headers=teacher).json()
    assert len(rows) >= 50
    assert any(r["submissions"] > 0 for r in rows)


def test_admin_user_management(client, admin):
    u = client.post("/api/admin/users", json={"username": "newteacher", "full_name": "New T", "password": "abcdef",
                                               "role": "teacher"}, headers=admin)
    assert u.status_code == 201
    uid = u.json()["id"]
    assert client.put(f"/api/admin/users/{uid}", json={"role": "student"}, headers=admin).json()["role"] == "student"
    assert client.delete(f"/api/admin/users/{uid}", headers=admin).json()["ok"]
    info = client.get("/api/admin/system", headers=admin).json()
    assert info["sandbox"]["backend"] == "local"


# ------------------------------------------------------------------ comparison
def test_output_comparison_modes():
    assert outputs_match("15\n", "15")
    assert outputs_match("a b\n", "a b   \n\n")
    assert not outputs_match("15", "16")
    assert outputs_match("1 2 3", "1\n2\n3", "tokens")
    assert outputs_match("78.54", "78.5398", "numeric")
    assert not outputs_match("78.54", "78.70", "numeric")
    assert not outputs_match("a\n", "a", "exact")
