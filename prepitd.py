#!/usr/bin/env python3
"""PrepITD - educational C programming platform.

    python prepitd.py                 start the platform on every network interface (port 8000)

Options:
    --port 8000         HTTP port               --host 0.0.0.0     bind address (127.0.0.1 = this computer only)
    --no-browser        don't open a browser    --reset-db          wipe and re-seed the database
    --demo              add the "student" test account and a demo class (default: none; leftovers are removed)
    --rebuild           force a rebuild of the React frontend (needs Node.js)
    --sandbox docker    run student code in Docker containers instead of local isolated processes
    --test              run the backend test-suite and exit
    --no-venv           use the current interpreter instead of the managed .venv

First run: creates .venv, installs the Python dependencies, builds the frontend if needed
(a pre-built copy ships in frontend/dist), compiles the curriculum and seeds the database.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import threading
import time
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = ROOT / ".venv"
REQUIREMENTS = BACKEND / "requirements.txt"
IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:  # make emoji / accents printable on legacy consoles
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

C = {"b": "\033[1m", "g": "\033[32m", "y": "\033[33m", "r": "\033[31m", "c": "\033[36m", "m": "\033[35m", "0": "\033[0m"}
if not sys.stdout.isatty() and not os.environ.get("FORCE_COLOR"):
    C = {k: "" for k in C}


def say(msg: str, color: str = "c") -> None:
    print(f"{C[color]}▸{C['0']} {msg}", flush=True)


def fail(msg: str) -> None:
    print(f"{C['r']}✖ {msg}{C['0']}", file=sys.stderr, flush=True)
    sys.exit(1)


# ----------------------------------------------------------------- environment
def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")


def in_managed_venv() -> bool:
    try:
        return Path(sys.prefix).resolve() == VENV.resolve()
    except OSError:
        return False


def ensure_venv_and_reexec(argv: list[str]) -> None:
    """Create .venv, install requirements when they change, then re-run inside it."""
    if not venv_python().exists():
        say("Creating virtual environment in .venv …")
        venv.EnvBuilder(with_pip=True).create(VENV)
    req_hash = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    marker = VENV / ".prepitd-requirements"
    if not marker.exists() or marker.read_text().strip() != req_hash:
        say("Installing Python dependencies (FastAPI, SQLAlchemy, PyJWT, Uvicorn) …")
        r = subprocess.run([str(venv_python()), "-m", "pip", "install", "--disable-pip-version-check", "-q",
                            "-r", str(REQUIREMENTS)])
        if r.returncode != 0:
            fail("pip install failed - check your internet connection and retry.")
        marker.write_text(req_hash)
    os.environ["PREPITD_IN_VENV"] = "1"
    cmd = [str(venv_python()), str(Path(__file__).resolve()), *argv]
    if IS_WINDOWS:  # os.execv on Windows does not keep the console attached properly
        try:
            sys.exit(subprocess.call(cmd))
        except KeyboardInterrupt:
            sys.exit(130)
    os.execv(cmd[0], cmd)


def newest_mtime(paths: list[Path]) -> float:
    latest = 0.0
    for base in paths:
        if base.is_file():
            latest = max(latest, base.stat().st_mtime)
        elif base.is_dir():
            for p in base.rglob("*"):
                if p.is_file():
                    latest = max(latest, p.stat().st_mtime)
    return latest


def ensure_frontend(force: bool) -> None:
    index = FRONTEND / "dist" / "index.html"
    sources = [FRONTEND / "src", FRONTEND / "index.html", FRONTEND / "package.json", FRONTEND / "vite.config.ts"]
    stale = index.exists() and (FRONTEND / "src").exists() and newest_mtime(sources) > index.stat().st_mtime
    if index.exists() and not force and not stale:
        return
    npm = shutil.which("npm")
    if not npm:
        if index.exists():
            say("Frontend sources changed but Node.js is not installed - using the existing build.", "y")
            return
        fail("The frontend is not built and Node.js/npm was not found. Install Node.js 18+ from https://nodejs.org and retry.")
    say("Building the React frontend (first run takes a minute) …")
    if not (FRONTEND / "node_modules").exists() or force:
        r = subprocess.run([npm, "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=FRONTEND, shell=IS_WINDOWS)
        if r.returncode != 0:
            fail("npm install failed.")
    r = subprocess.run([npm, "run", "build"], cwd=FRONTEND, shell=IS_WINDOWS)
    if r.returncode != 0:
        if index.exists():
            say("Frontend build failed - falling back to the previous build.", "y")
            return
        fail("Frontend build failed.")


def check_compiler() -> bool:
    gcc = shutil.which("gcc")
    if gcc:
        try:
            version = subprocess.run([gcc, "--version"], capture_output=True, text=True, timeout=10).stdout.splitlines()[0]
        except Exception:
            version = gcc
        say(f"C compiler: {version}", "g")
        return True
    print(f"""{C['y']}⚠ No C compiler (gcc) found on PATH - students will not be able to compile code.
   Windows : install MSYS2 / WinLibs (https://winlibs.com) and add its bin folder to PATH
   macOS   : xcode-select --install
   Linux   : sudo apt install build-essential{C['0']}""", flush=True)
    return False


# ----------------------------------------------------------------- main
def lan_addresses() -> list[str]:
    """IPv4 addresses other machines on the LAN can use to reach this computer."""
    import socket
    found: list[str] = []
    try:  # the interface used for outgoing traffic (no packet is actually sent)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            found.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    # skip loopback, link-local and the virtual WSL/Docker/Hyper-V switches
    return [ip for ip in dict.fromkeys(found)
            if not ip.startswith(("127.", "169.254.", "172.17.", "192.168.96."))]


def main() -> None:
    parser = argparse.ArgumentParser(description="PrepITD - learn C programming", formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default=os.environ.get("PREPITD_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PREPITD_PORT", "8000")))
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--reset-db", action="store_true")
    parser.add_argument("--demo", action="store_true", default=os.environ.get("PREPITD_DEMO", "0").lower() in ("1", "true", "yes"))
    parser.add_argument("--no-demo", action="store_true", help=argparse.SUPPRESS)  # kept for old scripts; now the default
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--sandbox", choices=["local", "docker"])
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--no-venv", action="store_true")
    parser.add_argument("--reload", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        fail(f"Python 3.10+ is required (found {sys.version.split()[0]}).")

    if not args.no_venv and not in_managed_venv() and not os.environ.get("PREPITD_IN_VENV"):
        ensure_venv_and_reexec(sys.argv[1:])
        return

    print(f"\n{C['m']}{C['b']}  ╔══════════════════════════════════════╗\n  ║   PrepITD · Learn C programming      ║\n  ╚══════════════════════════════════════╝{C['0']}\n")

    if args.sandbox:
        os.environ["PREPITD_SANDBOX"] = args.sandbox
    sys.path.insert(0, str(BACKEND))

    if args.test:
        r = subprocess.call([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "pytest", "httpx"])
        sys.exit(r or subprocess.call([sys.executable, "-m", "pytest", "-q", str(BACKEND / "tests")], cwd=BACKEND))

    # Decide demo data before any app module is imported: the server reads PREPITD_DEMO
    # at import time and its own startup check must make the same choice.
    demo = args.demo and not args.no_demo
    os.environ["PREPITD_DEMO"] = "1" if demo else "0"

    has_gcc = check_compiler()
    ensure_frontend(args.rebuild)

    from app.seed import curriculum  # noqa: E402  (after sys.path / env setup)
    if not curriculum.JSON_PATH.exists():
        if not has_gcc:
            fail("curriculum.json is missing and cannot be generated without gcc.")
        say("Compiling the reference solutions to generate test outputs …")
        curriculum.load()

    from app.seed.seed import init_db  # noqa: E402
    say("Preparing the database …")
    created = init_db(reset=args.reset_db, demo=demo)
    if created["removed_demo"]:
        say(f"Removed {len(created['removed_demo'])} test/demo account(s): {', '.join(created['removed_demo'])}", "g")
    if created["curriculum"]:
        say("Loaded 10 modules / 50 exercises" + (" + demo class activity" if created["demo"] else ""), "g")

    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '::') else args.host}:{args.port}"
    if args.host in ("0.0.0.0", "::"):
        lan = [f"http://{ip}:{args.port}" for ip in lan_addresses()]
        lines = ["  Other computers on the network can open:"] + [f"    {C['b']}{u}{C['0']}" for u in lan] if lan \
            else ["  No network connection found - only this computer can open the app."]
        lines.append("  (If they cannot connect, allow the port in the firewall: see lan-setup.ps1 / README.)")
    else:
        lines = [f"  Listening on {args.host} only - other computers cannot connect (use --host 0.0.0.0)."]
    lan_info = "\n".join(lines) + "\n"
    print(f"""
  {C['g']}{C['b']}Ready!{C['0']}  Open {C['b']}{url}{C['0']} on this computer   (API docs: {url}/api/docs)
{lan_info}
  Default accounts (change these passwords for real use):
    teacher / teacher123      admin / admin123{"      student / student123 (test)" if demo else ""}
    {"Demo class: marie.jean, pierre.louis, daniel.moise ... (password student123)" if demo else "Add your students in Admin > Import students (CSV / Excel)."}

  Press Ctrl+C to stop.
""", flush=True)

    if not args.no_browser:
        def _open() -> None:
            time.sleep(1.5)
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()

    import uvicorn  # noqa: E402
    try:
        uvicorn.run("app.main:app", host=args.host, port=args.port, reload=args.reload,
                    app_dir=str(BACKEND), log_level="warning", reload_dirs=[str(BACKEND / "app")] if args.reload else None)
    except KeyboardInterrupt:
        pass
    print("\nBye! 👋")


if __name__ == "__main__":
    main()
