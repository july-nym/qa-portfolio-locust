"""
Central configuration for the Locust load-testing portfolio.
====================================================================
Everything tunable lives here so the locustfiles stay focused on the
*scenarios* rather than on plumbing. Values can be overridden from the
environment (or a local ``.env`` file) without touching code, which is
exactly how the GitHub Actions workflow drives the suite.

Selecting a target environment:
  ENV=httpbin   -> https://httpbin.org          (default, public service)
  ENV=local     -> http://localhost:8000        (bundled FastAPI dummy app)
  BASE_URL=...  -> overrides ENV entirely

Pass/fail gates (evaluated at the end of every headless run, see
``utils/metrics.py``):
  MAX_ERROR_RATE   fraction of failed requests allowed   (default 0.01 = 1%)
  MAX_P95_MS       p95 response time ceiling in ms        (default 2500)
"""

import os

from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------------------------------------------
# Target environments
# ---------------------------------------------------------------------------
ENVIRONMENTS = {
    # Public HTTP testing service — the default portfolio target.
    "httpbin": {"base_url": "https://httpbin.org"},
    # Bundled FastAPI dummy app (see app/main.py) — used by CI and offline runs.
    "local": {"base_url": "http://localhost:8000"},
}

ENV = os.getenv("ENV", "httpbin")
BASE_URL = os.getenv("BASE_URL") or ENVIRONMENTS.get(ENV, ENVIRONMENTS["httpbin"])["base_url"]


# ---------------------------------------------------------------------------
# Per-endpoint response-time SLAs (milliseconds)
# ---------------------------------------------------------------------------
# Keys match the ``name=`` request labels used in the TaskSets so a single
# lookup gives us the right ceiling. Anything not listed falls back to the
# default. These are deliberately generous because httpbin.org is a shared
# public service; tighten them when pointing at the local FastAPI app.
RESPONSE_TIME_THRESHOLDS_MS = {
    "GET /get": 1500,
    "GET /json": 1500,
    "GET /uuid": 1000,
    "POST /post": 2000,
    "PUT /put": 2000,
    "DELETE /delete": 2000,
}
DEFAULT_THRESHOLD_MS = int(os.getenv("DEFAULT_THRESHOLD_MS", "2000"))


# ---------------------------------------------------------------------------
# Global pass/fail gates
# ---------------------------------------------------------------------------
MAX_ERROR_RATE = float(os.getenv("MAX_ERROR_RATE", "0.01"))  # 1 %
MAX_P95_MS = float(os.getenv("MAX_P95_MS", "2500"))


def threshold_for(name: str) -> int:
    """Return the response-time SLA (ms) for a given request label."""
    return RESPONSE_TIME_THRESHOLDS_MS.get(name, DEFAULT_THRESHOLD_MS)
