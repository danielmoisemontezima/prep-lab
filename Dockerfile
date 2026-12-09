# syntax=docker/dockerfile:1
# ---------- stage 1: build the React frontend ----------
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund --loglevel=error
COPY frontend/ ./
RUN npm run build

# ---------- stage 2: API + grader (gcc) ----------
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PREPITD_DATA_DIR=/app/data \
    PREPITD_SANDBOX_USER=sandbox
# gcc/g++ compile student code
RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc g++ libc6-dev \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt "psycopg[binary]>=3.1"
COPY backend/app backend/app
COPY prepitd.py ./
COPY --from=web /web/dist frontend/dist
# Student code is compiled and executed as the unprivileged `sandbox` account, which cannot
# enter /app (code, hidden tests, database, JWT secret). The server keeps only the few
# capabilities needed to switch to that account (see cap_add in docker-compose.yml).
RUN useradd --system --no-create-home --shell /usr/sbin/nologin sandbox \
 && mkdir -p /app/data \
 && chown -R root:root /app \
 && chmod 0750 /app \
 && chmod 0700 /app/data
EXPOSE 8000
VOLUME ["/app/data"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"
CMD ["python", "prepitd.py", "--no-venv", "--no-browser", "--host", "0.0.0.0", "--port", "8000"]
