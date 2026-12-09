"""Central configuration. Every value can be overridden with an environment variable
so the same code runs on a laptop (SQLite + local sandbox) or a server
(PostgreSQL + Docker sandbox) without modification."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
PROJECT_DIR = BASE_DIR.parent                               # repository root
DATA_DIR = Path(os.environ.get("PREPITD_DATA_DIR", PROJECT_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DIST = PROJECT_DIR / "frontend" / "dist"


def _secret_key() -> str:
    """Use PREPITD_SECRET_KEY, or a random key persisted in the data folder so that
    tokens survive restarts while never being hard-coded in the repository."""
    env = os.environ.get("PREPITD_SECRET_KEY")
    if env:
        return env
    key_file = DATA_DIR / ".secret_key"
    if key_file.exists():
        return key_file.read_text().strip()
    key = secrets.token_urlsafe(48)
    key_file.write_text(key)
    return key


class Settings:
    app_name = "PrepITD - Learn C"
    # SQLite by default. For PostgreSQL:
    #   PREPITD_DATABASE_URL=postgresql+psycopg://user:pass@host/prepitd
    database_url = os.environ.get("PREPITD_DATABASE_URL", f"sqlite:///{(DATA_DIR / 'prepitd.db').as_posix()}")
    secret_key = _secret_key()
    jwt_algorithm = "HS256"
    # Demo class + "student" test account. Off by default; when off, leftover demo accounts are removed at startup.
    demo_data = os.environ.get("PREPITD_DEMO", "0").lower() in ("1", "true", "yes")
    access_token_minutes = int(os.environ.get("PREPITD_TOKEN_MINUTES", str(60 * 12)))

    # Sandbox
    sandbox_backend = os.environ.get("PREPITD_SANDBOX", "local")  # "local" | "docker"
    # POSIX: compile & run student code as this dedicated unprivileged account (set in the Docker image)
    sandbox_user = os.environ.get("PREPITD_SANDBOX_USER", "")
    run_timeout_s = float(os.environ.get("PREPITD_RUN_TIMEOUT", "2.0"))
    compile_timeout_s = float(os.environ.get("PREPITD_COMPILE_TIMEOUT", "20"))
    memory_limit_mb = int(os.environ.get("PREPITD_MEMORY_MB", "128"))
    max_output_bytes = int(os.environ.get("PREPITD_MAX_OUTPUT", str(64 * 1024)))
    max_source_bytes = 64 * 1024
    max_parallel_runs = int(os.environ.get("PREPITD_MAX_PARALLEL", "4"))
    docker_image_c = os.environ.get("PREPITD_DOCKER_IMAGE_C", "gcc:13")

    # Pedagogy
    unlock_threshold = 80.0  # % a module must reach before the next one unlocks
    xp_by_difficulty = {"easy": 10, "medium": 25, "hard": 50}


settings = Settings()
