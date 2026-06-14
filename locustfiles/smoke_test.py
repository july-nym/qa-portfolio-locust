"""
Smoke test — 1 to 5 users
====================================================================
The smallest possible run that still exercises every critical path. Use
it as a sanity gate before any larger test, and as the fast check in CI
on every push: if the smoke test is red, the bigger runs are pointless.

What it does:
  * 1–5 concurrent users, gentle constant think time
  * read journey (GET) + write journey (POST/PUT/DELETE)
  * ``smoke`` tag isolates only the must-pass critical-path tasks

Run (headless, recommended for the smoke gate):
  locust -f locustfiles/smoke_test.py --headless -u 5 -r 1 --run-time 1m \\
    --tags smoke --html reports/smoke.html

Run (web UI):
  locust -f locustfiles/smoke_test.py
  # then open http://localhost:8089 and start with 5 users / spawn 1
"""

import os
import sys

# Put the project root on sys.path before importing project modules.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from locust import HttpUser, constant  # noqa: E402

import utils.metrics  # noqa: E402,F401  (registers pass/fail gate listeners)
from config.config import BASE_URL  # noqa: E402
from locustfiles.common.tasksets import BrowsingJourney, CrudJourney  # noqa: E402


class SmokeUser(HttpUser):
    """A single representative user touching read and write journeys."""

    host = BASE_URL
    # Predictable, gentle pacing — we want coverage, not pressure.
    wait_time = constant(1)
    tasks = {BrowsingJourney: 3, CrudJourney: 1}
