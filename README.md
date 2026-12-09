# PrepITD · Learn C programming

PrepITD is a learning platform for first-year students learning C. It includes guided lessons, a VS Code–style editor in the browser, automatic grading against hidden tests, XP, badges and a leaderboard, and a teacher dashboard with analytics.

```bash
python prepitd.py
```

On the first run, the launcher does the following:

1. Creates `.venv` and installs the Python dependencies.
2. Builds the React frontend if it is not already built. A pre-built copy ships in `frontend/dist`, so Node.js is only needed if you change the UI.
3. Initializes the SQLite database with the 10-module curriculum (50 exercises, 252 tests). No test students are created, and any left over from an earlier demo run are removed at launch.
4. Opens <http://127.0.0.1:8000> and prints the addresses other computers on the network can use (for example `http://192.168.1.233:8000`). The server listens on `0.0.0.0` by default, so the whole classroom LAN can connect.

**Requirements:** Python 3.10+, and `gcc` on the `PATH` to compile student code. On Windows, use WinLibs or MSYS2. On macOS, run `xcode-select --install`. On Debian/Ubuntu, install `build-essential`.

| Account | Password | Role |
|---|---|---|
| `student`, `marie.jean`, `pierre.louis`, … | `student123` | Only with `--demo` / `PREPITD_DEMO=1`: a test student and a demo class with simulated history |
| `teacher` | `teacher123` | Teacher dashboard |
| `admin` | `admin123` | Administrator (users, roles, system info) |

> Change these passwords (**Profile** page, or **Admin → Reset password**) before using the platform with a real class.

### Adding a class of students

Go to **Admin → Import students (CSV / Excel)**, or as an admin, use **Teacher → Students → Import students**. Upload a `.csv` or `.xlsx` file whose first row holds the column names:

| Column | | Notes |
|---|---|---|
| `username` | required | 3-64 characters: letters, digits, `.` `_` `-`. Also recognized: *matricule*, *login*, *student_id* |
| `full_name` | required | or two columns `first_name` + `last_name` (*prénom* + *nom*) |
| `password` | optional | at least 6 characters; generated when empty |
| `email`, `role` | optional | role is `student` (default) or `teacher` |

The dialog offers ready-made Excel and CSV templates. CSV files can be comma-, semicolon- or tab-separated, in UTF-8 or Windows encoding, so a CSV saved by French Excel works as is.

Every row is checked before anything is written: invalid usernames, duplicates, short passwords and bad emails are listed with their line numbers. The import runs only when the file has no errors, and then it creates all the rows at once. For usernames that already exist, you choose to skip them or to update their name, email and password. Afterwards, download the credentials CSV to hand out. Passwords are shown only at that moment.

### Launcher options

```
python prepitd.py --port 8080          # another port
python prepitd.py --host 127.0.0.1     # this computer only (default: 0.0.0.0, the whole LAN)
python prepitd.py --reset-db           # wipe and re-seed
python prepitd.py --demo               # add a test student + demo class (removed again on the next normal launch)
python prepitd.py --sandbox docker     # run student code in Docker containers
python prepitd.py --rebuild            # rebuild the frontend (needs Node.js 18+)
python prepitd.py --test               # run the backend test suite
```

### Run with Docker Compose (recommended for a shared server)

```bash
docker compose up -d --build      # build the image and start it on http://localhost:8000
docker compose logs -f prepitd    # follow the logs
docker compose down               # stop (data is kept in the prepitd-data volume)
docker compose down -v            # stop AND wipe the database (re-seeded on next start)
```

The image bundles the built frontend, the API and `gcc`/`g++`, so the host needs only Docker. Set `PREPITD_PORT=8080` to publish another port. The database, JWT secret and generated curriculum are stored in the `prepitd-data` volume. To use PostgreSQL, uncomment the `db` service in `docker-compose.yml` and set `PREPITD_DATABASE_URL`.

#### Classroom LAN access

The container listens on every network interface, so any device on the same network (for example the lab Wi-Fi) can reach it at `http://<server-ip>:8000`. On a Windows host, set it up once:

1. Run `lan-setup.ps1` (right-click → *Run with PowerShell*, and accept the administrator prompt). It allows inbound port 8000 **from the local subnet only** and prints the URLs to give to students.
2. Give the server a fixed IP (a DHCP reservation on the router, or a static IP) so the address doesn't change between classes.
3. Make sure the Wi-Fi doesn't use *client/AP isolation*. Many guest networks block device-to-device traffic, and the app is unreachable on them.

On Linux hosts, open the port with `sudo ufw allow from 192.168.0.0/24 to any port 8000 proto tcp` (adjust the subnet). To use another port, set `PREPITD_PORT=8080` in a `.env` file next to `docker-compose.yml` and run `lan-setup.ps1 -Port 8080`.

Security model inside the container:

- The server runs as root, but with only the `SETUID`, `SETGID`, `CHOWN`, `FOWNER`, `KILL` and `DAC_OVERRIDE` capabilities. The root filesystem is read-only, there is a pids limit, and `no-new-privileges` is set.
- Student code is compiled and run as the unprivileged `sandbox` account (`PREPITD_SANDBOX_USER`). This account cannot read `/app`, so even code that gets past the source policy cannot see the code, the database, the hidden tests or the secret key. It can only use its own throw-away working directory.
- Per-run limits (time, memory, output, no child processes) apply as usual.

---

## Features

**Student experience**

- **Two-pane workspace.** The left pane holds the concept explanation, learning objectives, task, examples ("▶ Try it"), constraints, grading rules and progressive hints. The right pane holds the Monaco editor: syntax highlighting, line numbers, auto-indentation, bracket colourisation, font zoom, and dark/light mode. The panes can be resized.
- **Compile / Run / Submit.**
  - **Compile** (Ctrl+B) shows compiler output.
  - **Run** (Ctrl+Enter) runs the program with custom input.
  - **Submit** (Ctrl+Shift+Enter) grades against all tests and shows ✅/❌ per test, expected vs received for public tests, a score, and XP.
- **Built-in tutor.** It translates GCC errors and crashes into beginner-friendly advice, for example "a semicolon is missing", "`scanf` needs `&x`", "integer division", or "infinite loop?".
- **Autosave.** Drafts are saved locally and on the server (Ctrl+S to save now). The submission history lets you reload any previous attempt.
- **Progression.** Each module has 5 levels: Easy, Easy, Medium, Medium, Hard. **M(n+1) unlocks when M(n) reaches 80 %**, where a module's percentage is the average of the best scores of its exercises.
- **Gamification.**
  - **XP:** Easy 10, Medium 25, Hard 50, earned in proportion to your *best* score, so resubmitting never farms XP.
  - **Levels** and **daily streaks**.
  - **18 badges**, including First Program, Perfect Score, Never Give Up, 100 Tests Passed, Condition Master, Loop Master, Array Expert, String Wizard, Pointer Pro, On Fire and Unstoppable.
  - A **leaderboard** (all-time or this week) with rank, XP, exercises solved, accuracy and last activity.
- **Responsive and accessible.** On mobile, the workspace switches between the Task and Code panes. The UI has keyboard navigation, visible focus states, ARIA roles and labels, and honours `prefers-reduced-motion`. Dark mode is the default.

**Teacher dashboard** (`/teacher`)

- **Overview:** KPIs, submissions per day, outcome breakdown, average completion per module, and top students.
- **Students:** a sortable table, plus a per-student progress map, badges and submission history.
- **Submission review:** student code, compilation output, execution logs per test (input, expected, received, stderr, exit code, time) including hidden tests, timestamp, and **re-grade with current tests**.
- **Exercise management:**
  - Create, edit, duplicate, delete, publish or unpublish exercises.
  - Edit the statement and concept in Markdown with a live preview, plus starter code and the reference solution.
  - Import or export everything, or one module at a time, as JSON.
- **Test management:**
  - View, add, edit, hide or show, and enable or disable tests.
  - Set per-test weight, comparison mode (`normalized`, `exact`, `tokens`, `numeric ±0.01`) and an optional hint shown when the test fails.
  - **Validate the reference solution** against the tests.
  - **Generate expected outputs** from the solution.
- **Analytics** for each exercise: success rate, average attempts, average and best scores, common failures (wrong answer, crash, timeout…), frequent compiler errors, the most failed test cases, and the distribution of best scores.

**Administrator** (`/admin`): create users, change roles, disable or delete accounts, and reset passwords. The page also shows sandbox limits, available language toolchains and database counts.

---

## Architecture

```
prepitd.py                     launcher (venv, deps, build, seed, uvicorn)
backend/
  app/
    main.py                    FastAPI app: /api/* + serves the built SPA
    config.py                  every setting overridable via PREPITD_* env vars
    database.py                SQLAlchemy 2 engine (SQLite → PostgreSQL by URL)
    models.py                  User, Module, Exercise, TestCase, Submission, Progress, UserBadge, ActivityDay
    security.py / deps.py      PBKDF2 password hashing, JWT, role guards (student / teacher / admin)
    serializers.py             the ONLY place deciding what each role sees (hidden tests stripped here)
    routers/
      auth.py                  login, register, me, change password
      learn.py                 modules, exercise, compile/run/submit, drafts, dashboard, leaderboard
      teacher.py               students, submissions, exercises & tests CRUD, import/export, analytics
      admin.py                 users & roles, system info
    services/
      grading.py               policy check → compile → run tests → compare → report
      gamification.py          XP, unlock rule, streaks, badges
      tutor.py                 TutorProvider interface + rule-based tutor (AI tutor plugs in here)
    sandbox/
      base.py                  Sandbox / Program / Limits / RunResult abstractions
      languages.py             language registry (C, C++, Python, Java)
      policy.py                static source policy (file/network/process APIs rejected)
      local.py                 isolated local processes (Job Objects / rlimits / netns)
      docker.py                one throw-away container per compile/run
    seed/
      curriculum_m1_m5.py      curriculum content (concepts, tasks, hints, solutions, test inputs)
      curriculum_m6_m10.py
      curriculum.py            compiles solutions → generates expected outputs → curriculum.json
      seed.py                  schema + default accounts + optional demo class
  tests/                       end-to-end API tests (real compiler, real sandbox)
frontend/                      React 19 + TypeScript + Vite + Monaco (bundled locally, works offline)
  src/pages/                   Login, Dashboard, Learn, Exercise, Leaderboard, Profile, Admin, teacher/*
data/                          SQLite database + generated JWT secret (git-ignored)
```

### Grading pipeline

1. **Static policy check.** Comments and strings are stripped first. Then headers and calls such as `system`, `fork`, `fopen`, `remove`, sockets, `windows.h` and `asm` are rejected with a clear message.
2. **Compile** in a fresh temporary directory: `gcc -std=c11 -Wall -Wextra … -lm`.
3. **Run each enabled test** in the sandbox with its `stdin`, under time, memory and output limits.
4. **Compare** each output using the test's mode. `normalized` ignores trailing whitespace and blank lines at the end.
5. **Score** = weighted pass rate. The result is saved as a `Submission`, then progress, XP, badges and unlocks are updated.
6. **Build the student view.** Hidden tests show only pass/fail, a generic reason (wrong answer, timeout, crash) and the teacher's optional hint. Their input, expected output and actual output never leave the server.

### Sandbox: secure code execution

| Threat | Protection |
|---|---|
| Infinite loop | Wall-clock timeout (2 s) plus a CPU-time limit; the whole process tree is killed |
| Memory bomb | Memory cap (128 MB): Job Object `ProcessMemoryLimit` on Windows, `RLIMIT_AS` on POSIX |
| Fork bomb / shells | Windows Job Object allows **1 active process**; POSIX `RLIMIT_NPROC=0`; `system`/`exec*` rejected by policy |
| File deletion / writes | Policy rejects file APIs; runs in an empty temp dir with a minimal environment; `RLIMIT_FSIZE` |
| Network access | Policy rejects socket APIs; on Linux, a private empty network namespace (`unshare -rn`) when available; Docker uses `--network none` |
| Output flooding | Output is capped at 64 KB and the program is killed |
| Crash dialogs (Windows) | `SetErrorMode` + `DIE_ON_UNHANDLED_EXCEPTION` |
| Overload | Semaphore limits parallel executions |

For a multi-user server, use `PREPITD_SANDBOX=docker`. Every compile and every test then runs in a disposable container with `--network none`, `--read-only`, `--cap-drop ALL`, `no-new-privileges`, `--pids-limit`, `--memory` and a non-root user. Both backends implement the same `Sandbox` interface, so a remote worker pool can be added the same way.

### Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `PREPITD_DATABASE_URL` | `sqlite:///data/prepitd.db` | e.g. `postgresql+psycopg://user:pw@host/prepitd` (then `pip install psycopg[binary]`) |
| `PREPITD_SECRET_KEY` | random, persisted in `data/.secret_key` | JWT signing key |
| `PREPITD_SANDBOX` | `local` | `local` or `docker` |
| `PREPITD_RUN_TIMEOUT` / `PREPITD_MEMORY_MB` / `PREPITD_MAX_OUTPUT` | `2.0` / `128` / `65536` | per-test limits |
| `PREPITD_MAX_PARALLEL` | `4` | concurrent sandbox executions |
| `PREPITD_ALLOW_REGISTRATION` | `1` | `0` = only admins create accounts |
| `PREPITD_DEMO` | `0` | `1` = test student + demo class; `0` = none, leftovers removed at startup |
| `PREPITD_TOKEN_MINUTES` | `720` | JWT lifetime |
| `PREPITD_SANDBOX_USER` | *(empty)*; `sandbox` in Docker | POSIX account that runs student code (needs a root server process) |

---

## Authoring exercises

Teachers normally use the UI (**Teacher → Exercises & tests**). Import and export use this JSON format:

```json
{
  "modules": [{
    "code": "M11", "title": "Dynamic Memory", "icon": "🧠", "topics": ["malloc", "free"],
    "exercises": [{
      "code": "M11.1", "title": "Allocate an array", "difficulty": "easy",
      "statement": "Markdown task…", "concept": "Markdown explanation…",
      "objectives": ["…"], "constraints": ["…"], "hints": ["first hint", "second hint"],
      "starter_code": "#include <stdio.h>\n…", "solution_code": "…",
      "tests": [
        { "input": "5", "expected": "25", "hidden": false },
        { "input": "-3", "expected": "9", "hidden": true, "failure_hint": "Negative numbers?" }
      ]
    }]
  }]
}
```

The built-in curriculum lives in `backend/app/seed/curriculum_*.py`. After editing it, regenerate and verify the expected outputs. This compiles each reference solution, runs every test twice to check determinism, and fails if any solution doesn't score 100%:

```bash
cd backend && ../.venv/Scripts/python -m app.seed.curriculum     # Windows
cd backend && ../.venv/bin/python -m app.seed.curriculum         # macOS / Linux
```

## Development

```bash
python prepitd.py --no-browser          # API on :8000
cd frontend && npm install && npm run dev   # UI with hot reload on :5173 (proxies /api)
python prepitd.py --test                # backend tests
cd frontend && npm run typecheck        # TypeScript
```

The OpenAPI documentation is at `/api/docs`.

## Extension points (future roadmap)

| Feature | Where it plugs in |
|---|---|
| **C++ / Python / Java** | Already registered in `sandbox/languages.py` and enabled automatically when the toolchain is installed. Exercises carry a `language` field, and the editor and grader follow it. |
| **AI Tutor / intelligent hints** | Implement `services.tutor.TutorProvider.tips(code, compile_output, status, results)` (for example, an LLM call) and assign it to `tutor`. It already receives the full grading context. |
| **Plagiarism detection** | Every `Submission` stores the full code per user and exercise. Add a service that compares accepted submissions (token n-grams or AST fingerprints) and a teacher view. |
| **Assignments / exams / contests** | Add an `Assignment` model (a set of exercises, time window, settings such as hidden hints or a frozen leaderboard). Grading, sandbox and analytics are reused unchanged. |
| **Classroom management** | Add a `Classroom` model with enrolments. Teacher queries in `routers/teacher.py` filter by class. |
| **Scaling execution** | Implement a `Sandbox` that sends jobs to a queue of worker machines (Docker or Firecracker). |
| **PostgreSQL** | Set `PREPITD_DATABASE_URL`. The models use only portable types. Add Alembic when the schema starts evolving. |
